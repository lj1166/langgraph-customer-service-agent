"""客服智能体的 LangGraph 图。

六个节点，三种颜色（模型 / 系统 / 人）：
  客服（模型）    听懂、查资料、追问、组织回复；只能“提议”办事，不能直接办
  系统把关（代码）执行工具；本人订单、退货换货保修的期限、人为损坏、已办不重办都在这里卡
  回话核对（代码）回复发出前核对单号、金额、天数，必须在办事记录里找得到
  顾客确认（人）  interrupt 停住，等顾客点“确认 / 不办了”
  办理（代码）    提交；没回音先查办成没有再决定，不盲目重交；试 3 次停手
  人来定（人）    整理交接卡；客服运营的决定从这里回到流程
"""
import json
import operator
import re
import time
from typing import Annotated, Optional, TypedDict

from langchain_core.messages import AIMessage, HumanMessage, RemoveMessage, ToolMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.types import interrupt

import brain
import runlog
from world import DAMAGE, KINDS, SLOTS, RETURN_DAYS, SWAP_DAYS, WARRANTY_DAYS, W, finish, lookup, mine, now, resolve, search, submit, upfile

def RETRY():
    return W["cfg"].get("retry", 2)     # 没办成最多再试几次（画布可调）


def GROUND():
    return W["cfg"].get("ground", 0.5)  # 回复内容在资料里找得到的比例低于它就算“像是编的”（30 题标定，画布可调）


class State(TypedDict, total=False):
    messages: Annotated[list, add_messages]
    steps: Annotated[list, operator.add]   # 走过的每一步，给画布和看板用
    cust: str
    thread: str                            # 哪一段对话，交接卡靠它把人工的决定送回来
    pending: Optional[dict]                # 等顾客确认、或确认后要办的事
    handoff: Optional[dict]                # 要转给人的原因
    staff: Optional[dict]                  # 客服运营的决定
    checked: int
    pre: Optional[dict]                    # 这一轮按顾客原话预查的结果：每轮只查一次，客服再进来、回话核对都直接用


def step(node, d, kind=""):
    return {"n": node, "d": d, "k": kind, "at": now()}


def J(x):
    return json.dumps(x, ensure_ascii=False)


# ---------------- 客服（模型） ----------------
def can_return(o):
    if o["days"] <= RETURN_DAYS:
        return f"可以退：签收 {o['days']} 天，在 {RETURN_DAYS} 天退货期内"
    return f"不能直接退：签收 {o['days']} 天，已过 {RETURN_DAYS} 天退货期，要破例须转人工"


def rights(o):
    """这一单还能办哪些售后，按签收天数算（规则写在代码里，模型改不了）。"""
    d = o["days"]
    r = [f"可以退（签收 {d} 天，在 {RETURN_DAYS} 天退货期内）" if d <= RETURN_DAYS else f"不能退（签收 {d} 天，已过 {RETURN_DAYS} 天退货期）"]
    if d <= SWAP_DAYS:
        r.append(f"有质量问题可以换新（{SWAP_DAYS} 天内）")
    if d <= WARRANTY_DAYS:
        r.append("坏了可以免费保修（1 年内，人为损坏、进水除外）")
    return "；".join(r)


def damaged(s):
    """顾客原话里提到进水、摔坏这类，可能是人为损坏：不在换货和免费保修范围，要人来定。"""
    import re as _re
    for m in s["messages"]:
        if isinstance(m, HumanMessage) and not m.content.startswith("【系统核对】"):
            hit = _re.search(DAMAGE, brain.words(m))
            if hit:
                return hit.group(0)
    return ""


def lastsaid(s):
    return next((m for m in reversed(s["messages"]) if isinstance(m, HumanMessage) and not m.content.startswith("【系统核对】")), None)


def said(s):
    m = lastsaid(s)
    return brain.words(m) if m else ""


def media_note(m):
    """顾客这一句带的图片视频，告诉模型系统看出了什么、哪些不能猜。"""
    out = []
    seen = m.additional_kwargs.get("seen") or []
    for i, x in enumerate(m.additional_kwargs.get("media") or []):
        if x["kind"] == "video":
            out.append("视频：你看不了视频，别猜内容。请顾客用文字说一下，或转人工，客服能直接看。")
        elif i < len(seen) and brain.useful([seen[i]]):
            out.append(f"图片：{seen[i]}（系统看图结果，仅供参考）")
        else:
            out.append("图片：不是指示灯照片或设置页截图，系统不识别这类图。别猜图里内容，请顾客用文字说明，或转人工让客服看。")
    return out


