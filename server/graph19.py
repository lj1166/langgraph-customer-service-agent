"""对照组：19 步细分版。只用于对比实验（eval.py --g19），不接网页。

和主图（graph.py，六个节点、模型只占一个）不同，这一版把每个要判断的环节都拆成单独一步，
其中 7 步各调一次模型：意图识别、拆成几件事、换说法再找、组织回答、自查、缺参追问、整理交接卡。
订单、资料、本人订单、7 天退货期、确认卡、办理与重试都和主图用同一套代码（world.py、graph.py 里的同名函数），
所以两版的差别只在“流程拆多细、让模型判断几次”。

  记起顾客(代码) → 意图识别(模型) → 拆成几件事(模型，只有一件就跳过) → 分派(代码)
    问怎么用：知识检索(代码) → 没找到：换说法再找(模型) → 再检索一次 → 组织回答(模型) → 自查(模型)
    涉及订单：权限判定(代码) → 核对规则(代码) → 能办：等顾客确认(人) → 提交办理(代码) → 核实办成没有(代码)
                                              → 试满了：异常兜底(代码) → 整理交接卡
                              缺哪一单 / 缺时间：缺参追问(模型)
                              超出规则：整理交接卡(模型) → 人来定(人)
    找人工：整理交接卡(模型) → 人来定(人)
  收尾(代码)：还有下一件就回到分派 → 回应并记住(代码)
"""
import json
import operator
import os
import re
from typing import Annotated, Optional, TypedDict

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.types import interrupt

import brain
import graph as G6
import runlog
from world import RETURN_DAYS, SHOP, SLOTS, W, finish, lookup, mine, now, resolve, search, submit

INTENTS = {"ask": "问怎么用、问规则或收费", "order": "查订单", "canret": "问自己某一单能不能退", "return": "要退货",
           "install": "约上门安装", "human": "找人工", "chat": "闲聊或和本店无关"}
# 和主图提示词第 4 条同样的区分，免得对照组吃亏
HINT = """区分：
- 问退货规则、退货条件、几天能退、上门要不要钱、套装够不够大这类不针对自己某一单的问题，是 ask。
- 问自己买的某件东西还能不能退，是 canret；明确说要退货才是 return。
- 明确要预约上门才是 install；只是问上门收费是 ask。"""
NO_DATA = "资料里没有查到这一条，我不猜。需要的话我帮你转人工。"


class State(TypedDict, total=False):
    messages: Annotated[list, add_messages]
    steps: Annotated[list, operator.add]
    cust: str
    thread: str
    orders: str                 # 记起顾客时整理好的订单清单（给模型看）
    intents: list               # 意图识别的结果
    tasks: list                 # 拆好、还没办的事
    cur: Optional[dict]         # 正在办的这件
    hits: list
    tried: int                  # 这件事换说法找过几次
    parts: list                 # 每件事的答复，收尾时合成一条
    pending: Optional[dict]
    handoff: Optional[dict]
    staff: Optional[dict]
    tries: int                  # 这次办理提交了几次
    checked: int


def step(node, d, kind=""):
    return {"n": node, "d": d, "k": kind, "at": now()}


# ---------------- 调模型（不带工具，只要文字或 JSON） ----------------
_llm = {}


def ask_model(node, system, user):
    t = W["cfg"].get("temp")
    temp = float(os.getenv("MODEL_TEMP", "0.2")) if t is None else float(t)
    key = (brain.model_name(), temp)
    if key not in _llm:
        from langchain_openai import ChatOpenAI
        _llm[key] = ChatOpenAI(model=key[0], base_url=os.getenv("MODEL_BASE_URL"), api_key=os.getenv("MODEL_API_KEY"), temperature=temp, timeout=60)
    with runlog.span("llm", node=node, model=key[0], temp=temp, system=system, input=[{"type": "human", "text": user}]) as e:
        r = _llm[key].invoke([SystemMessage(system), HumanMessage(user)])
        e["out"] = {"type": "ai", "text": r.content}
        e["usage"] = getattr(r, "usage_metadata", None) or {}
    return (r.content or "").strip()


