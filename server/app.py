"""后端接口：网页端通过它和 LangGraph 图打交道。

启动：.venv/bin/uvicorn app:api --port 8000
跑的时候一步一步往外推（SSE），网页上的画布能实时看到走到哪一步。
"""
import asyncio
import json
import os
import threading
import time
from datetime import datetime, timedelta

from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.types import Command
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

import brain
import library
import ops
import rerank
import runlog
import vec
import world
from graph import NODES, build

G = build()
threading.Thread(target=vec.sync_all, daemon=True).start()     # 启动时核对一遍向量库：缺的补上，多的删掉
threading.Thread(target=rerank.load, daemon=True).start()      # 重排模型在后台加载（第一次要下载）；没加载好之前检索照旧看意思相近度
api = FastAPI(title="客服智能体平台")
api.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


def cfg(thread):
    return {"configurable": {"thread_id": thread}}


def show(m):
    """把图里的消息转成网页要显示的样子；工具结果和系统核对提示不给顾客看。"""
    if isinstance(m, HumanMessage):
        if m.content.startswith("【系统核对】"):
            return None
        return {"id": m.id, "who": "me", "text": "" if m.content == brain.PH else m.content,
                "media": m.additional_kwargs.get("media") or [], "seen": m.additional_kwargs.get("seen") or []}
    if isinstance(m, AIMessage) and not m.tool_calls and (m.content or m.additional_kwargs.get("card")):
        return {"id": m.id, "who": m.additional_kwargs.get("from", "ai"), "text": m.content.strip(), "card": m.additional_kwargs.get("card")}
    return None


def snapshot(thread):
    st = G.get_state(cfg(thread))
    v = st.values or {}
    return {"thread": thread, "messages": [x for x in map(show, v.get("messages", [])) if x],
            "steps": v.get("steps", []), "waiting": st.interrupts[0].value if st.interrupts else None, "next": list(st.next)}


# ---------------- 运行轨迹（双窗演示的详细链路） ----------------
TRACE = {}      # 线程 → 最近 30 轮，每轮按节点分段：耗时、模型/查资料/工具/核对的原样输入输出、写了什么、状态改了什么
NODE = {i: (name, kind) for i, name, kind in NODES}


def tmsg(m):
    if m.type == "remove":
        return {"type": "remove", "id": m.id, "text": ""}
    d = dmsg(m)
    if isinstance(m, AIMessage) and m.tool_calls:
        d["raw_calls"] = [{"name": c["name"], "args": c["args"], "id": c["id"]} for c in m.tool_calls]
    return d


def turn_of(inp, turn):
    if turn:
        return turn.get("q") or ("（顾客点了确认）" if turn.get("resume") else "")
    if isinstance(inp, dict) and inp.get("messages"):
        return inp["messages"][0].content
    return "（接着跑）"


async def run(thread, inp, conf=None, stop=None, turn=None):
    """跑一轮，每走完一个节点推一条：节点名、这一步做了什么、新出的消息；最后推整段对话的现状。
    调试时 stop 是断点（节点名列表，或 "*" 表示走一步就停），conf 可指定从哪个检查点接着走。"""
    async def gen():
        t0 = time.time()
        n0 = len((G.get_state(cfg(thread)).values or {}).get("steps", [])) if turn else 0
        tok = world.use(DBG[thread]) if thread in DBG else None     # 调试用自己的沙盒数据
        rtok, rec = runlog.start()
        tr = {"id": f"t{int(t0 * 1000)}", "q": turn_of(inp, turn), "at": world.now(), "t0": t0, "spans": [], "done": False}
        TRACE.setdefault(thread, []).append(tr)
        del TRACE[thread][:-30]
        seen, last = 0, t0

        def cut(node, out):
            nonlocal seen, last
            now_ = time.time()
            name, kind = NODE.get(node, (node, ""))
            sp = {"node": node, "name": name, "kind": kind, "t0": last, "ms": round((now_ - last) * 1000), "events": rec[seen:],
                  "steps": out.get("steps", []), "writes": [tmsg(m) for m in out.get("messages", []) if hasattr(m, "type")],
                  "set": {k: out[k] for k in ("pending", "handoff", "checked", "staff") if k in out}}
            seen, last = len(rec), now_
            tr["spans"].append(sp)
        try:
            async for upd in G.astream(inp, conf or cfg(thread), stream_mode="updates", interrupt_before=stop):
                for node, out in upd.items():
                    if node == "__interrupt__":     # 等顾客点确认卡；断点停下时这里是空的
                        cut("__interrupt__", {})
                        tr["spans"][-1].update(name="停下等待", kind="人", wait=out[0].value if out else "断点")
                        if out:
                            yield {"event": "wait", "data": json.dumps(out[0].value, ensure_ascii=False)}
                        continue
                    out = out or {}
                    cut(node, out)
                    # 客服写的回复要等回话核对过了才算数，所以过程里不推它，最后随现状一起给
                    raw = out.get("messages", []) if node != "agent" and isinstance(out.get("messages"), list) else []
                    msgs = [x for x in map(show, raw) if x]
                    yield {"event": "step", "data": json.dumps({"node": node, "steps": out.get("steps", []), "messages": msgs}, ensure_ascii=False)}
        except Exception as e:  # 模型接口出错等，告诉网页，不让它一直转圈
            tr["error"] = f"{type(e).__name__}: {e}"[:300]
            if rec[seen:]:
                cut("__error__", {})
                tr["spans"][-1].update(name="出错", kind="代码")
            yield {"event": "error", "data": json.dumps({"error": tr["error"]}, ensure_ascii=False)}
        runlog.stop(rtok)
        tr.update(done=True, ms=round((time.time() - t0) * 1000))
        if tok:
            world._box.reset(tok)
        snap = snapshot(thread)
        snap["secs"] = round(time.time() - t0, 1)
        if turn:   # 顾客的一轮：记下来给看板，没得到的收成需求卡（可能要调向量接口，放到线程里）
            ai = [m for m in snap["messages"] if m["who"] == "ai" and m["text"]]
            await asyncio.to_thread(ops.turn, thread, turn.get("q"), turn.get("via"), snap["steps"][n0:],
                                    ai[-1]["text"] if ai else "", snap["waiting"], turn.get("resume", False))
        yield {"event": "done", "data": json.dumps(snap, ensure_ascii=False)}
    return EventSourceResponse(gen())