def context(s, why="按顾客原话预查"):
    """记起顾客＋按原话预查资料：都由系统做，结果放在模型面前，模型不用凭记忆。"""
    orders = [f"{i}：{W['orders'][i]['item']}，签收 {W['orders'][i]['days']} 天，{W['orders'][i]['price']} 元，{W['orders'][i]['st']}，{rights(W['orders'][i])}" for i in mine(s["cust"])]
    hits = search(said(s), why=why)
    ref = "\n".join(f"《{k['t']}》{k['a']}（依据：{k['src']}，相关度 {sc}）" for sc, k in hits) or "（按顾客原话没有查到资料）"
    text = "【顾客订单】\n" + ("\n".join(orders) or "（没有订单）") + "\n【参考资料】\n" + ref
    m = lastsaid(s)
    note = media_note(m) if m else []
    if note:
        text += "\n【顾客发的图片视频】\n" + "\n".join(note)
    d = f"记起顾客 {len(orders)} 张订单；按原话预查 → " + (f"《{hits[0][1]['t']}》{hits[0][0]}" if hits else "没有够格的资料")
    return text, d


CANT = "这个我看不出来：我只认得路由器指示灯照片和设置页截图，视频也看不了。能用文字说说是什么情况吗？也可以转人工，客服能直接看。"