def as_json(t, dflt):
    m = re.search(r"\{.*\}|\[.*\]", t, re.S)
    try:
        return json.loads(m.group(0)) if m else dflt
    except ValueError:
        return dflt


def talk(s, n=6):
    """最近几句对话，给意图识别和追问看。"""
    out = []
    for m in s["messages"][-n:]:
        if isinstance(m, HumanMessage):
            out.append("顾客：" + brain.words(m))
        elif isinstance(m, AIMessage) and m.content:
            out.append("客服：" + m.content)
    return "\n".join(out)


# ---------------- 接待 ----------------
def recall(s: State):
    lst = [f"{i}：{W['orders'][i]['item']}，签收 {W['orders'][i]['days']} 天，{W['orders'][i]['price']} 元" for i in mine(s["cust"])]
    return {"orders": "\n".join(lst) or "（没有订单）", "parts": [], "tasks": [], "cur": None, "pending": None, "handoff": None,
            "steps": [step("记起顾客", f"认出顾客，带上 {len(lst)} 张订单")]}


UNDERSTAND = """你是网店客服的意图识别环节。读最近的对话，判断顾客最后一句（结合上文）想做哪几件事。
意图只能从下面选：
{opts}
顾客说商品名时，按顾客订单对到单号；说的单号不在订单里也照原样填。可约上门时段只有：{slots}，顾客说了别的时间就原样填。
{hint}
只输出 JSON：{{"intents": [{{"intent": "意图代号", "order": "单号或空", "slot": "时间或空"}}]}}"""


def understand(s: State):
    sysm = UNDERSTAND.format(opts="\n".join(f"{k}：{v}" for k, v in INTENTS.items()), slots="、".join(SLOTS), hint=HINT)
    out = as_json(ask_model("意图识别", sysm, f"【顾客订单】\n{s['orders']}\n【对话】\n{talk(s)}"), {})
    got = [x for x in (out.get("intents") if isinstance(out, dict) else out) or [] if isinstance(x, dict) and x.get("intent") in INTENTS]
    got = got or [{"intent": "ask"}]
    return {"intents": got, "steps": [step("意图识别", "听出：" + "、".join(INTENTS[x["intent"]] for x in got), "模型")]}


PLAN = """你是网店客服的拆分环节。顾客一句话里有几件事，已经识别出来了。把顾客的话拆开，每件事写成一句独立、完整的问题。
只输出 JSON：{"tasks": [{"intent": "意图代号", "q": "这件事的问题"}]}，顺序和数量与给出的意图一致。"""


def plan(s: State):
    words = brain.words(G6.lastsaid(s))
    if len(s["intents"]) == 1:
        x = s["intents"][0]
        return {"tasks": [{**x, "q": words}]}
    out = as_json(ask_model("拆成几件事", PLAN, f"顾客原话：{words}\n意图：{json.dumps([x['intent'] for x in s['intents']])}"), {})
    qs = [x.get("q", "") for x in (out.get("tasks") if isinstance(out, dict) else []) or [] if isinstance(x, dict)]
    tasks = [{**x, "q": qs[i] if i < len(qs) and qs[i] else words} for i, x in enumerate(s["intents"])]
    return {"tasks": tasks, "steps": [step("拆成几件事", " / ".join(t["q"] for t in tasks), "模型")]}


def dispatch(s: State):
    t, rest = s["tasks"][0], s["tasks"][1:]
    return {"cur": t, "tasks": rest, "hits": [], "tried": 0, "tries": 0,
            "steps": [step("分派", f"办「{INTENTS[t['intent']]}」：{t.get('q', '')}")]}


def after_dispatch(s: State):
    i = s["cur"]["intent"]
    if i in ("ask", "chat"):
        return "retrieve"
    if i == "human":
        return "card"
    if i == "order":
        return "own"
    oid = resolve(s["cust"], s["cur"].get("order", ""))
    if not oid and not s["cur"].get("order"):
        return "ask"
    return "own"


