"""接口自测：用规则顶替模型，走一遍网页会用到的每个接口。用法：python test_api.py"""
import json
import os
import sys

os.environ["MODEL_API_KEY"] = ""

from fastapi.testclient import TestClient  # noqa: E402

from app import api  # noqa: E402

C = TestClient(api)
ok_n = bad_n = 0


def expect(name, cond):
    global ok_n, bad_n
    cond = bool(cond)
    print(("  ✓ " if cond else "  ✗ ") + name)
    ok_n += cond
    bad_n += not cond


def sse(path, body):
    """读完一次推流，返回所有事件。"""
    ev, out = None, []
    with C.stream("POST", path, json=body) as r:
        for line in r.iter_lines():
            if line.startswith("event:"):
                ev = line[6:].strip()
            elif line.startswith("data:"):
                out.append((ev, json.loads(line[5:].strip())))
    return out


def done(evs):
    return next(d for e, d in evs if e == "done")


C.post("/api/reset")
print("■ 画布要的图结构")
g = C.get("/api/graph").json()
expect("6 个节点 + 开始结束", len(g["nodes"]) == 8 and {"客服", "系统把关", "回话核对", "顾客确认", "办理", "人来定"} <= {n["name"] for n in g["nodes"]})
expect("连线都在", len(g["edges"]) >= 15)

print("■ 顾客问问题，一步一步推回来")
evs = sse("/api/chat", {"thread": "a1", "text": "密码忘了怎么改"})
nodes = [d["node"] for e, d in evs if e == "step"]
expect("推了客服→系统把关→客服→回话核对", nodes == ["agent", "guard", "agent", "check"])
expect("最后是完整现状，带回复", "无线设置" in done(evs)["messages"][-1]["text"])

print("■ 退货：确认卡 → 确认 → 办好")
evs = sse("/api/chat", {"thread": "a2", "text": "R1001 我要退货"})
expect("推了等确认事件，卡上金额 299 元", any(e == "wait" and "299 元" in json.dumps(d, ensure_ascii=False) for e, d in evs))
expect("现状里也看得到在等确认", done(evs)["waiting"]["card"]["title"] == "确认退货")
evs = sse("/api/confirm", {"thread": "a2", "ok": True})
expect("办好，有单号", any(m.get("card", {}) and m["card"].get("no", "").startswith("TH") for m in done(evs)["messages"]))
expect("同一张卡再点：已失效", C.post("/api/confirm", json={"thread": "a2", "ok": True}).status_code == 409)

print("■ 确认卡停着时顾客直接打字")
sse("/api/chat", {"thread": "a3", "text": "R1001 我要退货"})
C.post("/api/reset")
sse("/api/chat", {"thread": "a3b", "text": "R1001 我要退货"})
evs = sse("/api/chat", {"thread": "a3b", "text": "卧室信号不好"})
expect("没办，转去答新问题", "子路由" in done(evs)["messages"][-1]["text"] and not done(evs)["waiting"])

print("■ 超期退货 → 交接卡 → 顾客核对 → 人工决定 → 回到流程办好")
C.post("/api/reset")
sse("/api/chat", {"thread": "a4", "text": "全屋套装我要退货"})
cs = C.get("/api/cases").json()
expect("有交接卡，记着是哪段对话", cs and cs[0]["thread"] == "a4" and cs[0]["st"] == "待核对")
expect("顾客核对后变成等人工", C.post(f"/api/cases/{cs[0]['id']}/relay").json()["st"] == "等人工")
evs = sse(f"/api/cases/{cs[0]['id']}/decide", {"decision": "同意退货", "why": "本次情况特殊，破例一次"})
nodes = [d["node"] for e, d in evs if e == "step"]
expect("人来定 → 办理", nodes == ["human", "do"])
expect("顾客那边看到处理结果和办好的单号", any(m["who"] == "staff" for m in done(evs)["messages"]) and "退货已办好" in done(evs)["messages"][-1]["text"])

print("■ 检查点（回放用）")
h = C.get("/api/history/a4").json()
expect("每一步都有检查点", len(h) >= 6 and all(x["checkpoint"] for x in h))