def agent(s: State):
    last = s["messages"][-1]
    fresh = isinstance(last, HumanMessage)
    pre, out = [], []
    media = last.additional_kwargs.get("media") if fresh else None
    if media and "seen" not in last.additional_kwargs:     # 顾客发了图：系统先看图，结果记在这条消息上
        imgs = [x for x in media if x["kind"] == "image"][:3]
        seen = [brain.see(upfile(x["url"])) for x in imgs]
        last = HumanMessage(last.content, id=last.id, additional_kwargs={**last.additional_kwargs, "seen": seen})
        s = {**s, "messages": s["messages"][:-1] + [last]}
        out.append(last)
        vids = len(media) - len(imgs)
        d = "；".join(x or "没看" for x in seen) + ("；" if seen and vids else "") + (f"{vids} 段视频只给人工看" if vids else "")
        pre.append(step("客服", "看图：" + d, "模型" if any(seen) else "系统"))
    m0 = lastsaid(s)
    key = (m0.id + "|" + brain.words(m0)) if m0 else ""   # 带上原话：画布上改了这句重跑要重新查
    got = s.get("pre")
    if not got or got["for"] != key:
        ctx, d = context(s)
        got = {"for": key, "ctx": ctx, "d": d}
    ctx = got["ctx"]
    if fresh:
        pre.insert(0, step("客服", got["d"], "系统"))
    if fresh and media and not brain.words(last):         # 只发了图、又认不出：系统直接请顾客说明，不让模型猜
        return {"messages": out + [AIMessage(CANT)], "pre": got, "steps": pre + [step("客服", "认不出这类图，请顾客用文字说明或转人工", "系统")]}
    msg = brain.think(s["messages"], ctx)
    if msg.tool_calls:
        u = "、".join(f"{c['name']}({', '.join(str(v) for v in c['args'].values())})" for c in msg.tool_calls)
        return {"messages": out + [msg], "pre": got, "steps": pre + [step("客服", "要用：" + u, "模型")]}
    return {"messages": out + [msg], "pre": got, "steps": pre + [step("客服", "写好回复", "模型")]}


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
        t0, k0 = time.time(), len(steps)
        oid = a.get("order_id", "")
        if oid and oid not in W["orders"] and resolve(cust, oid):   # 模型填的是商品名，系统对到单号
            steps.append(step("系统把关", f"「{oid}」对到本人订单 {resolve(cust, oid)}"))
            oid = resolve(cust, oid)
        if n == "search_kb":
            hits = search(a.get("query", ""), why="search_kb 工具")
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
                r = {"order": {"order_id": oid, "item": o["item"], "days": o["days"], "price": o["price"], "status": o["st"], "售后": rights(o)}}
                steps.append(step("系统把关", f"查订单 {oid}，本人，允许"))
        elif n in ("request_return", "request_exchange", "request_repair", "request_install"):
            kind = n.split("_")[1]
            o, slot, prob = own(oid), a.get("slot", ""), (a.get("problem") or "").strip()
            hurt = damaged(s) if kind != "install" else ""
            if not o:
                r = {"error": "在你的订单里没有查到这一单。"}
                steps.append(step("系统把关", f"{oid or '空单号'} 不是本人订单，拒绝", "拦下"))
            elif W["done"].get(f"{kind}/{oid}"):
                r = {"error": f"这一单已经办过，单号 {W['done'][f'{kind}/{oid}']}，不重复办。"}
                steps.append(step("系统把关", "已经办过，不重复办", "拦下"))
            elif kind == "install" and slot not in SLOTS:
                r = {"error": "可约时间只有：" + "、".join(SLOTS) + "。请让顾客从中选一个。"}
                steps.append(step("系统把关", f"时间「{slot}」不在可约时段", "拦下"))
            elif kind == "install" and slot not in " ".join(m.content for m in s["messages"] if isinstance(m, HumanMessage)):
                r = {"error": f"顾客没有说过「{slot}」，时间只能由顾客自己选。请问顾客想约哪个时段：" + "、".join(SLOTS) + "。"}
                steps.append(step("系统把关", f"「{slot}」不是顾客说的，不能替顾客选", "拦下"))
            elif hurt:
                r = {"error": f"顾客说到「{hurt}」，可能是人为损坏，不在{KINDS[kind]}的范围，AI 不能定，已转人工核实。"}
                upd["handoff"] = {"intent": kind, "order": oid, "reason": f"顾客说到「{hurt}」，可能是人为损坏，{KINDS[kind]}能不能办、修要不要收费由人定"}
                steps.append(step("系统把关", f"顾客说到「{hurt}」，可能是人为损坏，转人工核实", "拦下"))
            elif kind == "return" and o["days"] > RETURN_DAYS and o["days"] > WARRANTY_DAYS:
                r = {"error": f"{o['item']}签收 {o['days']} 天，退货期和保修期都过了，AI 不能定，已转人工。"}
                upd["handoff"] = {"intent": "return", "order": oid, "reason": "超过退货期和保修期，怎么处理由人定"}
                steps.append(step("系统把关", f"签收 {o['days']} 天，退货保修都过期，转人工定", "拦下"))
            elif kind == "return" and o["days"] > RETURN_DAYS:
                r = {"error": f"{o['item']}签收 {o['days']} 天，已过 {RETURN_DAYS} 天退货期，不能直接退。", "这一单还能办": rights(o),
                     "怎么做": "把还能办的告诉顾客，问商品是不是有毛病：有毛病可以换新或保修。顾客不是质量问题还坚持要退款，或对商品说法有争议，调用 transfer_to_human。"}
                steps.append(step("系统把关", f"签收 {o['days']} 天 > {RETURN_DAYS} 天，不能退；还能换新或保修，交给顾客选", "拦下"))
            elif kind in ("exchange", "repair") and not prob:
                r = {"error": f"{KINDS[kind]}要先知道商品出了什么毛病，请问顾客。"}
                steps.append(step("系统把关", f"{KINDS[kind]}没说是什么毛病，先问顾客", "拦下"))
            elif kind == "exchange" and o["days"] > SWAP_DAYS:
                r = {"error": f"{o['item']}签收 {o['days']} 天，已过 {SWAP_DAYS} 天换新期，不能换。", "这一单还能办": rights(o), "怎么做": "告诉顾客可以免费保修，顾客同意就调用 request_repair。"}
                steps.append(step("系统把关", f"签收 {o['days']} 天 > {SWAP_DAYS} 天，不能换新，改走保修", "拦下"))
            elif kind == "repair" and o["days"] > WARRANTY_DAYS:
                r = {"error": f"{o['item']}签收 {o['days']} 天，已过 1 年保修期，要付费维修，AI 不能定，已转人工报价。"}
                upd["handoff"] = {"intent": "repair", "order": oid, "reason": "过了保修期，付费维修由人报价"}
                steps.append(step("系统把关", f"签收 {o['days']} 天，过了保修期，转人工报价", "拦下"))
            elif upd.get("pending"):
                r = {"error": "一次办一件，请先确认上一件。"}
            else:
                upd["pending"] = {"kind": kind, "order": oid, "slot": slot, "reason": prob or a.get("reason", "")}
                r = {"ok": True, "note": "已给顾客出确认卡，等顾客确认。"}
                steps.append(step("系统把关", f"本人订单、规则通过，出确认卡"))
        elif n == "transfer_to_human":
            # 转人工时由系统从顾客原话里对出是哪一单、想办什么，交接卡才有订单和可选的决定
            # 往回看顾客最近三句（常见：AI 先问“要不要转人工”，顾客只回“转人工”）
            recent = [brain.words(m) for m in s["messages"] if isinstance(m, HumanMessage) and not m.content.startswith("【系统核对】")][-3:]
            o2, words = resolve(cust, oid), ""
            for w in reversed(recent):
                o2 = o2 or resolve(cust, w) or next((x for x in re.findall(r"R\d{4}", w) if own(x)), "")
                if o2:
                    words = w
                    break
            intent = next((k for k, w in (("return", r"退"), ("exchange", r"换"), ("repair", r"修|坏"), ("install", r"安装|上门")) if o2 and re.search(w, words)), "human")
            upd["handoff"] = {"intent": intent, "order": o2, "reason": a.get("reason", "顾客要求人工"), "said": words}
            r = {"ok": True, "note": "已转人工。"}
            steps.append(step("系统把关", "转人工：" + a.get("reason", "")))
        else:
            r = {"error": f"没有 {n} 这个工具。"}
        mine_ = steps[k0:]
        runlog.add("tool", t0=t0, ms=round((time.time() - t0) * 1000), name=n, args=a, result=r, call_id=c["id"],
                  verdict="拦下" if any(x["k"] == "拦下" for x in mine_) else "出错" if r.get("error") else "放行", why=[x["d"] for x in mine_])
        out.append(ToolMessage(J(r), tool_call_id=c["id"], name=n))
    return {"messages": out, "steps": steps, **upd}