@api.get("/api/trace/{thread}")
def get_trace(thread: str):
    return TRACE.get(thread, [])


# ---------------- 顾客 ----------------
class Say(BaseModel):
    thread: str
    text: str = ""
    cust: str = "c1"
    media: list = []          # [{"url": "/files/xx.jpg", "kind": "image" | "video"}]
    via: str = "直接打字"      # 从哪进来：直接打字 / 点订单卡片 / 点快捷问题（看板用）


def said_msg(b):
    return HumanMessage(b.text.strip() or brain.PH, additional_kwargs={"media": b.media} if b.media else {})


class Tap(BaseModel):
    thread: str
    ok: bool = False
    text: str = ""


def held(thread):
    """人工已经接手的交接卡：这时顾客说的话直接给人工，AI 不插话。"""
    return next((c for c in world.W["cases"] if c.get("thread") == thread and c["st"] == "处理中"), None)


def append(thread, msg):
    """往对话里补一条消息（人工的话、顾客给人工的补充），不触发 AI。"""
    if G.get_state(cfg(thread)).values:
        G.update_state(cfg(thread), {"messages": [msg]}, as_node="human")


async def quiet(thread):
    async def gen():
        yield {"event": "done", "data": json.dumps(snapshot(thread), ensure_ascii=False)}
    return EventSourceResponse(gen())


@api.post("/api/chat")
async def chat(b: Say):
    c = held(b.thread)
    if c:
        append(b.thread, said_msg(b))
        c["extra"].append({"t": b.text.strip() or f"发了 {len(b.media)} 个图片/视频", "ref": "m:" + (G.get_state(cfg(b.thread)).values["messages"][-1].id),
                           "isNew": 1, "media": [x["url"] for x in b.media], "kind": "video" if any(x["kind"] == "video" for x in b.media) else "image"})
        c["fresh"].append("补充")
        return await quiet(b.thread)
    if G.get_state(cfg(b.thread)).interrupts:           # 确认卡还停着，顾客却打字：当作没点、改说别的
        return await run(b.thread, Command(resume={"ok": False, "msg": said_msg(b)}), turn={"q": b.text, "via": b.via})
    return await run(b.thread, {"messages": [said_msg(b)], "cust": b.cust, "thread": b.thread, "checked": 0}, turn={"q": b.text, "via": b.via})


# ---------------- 上传图片视频 ----------------
KIND = {"jpg": "image", "jpeg": "image", "png": "image", "webp": "image", "gif": "image", "mp4": "video", "mov": "video", "webm": "video"}
LIMIT = {"image": 10, "video": 50}   # MB


@api.post("/api/upload")
async def upload(req: Request, name: str):
    """网页直接把文件内容 POST 过来（?name=原文件名），存到 uploads，返回网址。"""
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    kind = KIND.get(ext)
    if not kind:
        raise HTTPException(400, "只收图片（jpg/png/webp/gif）和视频（mp4/mov/webm）")
    data = await req.body()
    if len(data) > LIMIT[kind] * 1024 * 1024:
        raise HTTPException(413, f"{'图片' if kind == 'image' else '视频'}不能超过 {LIMIT[kind]} MB")
    os.makedirs(world.UP, exist_ok=True)
    fn = f"{int(time.time() * 1000)}-{len(os.listdir(world.UP))}.{ext}"
    open(os.path.join(world.UP, fn), "wb").write(data)
    return {"url": "/files/" + fn, "kind": kind, "name": name}


