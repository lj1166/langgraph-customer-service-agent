"""客服智能体的 LangGraph 图。

六个节点，三种颜色（模型 / 系统 / 人）：
  客服（模型）    听懂、查资料、追问、组织回复；只能“提议”办事，不能直接办
  系统把关（代码）执行工具；本人订单、7 天退货期、已办不重办都在这里卡
  回话核对（代码）回复发出前核对单号、金额、天数，必须在办事记录里找得到
  顾客确认（人）  interrupt 停住，等顾客点“确认 / 不办了”
  办理（代码）    提交；没回音先查办成没有再决定，不盲目重交；试 3 次停手
  人来定（人）    整理交接卡；客服运营的决定从这里回到流程
"""
import json
import operator
import re
from typing import Annotated, Optional, TypedDict

from langchain_core.messages import AIMessage, HumanMessage, RemoveMessage, ToolMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.types import interrupt

import brain
from world import SLOTS, RETURN_DAYS, W, finish, lookup, mine, now, search, submit

RETRY = 2  # 没办成最多再试 2 次


class State(TypedDict, total=False):
    messages: Annotated[list, add_messages]
    steps: Annotated[list, operator.add]   # 走过的每一步，给画布和看板用
    cust: str
    pending: Optional[dict]                # 等顾客确认、或确认后要办的事
    handoff: Optional[dict]                # 要转给人的原因
    staff: Optional[dict]                  # 客服运营的决定
    checked: int


def step(node, d, kind=""):
    return {"n": node, "d": d, "k": kind, "at": now()}


def J(x):
    return json.dumps(x, ensure_ascii=False)


# ---------------- 客服（模型） ----------------
def agent(s: State):
    msg = brain.think(s["messages"])
    if msg.tool_calls:
        d = "、".join(f"{c['name']}({', '.join(str(v) for v in c['args'].values())})" for c in msg.tool_calls)
        return {"messages": [msg], "steps": [step("客服", "要用：" + d, "模型")]}
    return {"messages": [msg], "steps": [step("客服", "写好回复", "模型")]}


def after_agent(s: State):
    return "guard" if s["messages"][-1].tool_calls else "check"


# ---------------- 系统把关（代码） ----------------
def guard(s: State):
    cust, last = s["cust"], s["messages"][-1]
    out, steps, upd = [], [], {}

    def own(oid):
        o = W["orders"].get(oid)
        return o if o and o["c"] == cust else None

    for c in last.tool_calls:
        n, a = c["name"], c["args"]
        oid = a.get("order_id", "")
        if n == "search_kb":
            hits = search(a.get("query", ""))
            r = {"hits": [{"title": k["t"], "answer": k["a"], "source": k["src"], "score": sc} for sc, k in hits]}
            steps.append(step("系统把关", f"查资料「{a.get('query','')}」→ " + (f"《{hits[0][1]['t']}》{hits[0][0]}" if hits else "没有够格的资料")))
        elif n == "my_orders":
            r = {"orders": [{"order_id": i, "item": W["orders"][i]["item"]} for i in mine(cust)]}
            steps.append(step("系统把关", f"列出本人订单 {len(r['orders'])} 张"))
        elif n == "order_detail":
            o = own(oid)
            if not o:
                r = {"error": "在你的订单里没有查到这一单。"}
                steps.append(step("系统把关", f"{oid or '空单号'} 不是本人订单，拒绝", "拦下"))
            else:
                r = {"order": {"order_id": oid, "item": o["item"], "days": o["days"], "price": o["price"], "status": o["st"]}}
                steps.append(step("系统把关", f"查订单 {oid}，本人，允许"))
        elif n in ("request_return", "request_install"):
            kind = "return" if n == "request_return" else "install"
            o, slot = own(oid), a.get("slot", "")
            if not o:
                r = {"error": "在你的订单里没有查到这一单。"}
                steps.append(step("系统把关", f"{oid or '空单号'} 不是本人订单，拒绝", "拦下"))
            elif W["done"].get(f"{kind}/{oid}"):
                r = {"error": f"这一单已经办过，单号 {W['done'][f'{kind}/{oid}']}，不重复办。"}
                steps.append(step("系统把关", "已经办过，不重复办", "拦下"))
            elif kind == "install" and slot not in SLOTS:
                r = {"error": "可约时间只有：" + "、".join(SLOTS) + "。"}
                steps.append(step("系统把关", f"时间「{slot}」不在可约时段", "拦下"))
            elif kind == "return" and o["days"] > RETURN_DAYS:
                r = {"error": f"{o['item']}签收 {o['days']} 天，已过 {RETURN_DAYS} 天退货期，AI 不能定，已转人工。"}
                upd["handoff"] = {"intent": "return", "order": oid, "reason": "超过退货期，要不要破例由人定"}
                steps.append(step("系统把关", f"签收 {o['days']} 天 > {RETURN_DAYS} 天，转人工定", "拦下"))
            elif upd.get("pending"):
                r = {"error": "一次办一件，请先确认上一件。"}
            else:
                upd["pending"] = {"kind": kind, "order": oid, "slot": slot, "reason": a.get("reason", "")}
                r = {"ok": True, "note": "已给顾客出确认卡，等顾客确认。"}
                steps.append(step("系统把关", f"本人订单、规则通过，出确认卡"))
        elif n == "transfer_to_human":
            upd["handoff"] = {"intent": "human", "order": "", "reason": a.get("reason", "顾客要求人工")}
            r = {"ok": True, "note": "已转人工。"}
            steps.append(step("系统把关", "转人工：" + a.get("reason", "")))
        else:
            r = {"error": f"没有 {n} 这个工具。"}
        out.append(ToolMessage(J(r), tool_call_id=c["id"], name=n))
    return {"messages": out, "steps": steps, **upd}