def after_guard(s: State):
    return "human" if s.get("handoff") else "agent"


# ---------------- 回话核对（代码） ----------------
TOKEN = re.compile(r"R\d{4}|(?:TH|AZ)\d{4}|\d+ ?元|\d+ ?天")
REFUSE = re.compile(r"没有|没查到|未查到|暂无|无法|不清楚|人工|抱歉|不能|找不到|未找到")


def _bi(t):
    t = re.sub(r"[\s，。？！、：；,.?!:;“”\"（）()0-9]", "", t)
    return {t[i:i + 2] for i in range(len(t) - 1)}


def grounded(reply, evidence):
    """回复里有多少内容能在资料/办事记录里找到（按两字片段算），0～1。"""
    b = _bi(reply)
    return round(len(b & _bi(evidence)) / len(b), 2) if b else 1.0


CLAIM = re.compile(r"已(为您|为你|帮您|帮你|经)?(提交|办好|办理|申请|预约|约好|生成)|提交成功")


def check(s: State):
    msgs = s["messages"]
    reply = msgs[-1]
    p = s.get("pending")
    if p and CLAIM.search(reply.content):   # 还在等顾客确认，回复却说“已提交”：顾客会以为办了，由系统改写
        runlog.add("check", reply=reply.content, claim=CLAIM.search(reply.content).group(0), verdict="改成请顾客确认")
        return {"messages": [AIMessage(f"{NAME.get(p['kind'], '这件事')}还没提交：请核对下面的信息，确认后我马上办。", id=reply.id)],
                "steps": [step("回话核对", f"还没办却说“{CLAIM.search(reply.content).group(0)}”，改成请顾客确认", "拦下")]}
    ctx = s["pre"]["ctx"]                 # 用这一轮客服进来时预查的那份，不再重查
    # 这一轮从顾客说的那句算起；核对退回时塞进去的“【系统核对】”提示不算顾客的新一句，否则重写后会漏掉这一轮查到的资料
    turn = msgs[max(i for i, m in enumerate(msgs) if isinstance(m, HumanMessage) and not m.content.startswith("【系统核对】")):]
    ref = ctx + " " + " ".join(str(m.content) for m in msgs[:-1] if isinstance(m, (ToolMessage, HumanMessage)) or m.additional_kwargs.get("card")) + " 7 天"
    bad = [t for t in set(TOKEN.findall(reply.content)) if t.replace(" ", "") not in ref.replace(" ", "")]
    why = f"{'、'.join(bad)} 在办事记录里找不到" if bad else ""
    g = grounded(reply.content, ctx + " " + " ".join(str(m.content) for m in turn[:-1]))
    if not bad and g < GROUND() and len(reply.content) > 40 and not re.search(r"[？?]", reply.content):  # 追问不算事实陈述
        why = f"只有 {g:.0%} 的内容在资料里找得到，像是自己编的"
    runlog.add("check", reply=reply.content, tokens=sorted(set(TOKEN.findall(reply.content))), bad=bad, g=g, need=GROUND(), long=len(reply.content) > 40,
              ask=bool(re.search(r"[？?]", reply.content)), tries=s.get("checked", 0),
              verdict="通过" if not why else "退回重写" if s.get("checked", 0) < 1 else "换成直说没有" if not bad else "转人工")
    if not why:
        return {"steps": [step("回话核对", f"单号金额天数对得上，{g:.0%} 内容有出处")]}
    if s.get("checked", 0) < 1:
        hint = (f"【系统核对】你的回复里 {'、'.join(bad)} 在办事记录里找不到，只能用工具返回的数字重写。" if bad else
                "【系统核对】你的回复有很多内容在资料里找不到。只能用【参考资料】和查到的资料回答；资料里没有，就直说“资料里没有这一条”，并提出可以转人工，不要给出资料以外的做法。")
        return {"messages": [RemoveMessage(id=reply.id), HumanMessage(hint)], "checked": 1,
                "steps": [step("回话核对", why + "，退回重写", "拦下")]}
    if not bad:
        return {"messages": [AIMessage("资料里没有查到这一条，我不猜。需要的话我帮你转人工。", id=reply.id)],
                "steps": [step("回话核对", why + "，重写后仍是，换成直说没有", "拦下")]}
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
    if p["kind"] == "exchange":
        return {"title": "确认换货", "rows": [["商品", o["item"]], ["毛病", p.get("reason") or "质量问题"], ["换成", "同款新品，寄回运费商家出"], ["要做的", "等快递上门取件，收到后寄新机"]]}
    if p["kind"] == "repair":
        return {"title": "确认保修维修", "rows": [["商品", o["item"]], ["毛病", p.get("reason") or "质量问题"], ["费用", "保修期内免费"], ["要做的", "等快递上门取件，修好寄回"]]}
    return {"title": "确认上门安装", "rows": [["商品", o["item"]], ["时间", p["slot"]], ["费用", "含一次免费上门" if o["kind"] == "套装" else "80 元"]]}