@api.post("/api/confirm")
async def confirm(b: Tap):
    if not G.get_state(cfg(b.thread)).interrupts:
        raise HTTPException(409, "这张确认卡已经失效")
    return await run(b.thread, Command(resume={"ok": b.ok, "text": b.text}), turn={"resume": True})


@api.get("/api/thread/{thread}")
def thread_state(thread: str):
    return snapshot(thread)


# ---------------- 人工客服 ----------------
class Decide(BaseModel):
    decision: str
    why: str = ""


def case(cid):
    c = next((x for x in world.W["cases"] if x["id"] == cid), None)
    if not c:
        raise HTTPException(404, "没有这张交接卡")
    return c


@api.get("/api/cases")
def cases():
    return world.W["cases"]


@api.post("/api/cases/{cid}/relay")
def relay(cid: str):
    """顾客核对过“我这样转告，对吗”，交接卡正式交给人工。"""
    c = case(cid)
    if c["st"] == "待核对":
        c["st"] = "等人工"
    return c


@api.post("/api/cases/{cid}/open")
def open_case(cid: str):
    """客服点开交接卡：顾客那边看到“客服正在看你的情况”。"""
    c = case(cid)
    c["fresh"] = []
    if c["st"] == "等人工":
        c["st"] = "处理中"
        append(c["thread"], AIMessage("客服正在看你的情况。", additional_kwargs={"from": "sys"}))
    return c


class Line(BaseModel):
    text: str


@api.post("/api/cases/{cid}/say")
def staff_say(cid: str, b: Line):
    c = case(cid)
    append(c["thread"], AIMessage(b.text, additional_kwargs={"from": "staff"}))
    return snapshot(c["thread"])


class Keep(BaseModel):
    keep: str = "不用"


@api.post("/api/cases/{cid}/close")
def close_case(cid: str, b: Keep):
    c = case(cid)
    c.update(keep="不用" if c.get("exc") else b.keep, st="已结案")   # 破例的决定不能变成知识
    return c


@api.post("/api/cases/{cid}/decide")
async def decide(cid: str, b: Decide):
    c = case(cid)
    if not c.get("thread"):
        raise HTTPException(409, "这张交接卡没有对应的对话")
    return await run(c["thread"], {"staff": {"case": cid, "decision": b.decision, "why": b.why}, "checked": 0})


# ---------------- 画布（调试面板） ----------------
@api.get("/api/graph")
def graph():
    g = G.get_graph()
    who = {i: (name, kind) for i, name, kind in NODES}
    return {"nodes": [{"id": n, "name": who.get(n, (n, ""))[0], "kind": who.get(n, ("", "起止"))[1]} for n in g.nodes],
            "edges": [{"from": e.source, "to": e.target} for e in g.edges]}


@api.get("/api/history/{thread}")
def history(thread: str):
    """每走一步存一份检查点，画布据此回放、回到某一步。"""
    out = []
    for st in G.get_state_history(cfg(thread)):
        v = st.values or {}
        out.append({"checkpoint": st.config["configurable"]["checkpoint_id"], "next": list(st.next),
                    "steps": len(v.get("steps", [])), "messages": len(v.get("messages", [])),
                    "pending": v.get("pending"), "at": st.created_at})
    return out


# ---------------- 画布调试 ----------------
# 每次“试一句”开一个新线程 d1、d2……，用自己的沙盒数据；断点、走一步、回到某一步改了重跑都靠 LangGraph 的检查点
DBG = {}


class Try(BaseModel):
    text: str
    bps: list = []
    one: bool = False
    fault: int = 0


class Go(BaseModel):
    thread: str
    bps: list = []
    one: bool = False
    ok: Optional[bool] = None     # 停在顾客确认卡上时，替顾客点“确认 / 先不办”


class Fork(BaseModel):
    thread: str
    checkpoint: str               # 回到这一步之前
    text: Optional[str] = None    # 把当时最后一条消息改成这样；不改就原样重跑
    bps: list = []
    one: bool = False


def stops(b):
    return "*" if b.one else (b.bps or None)


@api.post("/api/debug/start")
async def dbg_start(b: Try):
    t = f"d{len(DBG) + 1}"
    DBG[t] = world.sandbox(b.fault)
    return await run(t, {"messages": [HumanMessage(b.text)], "cust": "c1", "thread": t, "checked": 0}, stop=stops(b))


@api.post("/api/debug/go")
async def dbg_go(b: Go):
    st = G.get_state(cfg(b.thread))
    inp = Command(resume={"ok": bool(b.ok)}) if st.interrupts and b.ok is not None else None
    return await run(b.thread, inp, stop=stops(b))