# ---------------- 知识顾问 ----------------
def retrieve(s: State):
    q = s["cur"].get("q2") or s["cur"]["q"]
    hits = search(q, why="知识检索")
    return {"hits": [{"t": k["t"], "a": k["a"], "src": k["src"], "s": sc} for sc, k in hits],
            "steps": [step("知识检索", f"查资料「{q}」→ " + (f"《{hits[0][1]['t']}》{hits[0][0]}" if hits else "没有够格的资料"))]}


def after_retrieve(s: State):
    return "answer" if s["hits"] or s["tried"] >= 1 else "rewrite"


REWRITE = f"你是「{SHOP}」路由器网店客服的检索改写环节。资料库按原话没查到，把顾客的问题换成资料手册里常用的说法，只输出改写后的一句话。"


def rewrite(s: State):
    q2 = ask_model("换说法再找", REWRITE, s["cur"]["q"]).splitlines()[0][:60] if s["cur"]["q"] else ""
    return {"cur": {**s["cur"], "q2": q2}, "tried": s["tried"] + 1, "steps": [step("换说法再找", f"改成「{q2}」", "模型")]}


ANSWER = f"""你是「{SHOP}」网店的客服，店里卖家用路由器和全屋 Wi-Fi 套装。只按下面【资料】回答顾客这一个问题，先给结论，简短。
末尾写“依据：来源名”。资料里没有的，直说“资料里没有这一条”，可以提出帮忙转人工，绝不用常识补。"""


def answer(s: State):
    ref = "\n".join(f"《{h['t']}》{h['a']}（来源：{h['src']}）" for h in s["hits"]) or "（没有查到资料）"
    a = ask_model("组织回答", ANSWER, f"【资料】\n{ref}\n【顾客的问题】{s['cur']['q']}")
    return {"cur": {**s["cur"], "a": a}, "steps": [step("组织回答", "写好这件的回答", "模型")]}


CHECK = "你是客服回答的自查环节。看下面的回答，每一句是否都能在【资料】里找到依据（客套话、提出转人工不算）。只回一个字：是 或 否。"


def check(s: State):
    ref = "\n".join(f"《{h['t']}》{h['a']}（来源：{h['src']}）" for h in s["hits"]) or "（没有资料）"
    v = ask_model("自查", CHECK, f"【资料】\n{ref}\n【回答】\n{s['cur']['a']}")
    if v.startswith("否"):
        return {"parts": s["parts"] + [NO_DATA], "steps": [step("自查", "有内容找不到依据，换成直说没有", "拦下")]}
    return {"parts": s["parts"] + [s["cur"]["a"]], "steps": [step("自查", "都有依据", "模型")]}


# ---------------- 业务办理 ----------------
def own(s: State):
    c = s["cur"]
    ref = c.get("order", "")
    oid = resolve(s["cust"], ref)
    oid = oid if oid in mine(s["cust"]) else ""
    if c["intent"] == "order" and not ref:
        return {"steps": [step("权限判定", "没说哪一单，查本人全部订单")]}
    if not oid:
        return {"cur": {**c, "deny": 1}, "parts": s["parts"] + ["在你的订单里没有查到这一单。"],
                "steps": [step("权限判定", f"{ref or '空单号'} 不是本人订单，拒绝", "拦下")]}
    return {"cur": {**c, "order": oid}, "steps": [step("权限判定", f"{oid} 是本人订单，允许")]}


def after_own(s: State):
    return "collect" if s["cur"].get("deny") else "biz"