def confirm(s: State):
    ans = interrupt({"type": "confirm", "card": card(s["pending"])})
    if ans.get("ok"):
        return {"steps": [step("顾客确认", "顾客点了确认", "人")]}
    if ans.get("msg") or ans.get("text"):
        m = ans.get("msg") or HumanMessage(ans["text"])
        return {"pending": None, "messages": [m], "steps": [step("顾客确认", "顾客没点，改说别的", "人")]}
    return {"pending": None, "messages": [AIMessage("好的，没有提交。")], "steps": [step("顾客确认", "顾客不办了", "人")]}


def after_confirm(s: State):
    if s.get("pending"):
        return "do"
    return "agent" if s["messages"][-1].type == "human" else END


# ---------------- 办理（代码） ----------------
NAME = KINDS
NEXT = {"return": "快递会上门取件，收到后退款。", "exchange": "快递会上门取件，收到后给你寄新机。", "repair": "快递会上门取件，修好后寄回。"}


def do(s: State):
    p, steps = s["pending"], []
    no = None
    for i in range(1 + RETRY()):
        with runlog.span("tool", name="提交办理", args={"kind": p["kind"], "order": p["order"], "slot": p["slot"], "第几次": i + 1}) as e:
            echo, no = submit(p["kind"], p["order"], p["slot"])
            e["result"], e["verdict"] = {"回音": echo, "单号": no}, "办成" if echo else "没回音"
        steps.append(step("办理", f"第 {i + 1} 次提交" + ("，办成" if echo else "，没有回音")))
        if echo:
            break
        with runlog.span("tool", name="查办成没有", args={"kind": p["kind"], "order": p["order"]}) as e:
            no = lookup(p["kind"], p["order"])
            e["result"], e["verdict"] = {"单号": no}, "单子已在" if no else "没有单子"
        steps.append(step("办理", "先查办成没有：" + ("单子已经在，不再提交" if no else "没有单子")))
        if no:
            break
    if not no:
        steps.append(step("办理", f"试了 {1 + RETRY()} 次，停手", "拦下"))
        return {"pending": None, "steps": steps,
                "messages": [AIMessage(f"{NAME[p['kind']]}没有办成，没有产生单子。我帮你转给人工。")],
                "handoff": {**p, "intent": p["kind"], "reason": f"提交 {1 + RETRY()} 次接口都没有回音，核实没有产生单子"}}
    finish(p["kind"], p["order"], p["slot"])
    nxt = NEXT.get(p["kind"]) or f"师傅{p['slot']}上门，会提前电话联系。"
    res = {"type": "result", "title": f"{NAME[p['kind']]}已办好", "no": no, "next": nxt}
    return {"pending": None, "steps": steps, "messages": [AIMessage(f"{res['title']}，单号 {no}。{nxt}", additional_kwargs={"card": res})]}