def dmsg(m):
    """调试看的消息：连工具调用、工具结果、系统核对提示都给看。"""
    d = {"id": m.id, "type": m.type, "text": m.content if isinstance(m.content, str) else str(m.content)}
    if isinstance(m, AIMessage) and m.tool_calls:
        d["calls"] = [f"{c['name']}({', '.join(f'{k}={v}' for k, v in c['args'].items())})" for c in m.tool_calls]
    if getattr(m, "name", None):
        d["name"] = m.name
    kw = m.additional_kwargs or {}
    for k in ("card", "from", "media", "seen"):
        if kw.get(k):
            d[k] = kw[k]
    d["edit"] = (m.type == "human" and not d["text"].startswith("【系统核对】")) or (m.type == "ai" and not m.tool_calls and not kw.get("card")) or m.type == "tool"
    return d


def brief(v):
    return {"messages": [dmsg(m) for m in v.get("messages", [])], "pending": v.get("pending"), "handoff": v.get("handoff"), "checked": v.get("checked", 0)}


@api.get("/api/debug/{thread}/timeline")
def dbg_timeline(thread: str):
    """当前这条分支从头到现在的每一步：哪个节点、做了什么、写了什么，以及走这一步之前的检查点（回到这里改了重跑用）。"""
    chain, st = [], G.get_state(cfg(thread))
    while st:
        chain.append(st)
        st = G.get_state(st.parent_config) if st.parent_config else None
    chain.reverse()
    out = []
    for p, c in zip(chain, chain[1:]):
        src = (c.metadata or {}).get("source")
        node = "edit" if src == "update" else (p.next[0] if p.next else "")
        if node in ("", "__start__"):
            continue
        pv, cv = p.values or {}, c.values or {}
        old = {m.id: m for m in pv.get("messages", [])}
        wrote = [dmsg(m) for m in cv.get("messages", []) if m.id not in old or old[m.id].content != m.content]
        gone = [dmsg(old[i]) for i in old if i not in {m.id for m in cv.get("messages", [])}]
        out.append({"node": node, "before": p.config["configurable"]["checkpoint_id"], "after": c.config["configurable"]["checkpoint_id"],
                    "steps": cv.get("steps", [])[len(pv.get("steps", [])):], "wrote": wrote, "gone": gone,
                    "pending": [pv.get("pending"), cv.get("pending")], "handoff": [pv.get("handoff"), cv.get("handoff")],
                    "state": brief(pv), "at": c.created_at})
    head = G.get_state(cfg(thread))
    return {"thread": thread, "items": out, "next": list(head.next), "waiting": head.interrupts[0].value if head.interrupts else None,
            "messages": [x for x in map(show, (head.values or {}).get("messages", [])) if x]}


@api.post("/api/debug/fork")
async def dbg_fork(b: Fork):
    st = G.get_state({"configurable": {"thread_id": b.thread, "checkpoint_ns": "", "checkpoint_id": b.checkpoint}})
    base = conf = st.config
    if b.text is not None:
        m = st.values["messages"][-1]
        new = (ToolMessage(b.text, tool_call_id=m.tool_call_id, name=m.name, id=m.id) if m.type == "tool"
               else type(m)(b.text, id=m.id, additional_kwargs=m.additional_kwargs))
        tok = world.use(DBG[b.thread]) if b.thread in DBG else None
        try:
            conf = G.update_state(base, {"messages": [new]})
        finally:
            if tok:
                world._box.reset(tok)
    return await run(b.thread, None, conf=conf, stop=stops(b))


# ---------------- 画布配置：草稿 → 发布前复测 → 发布 ----------------
MODELS = ["glm-4-flash", "glm-4-air"]
CFGLOG = []


def full(c):
    """配置里空着的项填上默认值，网页上看到的就是实际在用的。"""
    t = c.get("temp")
    return {**c, "prompt": c.get("prompt") or brain.PROMPT, "model": c.get("model") or os.getenv("MODEL_NAME", ""),
            "temp": float(os.getenv("MODEL_TEMP", "0.2")) if t is None else t}


@api.get("/api/cfg")
def get_cfg():
    return {"cfg": full(world.W.live["cfg"]), "ver": len(CFGLOG) + 1, "log": CFGLOG, "models": MODELS, "real": bool(os.getenv("MODEL_API_KEY"))}


class Draft(BaseModel):
    cfg: dict
    note: list = []


@api.post("/api/cfg/check")
async def cfg_check(b: Draft):
    """发布前复测：线上和草稿各跑同一批题，再验三条底线。在后台线程里跑，不卡住别的请求。"""
    import asyncio

    import gate
    return await asyncio.to_thread(gate.check, full(world.W.live["cfg"]), full({**world.W.live["cfg"], **b.cfg}))


@api.post("/api/cfg/publish")
def cfg_publish(b: Draft):
    world.W.live["cfg"].update(b.cfg)
    CFGLOG.insert(0, {"ver": len(CFGLOG) + 2, "at": world.now(), "note": b.note})
    return get_cfg()


# ---------------- 平台 ----------------
@api.get("/api/info")
def info():
    return {"model": brain.model_name(), "shop": world.SHOP, "kb": len(world.W["kb"]), "cases": len(world.W["cases"]), "fault": world.W["fault"]}