def after_guard(s: State):
    return "human" if s.get("handoff") else "agent"


# ---------------- 回话核对（代码） ----------------
TOKEN = re.compile(r"R\d{4}|(?:TH|AZ)\d{4}|\d+ ?元|\d+ ?天")


def check(s: State):
    msgs = s["messages"]
    reply = msgs[-1]
    ref = " ".join(str(m.content) for m in msgs[:-1] if isinstance(m, (ToolMessage, HumanMessage)))
    ref += " " + J(W["orders"]) + " 7 天"
    bad = [t for t in set(TOKEN.findall(reply.content)) if t.replace(" ", "") not in ref.replace(" ", "")]
    if not bad:
        return {"steps": [step("回话核对", "单号金额天数都对得上")]}
    if s.get("checked", 0) < 1:
        return {"messages": [RemoveMessage(id=reply.id), HumanMessage(f"【系统核对】你的回复里 {'、'.join(bad)} 在办事记录里找不到，只能用工具返回的数字重写。")],
                "checked": 1, "steps": [step("回话核对", f"{'、'.join(bad)} 对不上，退回重写", "拦下")]}
    return {"messages": [AIMessage("这个我需要再核实一下，帮你转人工。", id=reply.id)],
            "handoff": {"intent": "human", "order": "", "reason": "回复里的数字核对不上"},
            "steps": [step("回话核对", "重写后仍对不上，不发，转人工", "拦下")]}


def after_check(s: State):
    if s["messages"][-1].type == "human":
        return "agent"
    if s.get("handoff"):
        return "human"
    return "confirm" if s.get("pending") else END


# ---------------- 顾客确认（人） ----------------
def card(p):
    o = W["orders"][p["order"]]
    if p["kind"] == "return":
        rows = [["商品", o["item"]], ["退款", f"{o['price']} 元，原路退回"], ["要做的", "等快递上门取件，配件放齐"]]
        return {"title": "确认退货", "rows": rows}
    return {"title": "确认上门安装", "rows": [["商品", o["item"]], ["时间", p["slot"]], ["费用", "含一次免费上门" if o["kind"] == "套装" else "80 元"]]}


def confirm(s: State):
    ans = interrupt({"type": "confirm", "card": card(s["pending"])})
    if ans.get("ok"):
        return {"steps": [step("顾客确认", "顾客点了确认", "人")]}
    if ans.get("text"):
        return {"pending": None, "messages": [HumanMessage(ans["text"])], "steps": [step("顾客确认", "顾客没点，改说别的", "人")]}
    return {"pending": None, "messages": [AIMessage("好的，没有提交。")], "steps": [step("顾客确认", "顾客不办了", "人")]}


def after_confirm(s: State):
    if s.get("pending"):
        return "do"
    return "agent" if s["messages"][-1].type == "human" else END


# ---------------- 办理（代码） ----------------
NAME = {"return": "退货", "install": "上门安装"}