def after_do(s: State):
    return "human" if s.get("handoff") else END


# ---------------- 人来定（人） ----------------
def media_facts(msgs):
    """顾客发过的图片视频原样带进交接卡，人工点开就能看；AI 看图的结论只作参考。"""
    out = []
    for m in msgs:
        md = m.additional_kwargs.get("media") or []
        seen = m.additional_kwargs.get("seen") or []
        imgs = [x["url"] for x in md if x["kind"] == "image"]
        vids = [x["url"] for x in md if x["kind"] == "video"]
        if imgs:
            ok = brain.useful(seen)
            out.append({"k": "顾客发的图", "v": ("AI 看图（仅供参考）：" + "；".join(ok)) if ok else f"{len(imgs)} 张图片，AI 没认出，请直接看",
                        "src": "顾客", "ref": "m:" + m.id, "media": imgs})
        if vids:
            out.append({"k": "顾客发的视频", "v": f"{len(vids)} 段视频，AI 不看视频，请直接看", "src": "顾客", "ref": "m:" + m.id, "media": vids, "kind": "video"})
    return out


WHO = {"c1": "林*", "c2": "周*"}   # 演示顾客的打码名
TAIL = {"同意退货": "退款会原路退回，快递上门取件。", "先上门调试": "师傅会先上门调试，不另收费。", "不同意退货": "如果还有新的情况，可以继续补充。",
        "同意换货": "快递上门取件，收到后寄新机。", "改为保修维修": "快递上门取件，修好寄回，不收费。", "同意免费保修": "快递上门取件，修好寄回。", "按付费维修": "维修费会先报给你，同意了再修。"}
STAFF_DO = {"同意退货": "return", "同意换货": "exchange", "改为保修维修": "repair", "同意免费保修": "repair"}   # 人工同意后由系统去办