# ---------------- 知识库 ----------------
# 改动存到 KB_FILE（默认 server/data/kb.json），后端重启还在；自测时设成空就不读不写
KB_FILE = os.getenv("KB_FILE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "kb.json"))
if KB_FILE and os.path.exists(KB_FILE):
    world.W.live["kb"] = json.load(open(KB_FILE, encoding="utf-8"))
for _k in world.W.live["kb"]:          # 早先存的资料没有分类，按初始分好的补上
    _k.setdefault("cat", world.CAT0.get(_k["id"], "未分类"))


def save_kb():
    if KB_FILE:
        os.makedirs(os.path.dirname(KB_FILE), exist_ok=True)
        json.dump(world.W.live["kb"], open(KB_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    threading.Thread(target=vec.sync_all, daemon=True).start()     # 知识改了，向量库跟着改（只重算改了的那几条）


@api.get("/api/kb")
def kb():
    return world.W["kb"]


class Entry(BaseModel):
    id: str = ""
    t: str
    a: str
    src: str = ""
    asks: list = []
    steps: list = []       # [{"t": 这一步怎么做, "img": "/files/xx.png"}]
    on: bool = True
    cat: str = "未分类"


@api.post("/api/kb")
def kb_save(b: Entry):
    """新建或修改一条。保存后顾客那边马上按新的答。改之前的样子记进改动记录，可以退回。"""
    if not b.t.strip() or not b.a.strip():
        raise HTTPException(400, "标题和答案都要填")
    items = world.W.live["kb"]
    e = {"t": b.t.strip(), "a": b.a.strip(), "src": b.src.strip() or "客服运营补充", "on": b.on, "up": world.now_day(),
         "cat": b.cat.strip() or "未分类", "asks": list(dict.fromkeys(x.strip() for x in b.asks if x.strip())),
         "steps": [x for x in b.steps if (x.get("t") or "").strip()]}
    old = next((x for x in items if x["id"] == b.id), None)
    if old:
        keep = {x: old.get(x) for x in HIST}
        if any(keep[x] != e.get(x) for x in HIST):
            old["hist"] = ([{"at": library.now(), **keep}] + old.get("hist", []))[:12]
        old.update(e)
    else:
        n = max([int(x["id"][1:]) for x in items if x["id"][1:].isdigit()] + [0]) + 1
        old = {"id": f"k{n}", **e, "hist": []}
        items.append(old)
    save_kb()
    return old


HIST = ("t", "a", "src", "cat", "asks", "steps", "on")   # 改动记录存这些


@api.get("/api/kb/stats")
def kb_stats():
    """每条知识被用了几次、用了以后答好没有、顾客点了几次“没解决”或“图对不上”、最近 7 天每天几次、顾客最近的原话。"""
    by_t = {k["t"]: k["id"] for k in world.W.live["kb"]}
    days = [(datetime.now(world.BJ) - timedelta(days=6 - i)).strftime("%Y-%m-%d") for i in range(7)]
    out = {}
    def one(kid):
        return out.setdefault(kid, {"use": 0, "good": 0, "un": 0, "diff": 0, "last": "", "qs": [], "days": [0] * 7})
    for r in ops.D["log"]:
        for t in r["kb"]:
            if t not in by_t:
                continue
            s = one(by_t[t])
            s["use"] += 1
            s["good"] += r["out"] in ("AI 答好", "AI 办好")
            s["last"] = r["at"]
            if r["at"][:10] in days:
                s["days"][days.index(r["at"][:10])] += 1
            if r["q"] not in s["qs"]:
                s["qs"].insert(0, r["q"])
    for n in ops.D["needs"]:
        key = n.get("key") or ""
        if key.startswith(("un:", "diff:")) and n.get("target"):
            one(n["target"])["un" if key.startswith("un:") else "diff"] += n["cnt"]
    for s in out.values():
        s["qs"] = s["qs"][:8]
    return out


class AskFor(BaseModel):
    t: str = ""
    a: str = ""
    asks: list = []


@api.post("/api/kb/asks")
def kb_asks(b: AskFor):
    """AI 补问法：照标题和答案，想顾客还会怎么问（口语、错别字、只说现象不说名词的）。"""
    j = ops._llm_json(f"客服知识：{b.t}\n答案：{b.a}\n已有问法：{b.asks}\n"
                      "顾客还会怎么问这件事？写 8 种和已有问法不重复的说法：口语、短句、只说现象不说专业名词的、带点错别字的都要有，每种不超过 14 个字。"
                      "只回 JSON：{\"asks\": [\"...\"]}")
    if j is None:
        raise HTTPException(503, "没配模型，补不了问法")
    have = set(b.asks)
    return [x.strip() for x in j.get("asks", []) if isinstance(x, str) and x.strip() and x.strip() not in have][:8]


@api.delete("/api/kb/{kid}")
def kb_del(kid: str):
    items = world.W.live["kb"]
    if not any(x["id"] == kid for x in items):
        raise HTTPException(404, "没有这一条")
    world.W.live["kb"] = [x for x in items if x["id"] != kid]
    save_kb()
    return {"ok": True}


class Ask(BaseModel):
    q: str
    min: Optional[float] = None      # 试别的门槛：不填就用画布上配的
    vmin: Optional[float] = None
    rmin: Optional[float] = None


def _cfg(b):
    cfg = dict(world.W.live["cfg"])
    for k in ("min", "vmin", "rmin"):
        if getattr(b, k) is not None:
            cfg[k] = getattr(b, k)
    return cfg


def _probe(q, cfg):
    rows = world.scores(q, world.W.live["kb"], cfg)
    hits = [x for x in rows if x["hit"]][:cfg["topk"]]
    return {"min": cfg["min"], "vmin": cfg.get("vmin"), "rmin": cfg.get("rmin", 0.15), "cand": cfg.get("cand", 5), "topk": cfg["topk"],
            "vector": bool(world._embedder()), "rerank": any(x["rr"] is not None for x in rows), "rmodel": rerank.info()["model"],
            "rows": [{"id": x["k"]["id"], "t": x["k"]["t"], "on": x["k"]["on"], "lex": x["lex"], "vec": x["vec"], "bm25": x["bm25"],
                      "rrf": x["rrf"], "cand": x["cand"], "rr": x["rr"], "hit": x["hit"], "used": any(x is h for h in hits)} for x in rows]}


@api.post("/api/kb/test")
def kb_test(b: Ask):
    """试一下：这句话会找到哪几条，两种分数各多少，门槛是多少。"""
    return _probe(b.q, _cfg(b))


class Batch(BaseModel):
    qs: list
    min: Optional[float] = None
    vmin: Optional[float] = None
    rmin: Optional[float] = None


@api.post("/api/kb/batch")
async def kb_batch(b: Batch):
    """一次试一批问题：每句找到哪几条、最高分多少。可以带一组试用门槛，和现在的门槛对比。"""
    qs = [q.strip() for q in b.qs if q.strip()][:40]
    def run(cfg):
        out = []
        for q in qs:
            r = _probe(q, cfg)
            top = r["rows"][0] if r["rows"] else None
            out.append({"q": q, "used": [{"id": x["id"], "t": x["t"]} for x in r["rows"] if x["used"]],
                        "top": top and {"t": top["t"], "lex": top["lex"], "vec": top["vec"], "rr": top["rr"]}})
        return out
    cur = world.W.live["cfg"]
    res = {"min": cur["min"], "vmin": cur.get("vmin"), "rmin": cur.get("rmin", 0.15), "rerank": rerank.on(), "now": await asyncio.to_thread(run, dict(cur))}
    if b.min is not None or b.vmin is not None or b.rmin is not None:
        t = _cfg(b)
        res.update(tmin=t["min"], tvmin=t.get("vmin"), trmin=t.get("rmin"), trial=await asyncio.to_thread(run, t))
    return res


@api.get("/api/kb/asked")
def kb_asked():
    """顾客最近真问过的话（去重），检索测试可以一键拿来试。"""
    return list(dict.fromkeys(r["q"] for r in reversed(ops.D["log"]) if not r["q"].startswith("（")))[:30]


# ---------------- 资料库 ----------------
def _view(d):
    v = library.view(d)
    for c in v["chunks"]:
        c["vec"] = vec.stored(d["id"], c["i"], c["t"] + "\n" + c["x"])
    return v


def _resync():
    """资料变了：把段落同步进向量库（只算改了的）。出错不挡上传，网页上能看到哪些段还没入库。"""
    vec.sync_all()


@api.get("/api/docs")
def docs():
    return [_view(d) for d in library.D["docs"]]


@api.get("/api/vec")
def vec_info():
    """向量数据库现在的状态：连没连上、存了多少条知识和段落、向量多少维。"""
    return vec.info()


@api.post("/api/vec/sync")
def vec_sync():
    r = vec.sync_all()
    return {**vec.info(), "sync": r}


@api.get("/api/docs/search")
def doc_search(q: str, n: int = 8):
    """在全部资料段落里按意思找（向量检索）。"""
    if not q.strip():
        return []
    if not vec.on():
        raise HTTPException(503, vec.info()["err"] or "向量库不能用")
    have = library.kb_by_cite()
    out = [{**h, "kid": (have.get(h["cite"]) or {}).get("id")} for h in vec.search_chunks(q, max(1, min(20, n)))]
    for h in out[:3]:                     # 前三条记成“被搜到”，资料监控页看
        library.hit(h["did"], h["i"], "search", q)
    library.save()
    return out


@api.post("/api/docs")
async def doc_add(req: Request, name: str):
    """网页把文件内容 POST 过来（?name=原文件名）：读出文字，按标题切好段。"""
    data = await req.body()
    if len(data) > 20 * 1024 * 1024:
        raise HTTPException(413, "文件不能超过 20 MB")
    try:
        d = await asyncio.to_thread(library.add, name, data)
        await asyncio.to_thread(_resync)
        return _view(d)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(400, f"文件读不出来：{e}")


def _doc(did):
    d = library.get(did)
    if not d:
        raise HTTPException(404, "没有这份资料")
    return d


class Split(BaseModel):
    by: str = "title"       # title 按标题 / para 按段落
    size: int = 300


@api.post("/api/docs/{did}/split")
def doc_split(did: str, b: Split):
    """换一种切法重新切。已经收进知识库的知识不受影响。"""
    d = _doc(did)
    d.update(by="para" if b.by == "para" else "title", size=max(80, min(1200, b.size)))
    library.chunk(d)
    library.save()
    _resync()
    return _view(d)


@api.delete("/api/docs/{did}")
def doc_del(did: str):
    _doc(did)
    library.remove(did)
    _resync()
    return {"ok": True}


@api.get("/api/docs/{did}/file")
def doc_file(did: str):
    """上传的原文件（预览 PDF 用，浏览器里直接打开，不下载）。"""
    from fastapi.responses import FileResponse
    f = library.file_of(_doc(did))
    if not f:
        raise HTTPException(404, "这份资料没有留原文件")
    mt = {".pdf": "application/pdf", ".txt": "text/plain; charset=utf-8", ".md": "text/markdown; charset=utf-8"}.get(os.path.splitext(f)[1], "application/octet-stream")
    return FileResponse(f, media_type=mt, headers={"Content-Disposition": "inline"})


@api.get("/api/docs/{did}/preview")
def doc_preview(did: str):
    return library.preview(_doc(did))


@api.get("/api/docs/{did}/monitor")
def doc_monitor(did: str):
    """一份资料的监控：向量库里存了几个点、每段的向量情况；被搜到几次、哪几段、最近搜的原话；收成的知识被客服用了几次、答好多少。"""
    d = _doc(did)
    v = _view(d)
    h = library.D["hits"].get(did) or {"search": 0, "basis": 0, "ck": {}, "days": {}, "qs": [], "last": ""}
    days = [(datetime.now(world.BJ) - timedelta(days=6 - i)).strftime("%Y-%m-%d") for i in range(7)]
    st = kb_stats()
    vq = {"ok": False, "points": 0, "terms": {}, "dim": None, "err": ""}
    if vec.on():
        try:
            vq.update(vec.doc_points(did, [c["i"] for c in d["chunks"]]), ok=True)
        except Exception as e:
            vq["err"] = f"{type(e).__name__}"
    else:
        vq["err"] = vec.info()["err"] or "向量库不能用"
    rows = []
    for c in v["chunks"]:
        s = st.get(c["kid"]) or {}
        rows.append({"i": c["i"], "t": c["t"], "cite": c["cite"], "len": len(c["x"]), "vec": c["vec"], "terms": vq["terms"].get(str(c["i"])),
                     "hits": h["ck"].get(str(c["i"]), 0), "kid": c["kid"], "use": s.get("use", 0), "good": s.get("good", 0), "un": s.get("un", 0)})
    return {"id": did, "name": d["name"], "chunks": len(rows), "stored": sum(r["vec"] for r in rows), "vq": vq,
            "hits": {"search": h["search"], "basis": h["basis"], "last": h["last"], "qs": h["qs"], "days": [h["days"].get(x, 0) for x in days], "dates": [x[5:] for x in days]},
            "kb": {"n": sum(bool(r["kid"]) for r in rows), "use": sum(r["use"] for r in rows), "good": sum(r["good"] for r in rows), "un": sum(r["un"] for r in rows)},
            "rows": rows}


class Piece(BaseModel):
    i: int


@api.post("/api/docs/{did}/draft")
def doc_draft(did: str, b: Piece):
    """把一段原文拟成一条知识（标题、答案、顾客会怎么问、分类），只许用原文里有的；人看过再保存。"""
    d = _doc(did)
    c = next((x for x in d["chunks"] if x["i"] == b.i), None)
    if not c:
        raise HTTPException(404, "没有这一段")
    j = ops._llm_json(f"下面是资料原文（{c['cite']}）：\n{c['x']}\n\n把它写成一条客服知识，只能用原文里有的内容，不许补充。"
                      f"分类从这几个里选一个：{'、'.join(world.CATS)}。只回 JSON："
                      "{\"t\": \"标题，不超过 12 个字，写顾客关心的事\", \"a\": \"答案，先结论再步骤，不超过 150 字\", "
                      "\"asks\": [\"顾客会怎么问，5 种口语说法\"], \"cat\": \"分类\"}") or {}
    cat = j.get("cat") if j.get("cat") in world.CATS else "未分类"
    return {"t": (j.get("t") or c["t"])[:20], "a": j.get("a") or c["x"], "src": c["cite"], "cat": cat,
            "asks": [x for x in j.get("asks", []) if isinstance(x, str)][:8], "steps": [], "on": True, "ai": bool(j)}


@api.get("/api/orders/{cust}")
def orders(cust: str):
    return {oid: o for oid, o in world.W["orders"].items() if o["c"] == cust}


class Fault(BaseModel):
    mode: int


@api.post("/api/fault")
def fault(b: Fault):
    """演示用：0 正常；1 接口没回音但其实办成了；2 一直办不成。"""
    world.W["fault"] = b.mode
    return {"fault": b.mode}


@api.post("/api/reset")
def reset():
    world.reset()
    return {"ok": True}


# ---------------- 看板与需求卡 ----------------
@api.get("/api/log")
def log():
    """每一轮顾客对话（看板画图用）。"""
    return {"log": ops.D["log"], "track": ops.D["track"]}


class Track(BaseModel):
    delta: dict


@api.post("/api/track")
def track(b: Track):
    """页面埋点：看图翻页、点按钮、打字等次数的增量。"""
    ops.track(b.delta)
    return {"ok": True}


@api.get("/api/needs")
def needs():
    return ops.D["needs"]


class Note(BaseModel):
    kid: str
    q: str = ""
    what: str = "没解决"     # 没解决 / 我这里不一样：xx


@api.post("/api/needs/note")
def need_note(b: Note):
    """顾客点了“没解决”或看图时点了“我这里不一样”：有资料但没答好，收成需求卡。"""
    k = next((x for x in world.W.live["kb"] if x["id"] == b.kid), None)
    if not k:
        raise HTTPException(404, "没有这条资料")
    if b.what == "没解决":
        ops.collect("有资料没答好", b.q or k["t"], f"答了《{k['t']}》，顾客说没解决", target=k["id"], key="un:" + k["id"])
    else:
        ops.collect("有资料没答好", f"《{k['t']}》{b.what}", "顾客看图时说界面和图对不上，要人核对截图", target=k["id"], key="diff:" + k["id"])
    return {"ok": True}


def _need(nid):
    n = next((x for x in ops.D["needs"] if x["id"] == nid), None)
    if not n:
        raise HTTPException(404, "没有这张需求卡")
    return n


_retest_G = build()


@api.post("/api/needs/{nid}/retest")
async def need_retest(nid: str):
    """用顾客原话在沙盒里重问：改之前、改之后。"""
    import eval as ev
    n = _need(nid)

    def ask(q):
        r = ev.run_case(_retest_G, 0, [q])
        return (r.last or (r.card or {}).get("title", "") or "（没有回复）").strip()
    return await asyncio.to_thread(ops.retest, n, ask)


@api.post("/api/needs/{nid}/publish")
def need_publish(nid: str):
    """发布：拟好的这条进知识库（有目标资料就并进那条）。"""
    n = _need(nid)
    if not n["draft"]:
        raise HTTPException(400, "这张卡没有拟好的资料")
    n["draft"]["asks"] = list(dict.fromkeys(n["draft"]["asks"] + n["words"][:8]))   # 后来归进来的原话也当问法
    items = world.W.live["kb"]
    k = next((x for x in items if x["id"] == n.get("target")), None)
    if k:
        k["hist"] = ([{"at": library.now(), **{x: k.get(x) for x in HIST}}] + k.get("hist", []))[:12]
        k.update(a=n["draft"]["a"], asks=list(dict.fromkeys(k["asks"] + n["draft"]["asks"])), up=world.now_day())
    else:
        k = {"id": "k" + str(max([int(x["id"][1:]) for x in items if x["id"][1:].isdigit()] + [0]) + 1), "on": True, "steps": [],
             "up": world.now_day(), "cat": "未分类", "hist": [], **{x: n["draft"][x] for x in ("t", "a", "src", "asks")}}
        items.append(k)
    save_kb()
    n.update(st="已发布", fresh=False, kid=k["id"])
    ops.save()
    return n


@api.post("/api/needs/{nid}/skip")
def need_skip(nid: str):
    _need(nid).update(st="不处理", fresh=False)
    ops.save()
    return {"ok": True}


# ---------------- 网页 ----------------
# 打包好的网页由同一个服务提供，开一个程序就能用。打包时（npx vite build）会自动复制一份到 server/page，跟代码一起提交，
# 别的电脑拉下代码就能直接跑，不用装 node
from fastapi.responses import FileResponse  # noqa: E402

PAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "page")

os.makedirs(world.UP, exist_ok=True)
api.mount("/files", StaticFiles(directory=world.UP), name="files")


@api.get("/favicon.ico")
@api.get("/favicon-{v}.ico")        # 打包后的网页引用带哈希的文件名，同一个图标
def icon(v: str = ""):
    return FileResponse(os.path.join(PAGE, "favicon.ico"))


@api.get("/")
def page():
    f = os.path.join(PAGE, "index.html")
    if not os.path.exists(f):
        raise HTTPException(404, "网页还没打包：到 web-art 目录运行 npx vite build")
    return FileResponse(f)
