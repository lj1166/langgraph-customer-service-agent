"""运营数据：看板和需求卡用。
- 每一轮顾客对话记一条：问了什么、从哪进来、想做什么、最后怎样、用了哪条知识、调了哪些接口。
- 顾客想要但没得到的（没答上、听懂了但没这功能、点了“没解决”“我这里不一样”）自动收成需求卡：
  意思相近的归一张；去资料库里还没收进知识库的段落（library.py）找依据，找到才让 AI 拟一条资料，找不到留空不编；
  拟好的用顾客原话在沙盒里重问一遍，改之前、改之后对比给人看；人点发布才进知识库。
数据存 OPS_FILE（默认 server/data/ops.json），后端重启还在。
"""
import json
import os
import re
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import library
import vec
import world

FILE = os.getenv("OPS_FILE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "ops.json"))
D = {"log": [], "needs": [], "track": {}, "n": 0}
_lock = threading.RLock()
if FILE and os.path.exists(FILE):
    D.update(json.load(open(FILE, encoding="utf-8")))


def save():
    if FILE:
        with _lock:
            os.makedirs(os.path.dirname(FILE), exist_ok=True)
            json.dump(D, open(FILE, "w", encoding="utf-8"), ensure_ascii=False)


def now():
    return datetime.now(world.BJ).strftime("%Y-%m-%d %H:%M")


# ---------------- 一轮对话记一条 ----------------
NOANS = re.compile(r"资料里没有|我不猜|没有查到这一条|看不出来")
ORDER_TOOLS = {"order_detail", "my_orders"}


def tools_of(steps):
    return [m.group(1) for s in steps if s["n"] == "客服" for m in [re.match(r"要用：(\w+)\(", s["d"])] if m]


def classify(steps, reply, waiting):
    """想做什么、最后怎样。"""
    ts = tools_of(steps)
    kb = list(dict.fromkeys(re.findall(r"《(.+?)》", " ".join(s["d"] for s in steps if "查" in s["d"]))))
    if "request_return" in ts:
        intent = "退货"
    elif "request_install" in ts:
        intent = "约上门"
    elif ORDER_TOOLS & set(ts):
        intent = "查订单"
    elif kb and kb[0] == "两款产品怎么选":
        intent = "选购"
    elif "transfer_to_human" in ts or not kb and "search_kb" not in ts:
        intent = "其他"
    else:
        intent = "怎么用"
    card = (waiting or {}).get("card") or {}
    if card.get("type") == "relay" or any(s["n"] == "人来定" for s in steps):
        out = "转人工"
    elif waiting:
        out = "等确认"          # 确认卡还没点，点了再定
    elif any(s["n"] == "办理" and "办成" in s["d"] for s in steps):
        out = "AI 办好"
    elif NOANS.search(reply or ""):
        out = "没答上"
    else:
        out = "AI 答好"
    calls = {"检索": sum("查资料" in s["d"] or "预查" in s["d"] for s in steps),
             "没找到": sum("没有够格" in s["d"] for s in steps),
             "订单查询": sum(t in ORDER_TOOLS for t in ts),
             "越权拦下": sum("不是本人订单" in s["d"] for s in steps),
             "办理接口": sum(s["n"] == "办理" and "提交" in s["d"] for s in steps),
             "没回音": sum("没有回音" in s["d"] for s in steps)}
    return intent, out, kb, calls


def turn(thread, q, via, steps, reply, waiting, resume=False):
    """一轮结束时调用。确认卡、转告卡点完是接着上一轮的，只更新上一条的结果。"""
    intent, out, kb, calls = classify(steps, reply, waiting)
    if resume:
        last = next((x for x in reversed(D["log"]) if x["thread"] == thread), None)
        if not last:
            return
        if last["out"] in ("等确认", "转人工") and out != "等确认":
            last["out"] = out if out != "AI 答好" else ("没办" if last["out"] == "等确认" else last["out"])
        for k, v in calls.items():
            last["calls"][k] = last["calls"].get(k, 0) + v
        last["path"] += [{"n": s["n"], "d": s["d"]} for s in steps]
        save()
        return
    D["n"] += 1
    rec = {"id": f"r{D['n']}", "at": now(), "thread": thread, "q": q or "（发了图片或视频）", "via": via or "直接打字",
           "intent": intent, "out": out, "kb": kb, "calls": calls, "reply": (reply or "")[:200],
           "path": [{"n": s["n"], "d": s["d"]} for s in steps]}
    D["log"].append(rec)
    save()
    # 顾客想要但没得到的：没答上；或者转人工、但不是订单的事（听懂了，没有这个功能）
    if out == "没答上":
        collect("没资料", q, "资料里没有这一条，直说没有")
    elif out == "转人工" and "transfer_to_human" in tools_of(steps) and intent == "其他":
        collect("听懂了办不了", q, "没有这个功能，转了人工")


def track(delta):
    for k, v in delta.items():
        if isinstance(v, (int, float)) and 0 < v < 1000:
            D["track"][k] = D["track"].get(k, 0) + v
    save()


# ---------------- 需求卡 ----------------
def _sim(a, b):
    """两句话像不像（没配模型时的兜底，只看说法重合度）。"""
    return world._score(a, b)


SAME = 0.8      # 没配模型时的兜底：两句话意思相似度过这个数算同一个需求（向量相似度分不清“改约”“改地址”这类，所以主要靠模型归类）


def collect(kind, q, now_txt, target=None, key=None):
    """收一条顾客没得到的。有 key 的（某条资料没解决、图对不上）按 key 归；其余先建卡，后台让 AI 判断归到哪张。"""
    q = (q or "").strip()
    if not q:
        return
    with _lock:
        same = [n for n in D["needs"] if n["st"] == "待看" and (key or n["kind"] == kind)]
        hit = next((n for n in same if key and n.get("key") == key), None)
        if not hit and not key and not os.getenv("MODEL_API_KEY"):
            hit = next((n for n in same if any(_sim(q, w) >= SAME for w in n["words"][:6])), None)
        if hit:
            merge(hit, [q])
        else:
            D["n"] += 1
            n = {"id": f"n{D['n']}", "kind": kind, "t": q[:18], "words": [q], "cnt": 1, "now": now_txt, "target": target,
                 "key": key, "st": "待看", "draft": None, "by": "正在归类、找依据……", "rt": None, "at": now(), "fresh": True, "busy": True}
            D["needs"].insert(0, n)
            threading.Thread(target=prepare, args=(n,), daemon=True).start()
    save()


def merge(n, words, cnt=None):
    for w in words:
        if w not in n["words"]:
            n["words"].append(w)
    n["cnt"] += cnt or len(words)
    n["fresh"] = True


_plain = {}


def _llm_json(prompt):
    """不带工具的模型，只让它回一段 JSON。没配模型就返回 None，按原文兜底。"""
    if not os.getenv("MODEL_API_KEY"):
        return None
    try:
        if "m" not in _plain:
            import brain
            from langchain_openai import ChatOpenAI
            _plain["m"] = ChatOpenAI(model=brain.model_name(), base_url=os.getenv("MODEL_BASE_URL"), api_key=os.getenv("MODEL_API_KEY"), temperature=0, timeout=60)
        r = _plain["m"].invoke(prompt).content
        return json.loads(re.search(r"\{.*\}", r, re.S).group(0))
    except Exception:
        return None


_prep = threading.Lock()


def want(words):
    """AI 概括顾客想要什么，不超过 12 个字。"""
    j = _llm_json(f"顾客说了这些话：{words}\n用不超过 12 个字概括顾客想要什么，保留具体的东西，别写成“故障排查”“咨询问题”这种泛的（比如“给客人单独开一个 Wi-Fi”“改收货地址”“子路由亮黄灯什么意思”）。只回 JSON：{{\"t\": \"...\"}}")
    return (j or {}).get("t", "")[:16]


def prepare(n):
    """先概括顾客想要什么当标题，再拿标题和已有的卡比：同一件事就归进去；不是就找依据、拟稿。慢活放后台做，不拖顾客那边。"""
    with _prep:          # 一张一张来，免得两张新卡同时互相归
        t = want("；".join(n["words"][:5]))
        if t:
            n["t"] = t
        if not n.get("key"):
            # 不分类别：同样问发票，模型这次直说没有、下次转了人工，想要的还是同一件事
            others = [x for x in D["needs"] if x is not n and x["st"] == "待看" and not x.get("key") and not x.get("busy")]
            if others and t:
                lst = "\n".join(f"{x['id']}：{x['t']}" for x in others[:15])
                j = _llm_json(f"已有这些顾客需求：\n{lst}\n\n新需求：{t}（顾客原话：{n['words'][0]}）\n"
                              "新需求和哪一条想要的是同一件事？措辞不同但要办的事一样就算同一件；只是沾边不算。"
                              "只回 JSON：{\"same\": \"编号，没有就 null\"}")
                hit = next((x for x in others if j and x["id"] == j.get("same")), None)
                if hit:   # 再拿两边原话单独核一次，免得只是沾边也归进去
                    v = _llm_json(f"顾客甲说：{'；'.join(hit['words'][:3])}\n顾客乙说：{n['words'][0]}\n"
                                  "两位顾客想要办的是同一件事吗？只回 JSON：{\"same\": true 或 false}")
                    hit = hit if v and v.get("same") is True else None
                if hit:
                    with _lock:
                        merge(hit, n["words"], n["cnt"])
                        D["needs"].remove(n)
                    save()
                    return
        _draft(n)


def _basis(words):
    """在还没收进知识库的资料段落里找最贴的一段：向量库能用就按意思查，否则按说法重合度。"""
    raw = library.raw()
    if not raw:
        return None, 0
    if vec.on():
        try:
            left = {r["src"]: r for r in raw}
            best, score, top = None, 0, None
            for w in words:
                for h in vec.search_chunks(w, limit=12):
                    if h["cite"] in left and h["vec"] > score:     # 门槛按意思相近度标定过（0.5），这里仍看它
                        best, score, top = left[h["cite"]], h["vec"], h
            if best is not None:
                library.hit(top["did"], top["i"], "basis", "；".join(words))   # 资料监控页：这段给需求卡当了依据
                library.save()
            return best, score
        except Exception:
            pass
    best = max(raw, key=lambda r: max(_sim(w, r["t"] + "：" + r["x"]) for w in words))
    return best, max(_sim(w, best["t"] + "：" + best["x"]) for w in words)


def _draft(n):
    """去原始资料里找依据，找到才让 AI 照原文拟一条；找不到留空。"""
    words = "；".join(n["words"][:5])
    best, score = _basis(n["words"][:5])
    if score < (0.5 if vec.on() else 0.15):
        n.update(draft=None, by="没有可用依据，答案留空", busy=False)
        save()
        return
    d = _llm_json(f"下面是资料原文（{best['src']}）：\n{best['x']}\n\n顾客问过：{words}\n"
                  "只根据原文写一条客服知识，不许加原文没有的内容。只回 JSON："
                  "{\"t\": \"标题，不超过 12 个字\", \"a\": \"答案，先结论再步骤，不超过 120 字\"}") or {}
    n["draft"] = {"t": d.get("t") or best["t"], "a": d.get("a") or best["x"], "src": best["src"],
                  "asks": list(dict.fromkeys(n["words"][:6]))}
    n.update(by=f"{best['src']}（原始资料，还没收进知识库）", busy=False)
    save()


def retest(n, run_case):
    """用顾客原话重问：改之前（现在的知识库）、改之后（加上拟好的这条）各在沙盒里跑一遍。"""
    qs = n["words"][:4]
    kb_now = world.W.live["kb"]
    kb_new = [dict(k) for k in kb_now]
    if n["draft"]:
        if n.get("target"):
            for k in kb_new:
                if k["id"] == n["target"]:
                    k.update(a=n["draft"]["a"], asks=list(dict.fromkeys(k["asks"] + n["draft"]["asks"])))
        else:
            kb_new.append({"id": "k_new", "on": True, "steps": [], **n["draft"], "asks": list(dict.fromkeys(n["draft"]["asks"] + qs))})

    def one(args):
        q, kb = args
        box = world.sandbox()
        box["kb"] = kb
        tok = world.use(box)
        try:
            return run_case(q)
        except Exception as e:  # 模型接口出错
            return f"（没跑成：{type(e).__name__}）"
        finally:
            world._box.reset(tok)

    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(one, [(q, kb_now) for q in qs] + [(q, kb_new) for q in qs]))
    n["rt"] = [{"q": q, "b": res[i], "a": res[len(qs) + i]} for i, q in enumerate(qs)]
    save()
    return n["rt"]