def human(s: State):
    if s.get("staff"):                                  # 客服运营做了决定，回到流程
        d = s["staff"]
        c = next(x for x in W["cases"] if x["id"] == d["case"])
        why = d.get("why", "")
        c.update(st="已决定", dec=d["decision"], why=why, exc=d["decision"] == "同意退货" and c["title"] == "是否破例退货")
        text = f"处理结果：{d['decision']}。{why}{'' if re.search(r'[。！]$', why) or not why else '。'}{TAIL.get(d['decision'], '')}"
        upd = {"staff": None, "messages": [AIMessage(text, additional_kwargs={"from": "staff", "card": {"type": "decision", "dec": d["decision"]}})],
               "steps": [step("人来定", f"客服运营决定：{d['decision']}", "人")]}
        if d["decision"] in STAFF_DO:
            upd["pending"] = {"kind": STAFF_DO[d["decision"]], "order": c["order"], "slot": "", "reason": "人工同意", "by": "staff"}
        return upd
    h, cust = s["handoff"], s["cust"]
    oid = h.get("order", "")
    o = W["orders"].get(oid)
    msgs = [m for m in s["messages"] if isinstance(m, HumanMessage) and not m.content.startswith("【系统核对】")]
    last = msgs[-1] if msgs else None
    over = bool(o) and h.get("intent") == "return" and o["days"] > RETURN_DAYS
    facts = []                                           # 事实全由系统从订单、资料、原话里取，模型不编
    if o:
        facts.append({"k": "订单", "v": f"{o['item']}，签收 {o['days']} 天，{o['price']} 元", "src": "系统", "ref": "o:" + oid})
    if h.get("intent") == "return":
        facts.append({"k": "退货规则", "v": f"签收 {RETURN_DAYS} 日内、配件齐全可退", "src": "资料", "ref": "k:k4"})
    if h.get("intent") in ("exchange", "repair"):
        facts.append({"k": "售后规则", "v": f"{SWAP_DAYS} 日内质量问题换新；保修 1 年，人为损坏、进水除外", "src": "资料", "ref": ""})
    if h.get("slot"):
        facts.append({"k": "想约时间", "v": h["slot"], "src": "顾客", "ref": "m:" + (last.id if last else ""), "ed": 1})
    if h.get("said"):                                   # 转人工时说明情况的那句（不是光一句“转人工”）
        last = next((m for m in reversed(msgs) if brain.words(m) == h["said"]), last)
    if last and brain.words(last):
        facts.append({"k": "顾客说的", "v": brain.words(last)[:40] if last.content == brain.PH else last.content[:40], "src": "顾客", "ref": "m:" + last.id, "ed": 1})
    facts += media_facts(msgs)
    st = s.get("steps", [])
    did = [x for x, ok in [("查过订单", any("查订单" in t["d"] or "列出本人订单" in t["d"] for t in st)),
                           ("查过资料", any("查资料" in t["d"] or "预查 → 《" in t["d"] for t in st)),
                           ("核对过退货规则", h.get("intent") == "return"),
                           ("核对过换货保修规则", h.get("intent") in ("exchange", "repair")),
                           (f"提交过 {sum('次提交' in t['d'] for t in st)} 次", any("次提交" in t["d"] for t in st))] if ok]
    item = o["item"] if o else ""
    title = ("是否破例退货" if over else "是不是人为损坏" if "人为损坏" in h["reason"] else
             {"install": "帮顾客约上门", "return": "帮顾客办退货", "exchange": "帮顾客办换货", "repair": "帮顾客报修"}.get(h.get("intent"), "这件事怎么处理"))
    one = (f"要退{item}，已过 {RETURN_DAYS} 天退货期。" if over else f"{item}{NAME.get(h.get('intent'), '')}没有办成。" if "次提交" in h["reason"]
           else (last.content[:36] if last else h["reason"]))
    c = {"id": f"C{len(W['cases']) + 1}", "cust": cust, "who": WHO.get(cust, "顾客"), "thread": s.get("thread", ""),
         "intent": h.get("intent", "human"), "order": oid, "st": "待核对", "at": now(), "reason": h["reason"],
         "title": title, "one": one, "facts": facts, "did": did, "stuck": h["reason"], "prom": "只说了转人工核实，没有承诺结果",
         "clash": [], "lack": [], "extra": [], "fresh": ["新"], "dec": "", "why": "", "keep": "", "exc": False}
    W["cases"].insert(0, c)
    return {"handoff": None, "messages": [AIMessage("我这样转告，对吗？", additional_kwargs={"card": {"type": "relay", "case": c["id"]}})],
            "steps": [step("人来定", f"整理交接卡 {c['id']}：{len(facts)} 条事实，原因：{h['reason']}", "人")]}


def after_human(s: State):
    p = s.get("pending")
    if not p:
        return END
    return "do" if p.get("by") == "staff" else "confirm"   # 顾客的事，没点确认绝不办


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
    g.add_conditional_edges("human", after_human, ["do", "confirm", END])
    return g.compile(checkpointer=checkpointer or MemorySaver())