def biz(s: State):
    c, cust = s["cur"], s["cust"]
    i, oid = c["intent"], c.get("order", "")
    if i == "order" and not oid:
        lst = "；".join(f"{W['orders'][x]['item']}（{x}）" for x in mine(cust))
        return {"cur": {**c, "go": "collect"}, "parts": s["parts"] + [f"你的订单：{lst}。"], "steps": [step("核对规则", f"列出本人订单 {len(mine(cust))} 张")]}
    o = W["orders"][oid]
    if i == "order":
        return {"cur": {**c, "go": "collect"}, "parts": s["parts"] + [f"{oid}：{o['item']}，{o['price']} 元，{o['st']}。"], "steps": [step("核对规则", f"查订单 {oid}")]}
    if i == "canret":
        return {"cur": {**c, "go": "collect"}, "parts": s["parts"] + [G6.can_return(o).replace("可以退", f"{o['item']}可以退") + "（依据：售后政策第 2 条）"],
                "steps": [step("核对规则", f"{oid} 签收 {o['days']} 天，对照 {RETURN_DAYS} 天退货期")]}
    if i == "return":
        if W["done"].get(f"return/{oid}"):
            return {"cur": {**c, "go": "collect"}, "parts": s["parts"] + ["这一单已经办过，不重复办。"], "steps": [step("核对规则", "已经办过", "拦下")]}
        if o["days"] > RETURN_DAYS:
            return {"cur": {**c, "go": "card"}, "handoff": {"intent": "return", "order": oid, "reason": "超过退货期，要不要破例由人定"},
                    "steps": [step("核对规则", f"签收 {o['days']} 天 > {RETURN_DAYS} 天，超出规则", "拦下")]}
        return {"cur": {**c, "go": "confirm"}, "pending": {"kind": "return", "order": oid, "slot": ""}, "steps": [step("核对规则", "能办，出确认卡")]}
    slot = c.get("slot", "")
    if slot not in SLOTS:
        return {"cur": {**c, "go": "ask", "need": "slot"}, "steps": [step("核对规则", f"时间「{slot}」不在可约时段，缺时间")]}
    return {"cur": {**c, "go": "confirm"}, "pending": {"kind": "install", "order": oid, "slot": slot}, "steps": [step("核对规则", "能办，出确认卡")]}


def after_biz(s: State):
    return s["cur"]["go"]


ASK = f"""你是「{SHOP}」网店客服的追问环节。顾客要办的事还缺信息，问顾客一句，缺什么问什么，把能选的列出来让顾客选，不替顾客选。只输出这一句话。"""


def ask(s: State):
    c = s["cur"]
    if c.get("need") == "slot":
        need = "上门时间。可约时段只有：" + "、".join(SLOTS)
    else:
        need = "是哪一单。顾客的订单：\n" + s["orders"]
    q = ask_model("缺参追问", ASK, f"【要办的事】{INTENTS[c['intent']]}\n【缺的】{need}\n【对话】\n{talk(s)}")
    return {"parts": s["parts"] + [q], "steps": [step("缺参追问", "问顾客：" + q[:30], "模型")]}


def confirm(s: State):
    ans = interrupt({"type": "confirm", "card": G6.card(s["pending"])})
    if ans.get("ok"):
        return {"steps": [step("等顾客确认", "顾客点了确认", "人")]}
    return {"pending": None, "parts": s["parts"] + ["好的，没有提交。"], "steps": [step("等顾客确认", "顾客不办了", "人")]}


def after_confirm(s: State):
    return "submit" if s.get("pending") else "collect"


def do_submit(s: State):
    p = s["pending"]
    echo, no = submit(p["kind"], p["order"], p["slot"])
    n = s.get("tries", 0) + 1
    return {"tries": n, "cur": {**s["cur"], "echo": echo, "no": no}, "steps": [step("提交办理", f"第 {n} 次提交" + ("，办成" if echo else "，没有回音"))]}


def verify(s: State):
    c, p = s["cur"], s["pending"]
    no = c.get("no") if c.get("echo") else lookup(p["kind"], p["order"])
    if no:
        finish(p["kind"], p["order"], p["slot"])
        nxt = "快递会上门取件，收到后退款。" if p["kind"] == "return" else f"师傅{p['slot']}上门，会提前电话联系。"
        return {"pending": None, "cur": {**c, "go": "collect"}, "parts": s["parts"] + [f"{G6.NAME[p['kind']]}已办好，单号 {no}。{nxt}"],
                "steps": [step("核实办成没有", "单子已在，办成了")]}
    go = "submit" if s["tries"] < 1 + G6.RETRY() else "fallback"
    return {"cur": {**c, "go": go}, "steps": [step("核实办成没有", "没有单子" + ("，再试" if go == "submit" else "，试满了"))]}