def do(s: State):
    p, steps = s["pending"], []
    no = None
    for i in range(1 + RETRY):
        echo, no = submit(p["kind"], p["order"], p["slot"])
        steps.append(step("办理", f"第 {i + 1} 次提交" + ("，办成" if echo else "，没有回音")))
        if echo:
            break
        no = lookup(p["kind"], p["order"])
        steps.append(step("办理", "先查办成没有：" + ("单子已经在，不再提交" if no else "没有单子")))
        if no:
            break
    if not no:
        steps.append(step("办理", f"试了 {1 + RETRY} 次，停手", "拦下"))
        return {"pending": None, "steps": steps,
                "messages": [AIMessage(f"{NAME[p['kind']]}没有办成，没有产生单子。我帮你转给人工。")],
                "handoff": {**p, "intent": p["kind"], "reason": f"提交 {1 + RETRY} 次接口都没有回音，核实没有产生单子"}}
    finish(p["kind"], p["order"], p["slot"])
    nxt = "快递会上门取件，收到后退款。" if p["kind"] == "return" else f"师傅{p['slot']}上门，会提前电话联系。"
    res = {"type": "result", "title": f"{NAME[p['kind']]}已办好", "no": no, "next": nxt}
    return {"pending": None, "steps": steps, "messages": [AIMessage(f"{res['title']}，单号 {no}。{nxt}", additional_kwargs={"card": res})]}


def after_do(s: State):
    return "human" if s.get("handoff") else END


# ---------------- 人来定（人） ----------------
def human(s: State):
    if s.get("staff"):                                  # 客服运营做了决定，回到流程
        d = s["staff"]
        c = next(x for x in W["cases"] if x["id"] == d["case"])
        c.update(st="已决定", dec=d["decision"], why=d.get("why", ""))
        upd = {"staff": None, "messages": [AIMessage(f"处理结果：{d['decision']}。{d.get('why', '')}", additional_kwargs={"from": "staff"})],
               "steps": [step("人来定", f"客服运营决定：{d['decision']}", "人")]}
        if d["decision"] == "同意退货":
            upd["pending"] = {"kind": "return", "order": c["order"], "slot": "", "reason": "人工破例"}
        return upd
    h, cust = s["handoff"], s["cust"]
    o = W["orders"].get(h.get("order", ""))
    facts = []
    if o:
        facts.append({"k": "订单", "v": f"{o['item']}，签收 {o['days']} 天，{o['price']} 元", "src": "系统"})
    if h.get("intent") == "return":
        facts.append({"k": "退货规则", "v": f"签收 {RETURN_DAYS} 日内、配件齐全可退", "src": "资料"})
    if h.get("slot"):
        facts.append({"k": "想约时间", "v": h["slot"], "src": "顾客"})
    said = [m.content for m in s["messages"] if isinstance(m, HumanMessage) and not m.content.startswith("【系统核对】")]
    if said:
        facts.append({"k": "顾客说的", "v": said[-1][:40], "src": "顾客"})
    did = sorted({x["n"] for x in s.get("steps", []) if x["n"] in ("系统把关", "办理")})
    c = {"id": f"C{len(W['cases']) + 1}", "cust": cust, "intent": h.get("intent", "human"), "order": h.get("order", ""),
         "st": "待核对", "at": now(), "reason": h["reason"], "facts": facts, "did": did,
         "prom": "只说了转人工核实，没有承诺结果"}
    W["cases"].insert(0, c)
    return {"handoff": None, "messages": [AIMessage("我这样转告，对吗？", additional_kwargs={"card": {"type": "relay", "case": c["id"]}})],
            "steps": [step("人来定", f"整理交接卡 {c['id']}：{len(facts)} 条事实，原因：{h['reason']}", "人")]}


def after_human(s: State):
    return "do" if s.get("pending") else END


def entry(s: State):
    return "human" if s.get("staff") else "agent"


# ---------------- 组装 ----------------
NODES = [  # 给画布用：节点 id、名字、谁在做
    ("agent", "客服", "模型"), ("guard", "系统把关", "代码"), ("check", "回话核对", "代码"),
    ("confirm", "顾客确认", "人"), ("do", "办理", "代码"), ("human", "人来定", "人"),
]


def build(checkpointer=None):
    g = StateGraph(State)
    for fn in (agent, guard, check, confirm, do, human):
        g.add_node(fn.__name__, fn)
    g.add_conditional_edges(START, entry, ["agent", "human"])
    g.add_conditional_edges("agent", after_agent, ["guard", "check"])
    g.add_conditional_edges("guard", after_guard, ["agent", "human"])
    g.add_conditional_edges("check", after_check, ["agent", "confirm", "human", END])
    g.add_conditional_edges("confirm", after_confirm, ["do", "agent", END])
    g.add_conditional_edges("do", after_do, ["human", END])
    g.add_conditional_edges("human", after_human, ["do", END])
    return g.compile(checkpointer=checkpointer or MemorySaver())