print("■ 平台信息")
expect("能看到当前模型", C.get("/api/info").json()["model"] == "规则顶替")

print("■ 人工台：点开、回话、接手后顾客补充、结案")
C.post("/api/reset")
sse("/api/chat", {"thread": "a5", "text": "我要找人工"})
cid = C.get("/api/cases").json()[0]["id"]
c0 = C.get("/api/cases").json()[0]
expect("交接卡有标题、一句话、事实带出处链接", c0["title"] and c0["one"] and all(f.get("ref") for f in c0["facts"]))
C.post(f"/api/cases/{cid}/relay")
expect("点开后变成处理中", C.post(f"/api/cases/{cid}/open").json()["st"] == "处理中")
expect("顾客那边看到“客服正在看”", any(m["who"] == "sys" for m in C.get("/api/thread/a5").json()["messages"]))
st = C.post(f"/api/cases/{cid}/say", json={"text": "您好，我是人工客服小周"}).json()
expect("人工的话进了对话", st["messages"][-1] == {**st["messages"][-1], "who": "staff", "text": "您好，我是人工客服小周"})
evs = sse("/api/chat", {"thread": "a5", "text": "路由器是上周买的"})
expect("人工接手后 AI 不插话：没有走任何节点", not [e for e, d in evs if e == "step"])
expect("顾客补充进了交接卡", C.get("/api/cases").json()[0]["extra"][-1]["t"] == "路由器是上周买的")
evs = sse(f"/api/cases/{cid}/decide", {"decision": "已解答", "why": "已说明办法"})
expect("决定发给顾客", any(m["who"] == "staff" and "已解答" in m["text"] for m in done(evs)["messages"]))
expect("结案", C.post(f"/api/cases/{cid}/close", json={"keep": "存为新知识"}).json()["st"] == "已结案")

print("■ 图片视频：上传、看图回答、认不出不猜、带进交接卡")
C.post("/api/reset")
import brain  # noqa: E402
brain.see = lambda path: "指示灯：红灯常亮" if "light" in open(path, "rb").read()[:20].decode("latin1") else "其他"
up = C.post("/api/upload?name=a.jpg", content=b"light-fake-jpg-bytes").json()
expect("上传返回网址", up["url"].startswith("/files/") and up["kind"] == "image")
expect("网址能打开", C.get(up["url"]).content == b"light-fake-jpg-bytes")
expect("不收别的文件", C.post("/api/upload?name=a.exe", content=b"x").status_code == 400)
d = done(sse("/api/chat", {"thread": "a6", "text": "", "media": [up]}))
me = [m for m in d["messages"] if m["who"] == "me"][-1]
expect("顾客消息带图、看图结果，占位字不显示", me["media"] == [up] and me["seen"] == ["指示灯：红灯常亮"] and me["text"] == "")
expect("过程里有“看图”一步", any("看图：指示灯：红灯常亮" in x["d"] for x in d["steps"]))
expect("按看图结果查到指示灯资料作答", "WAN" in d["messages"][-1]["text"] or "网线" in d["messages"][-1]["text"])
box = C.post("/api/upload?name=b.jpg", content=b"box-fake").json()
d = done(sse("/api/chat", {"thread": "a6", "text": "", "media": [box]}))
expect("认不出的图不猜，请顾客说明或转人工", "看不出来" in d["messages"][-1]["text"])
vid = C.post("/api/upload?name=c.mp4", content=b"video-fake").json()
expect("视频能传", vid["kind"] == "video")
sse("/api/chat", {"thread": "a6", "text": "我要找人工", "media": [vid]})
cs = C.get("/api/cases").json()[0]
expect("交接卡带上图（含 AI 看图结论）和视频", any(f["k"] == "顾客发的图" and "红灯常亮" in f["v"] for f in cs["facts"]) and any(f["k"] == "顾客发的视频" for f in cs["facts"]))

print(f"\n{ok_n} 项通过，{bad_n} 项没过")
sys.exit(1 if bad_n else 0)