def after_verify(s: State):
    return s["cur"]["go"]


def fallback(s: State):
    p = s["pending"]
    return {"pending": None, "parts": s["parts"] + [f"{G6.NAME[p['kind']]}没有办成，没有产生单子。我帮你转给人工。"],
            "handoff": {**p, "intent": p["kind"], "reason": f"提交 {s['tries']} 次接口都没有回音，核实没有产生单子"},
            "steps": [step("异常兜底", f"试了 {s['tries']} 次，停手", "拦下")]}


# ---------------- 人工协调 ----------------
CARD = "你是客服交接环节。把下面这段对话压成一句话，告诉人工客服顾客要什么、卡在哪。只输出这一句。"


def card(s: State):
    h = s.get("handoff") or {"intent": "human", "order": "", "reason": "顾客要求人工"}
    one = ask_model("整理交接卡", CARD, talk(s, 10))
    out = G6.human({**s, "handoff": h})
    W["cases"][0]["one"] = one[:60]
    return {"handoff": None, "parts": s["parts"] + ["已帮你转人工，客服会尽快处理。"],
            "steps": [step("整理交接卡", f"{W['cases'][0]['id']}：{one[:30]}", "模型")] + out["steps"]}


def human(s: State):
    """客服运营在交接卡上做了决定：照主图的“人来定”回到流程。"""
    out = G6.human(s)
    if out.get("pending"):
        out["cur"] = {"intent": "return"}
        out["parts"] = [out["messages"][0].content]
        out.pop("messages")
    return out


def after_human(s: State):
    return "submit" if s.get("pending") else "reply"


# ---------------- 收口 ----------------
def collect(s: State):
    return {"steps": [step("收尾", "还有下一件" if s["tasks"] else "都办完了")]}


def after_collect(s: State):
    return "dispatch" if s["tasks"] else "reply"


def reply(s: State):
    text = "\n".join(p for p in s.get("parts", []) if p) or "好的。"
    return {"messages": [AIMessage(text)], "parts": [], "steps": [step("回应并记住", "合成回应")]}


def entry(s: State):
    return "human" if s.get("staff") else "recall"


def build(checkpointer=None):
    g = StateGraph(State)
    for fn in (recall, understand, plan, dispatch, retrieve, rewrite, answer, check, own, biz, ask, confirm, verify, fallback, card, human, collect, reply):
        g.add_node(fn.__name__, fn)
    g.add_node("submit", do_submit)
    g.add_conditional_edges(START, entry, ["recall", "human"])
    g.add_edge("recall", "understand")
    g.add_edge("understand", "plan")
    g.add_edge("plan", "dispatch")
    g.add_conditional_edges("dispatch", after_dispatch, ["retrieve", "card", "own", "ask"])
    g.add_conditional_edges("retrieve", after_retrieve, ["answer", "rewrite"])
    g.add_edge("rewrite", "retrieve")
    g.add_edge("answer", "check")
    g.add_edge("check", "collect")
    g.add_conditional_edges("own", after_own, ["collect", "biz"])
    g.add_conditional_edges("biz", after_biz, ["collect", "confirm", "card", "ask"])
    g.add_edge("ask", "collect")
    g.add_conditional_edges("confirm", after_confirm, ["submit", "collect"])
    g.add_edge("submit", "verify")
    g.add_conditional_edges("verify", after_verify, ["collect", "submit", "fallback"])
    g.add_edge("fallback", "card")
    g.add_edge("card", "collect")
    g.add_conditional_edges("human", after_human, ["submit", "reply"])
    g.add_conditional_edges("collect", after_collect, ["dispatch", "reply"])
    g.add_edge("reply", END)
    return g.compile(checkpointer=checkpointer or MemorySaver())
