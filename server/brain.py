"""客服的“脑子”：有模型密钥就用真模型；没有就用规则顶替，保证整条流程离线也能跑、能测。

两者对流程来说是一样的：读对话 → 要么调工具，要么给出回复。
"""
import json
import os
import re

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage

from tools import TOOLS
from world import SHOP, SLOTS

PROMPT = f"""你是「{SHOP}」网店的客服，店里卖家用路由器和全屋 Wi-Fi 套装。顾客身份系统已经识别好了。
1. 产品怎么用、售后规则这类问题先用 search_kb 查，只按查到的资料回答，末尾写上依据；查不到就直说资料里没有，不要猜。
2. 订单号、金额、天数、办理单号只能照工具返回的原样写，不能自己编。
3. 退货、上门安装要调用对应工具，系统会给顾客出确认卡；没有系统结果之前不要说“已经办好”。
4. 缺信息（哪一单、什么时间）就简短追问，并给出可选项。
5. 一句话里有几件事就逐件处理，每件都要答到。
6. 破例、赔偿、争议、说法对不上、顾客要人工，调用 transfer_to_human。
7. 回答简短，先给结论。"""


def model_name():
    return os.getenv("MODEL_NAME", "") if os.getenv("MODEL_API_KEY") else "规则顶替"


def think(messages):
    if os.getenv("MODEL_API_KEY"):
        return _llm().invoke([SystemMessage(PROMPT)] + list(messages))
    return rule(messages)


_cache = {}


def _llm():
    if "m" not in _cache:
        from langchain_openai import ChatOpenAI
        m = ChatOpenAI(model=os.getenv("MODEL_NAME"), base_url=os.getenv("MODEL_BASE_URL"),
                       api_key=os.getenv("MODEL_API_KEY"), temperature=float(os.getenv("MODEL_TEMP", "0.2")), timeout=60)
        _cache["m"] = m.bind_tools(TOOLS)
    return _cache["m"]


# ---------------- 规则顶替 ----------------
_n = [0]


def _call(name, **args):
    _n[0] += 1
    return {"name": name, "args": args, "id": f"call_{_n[0]}", "type": "tool_call"}


def _oid(t):
    m = re.search(r"R\d{4}", t)
    return m.group(0) if m else ("R1002" if re.search(r"套装|全屋", t) else "R1001" if re.search(r"AX|单台", t) else "")


def _slot(t):
    return next((s for s in SLOTS if s in t), "")


def intents(t):
    if re.search(r"人工|真人", t):
        return ["human"]
    if re.search(r"(我?要|想|申请|办理|帮我).{0,6}退|^退货$|退了吧", t) and not re.search(r"能不能退|能退吗|可以退|几天能退|多久能退", t):
        return ["return"]
    r = []
    if re.search(r"(查|看).{0,4}订单|订单.{0,4}(到哪|状态)|物流|^R\d{4}$|查一下 ?R\d{4}", t) and not re.search(r"安装|上门|退", t):
        r.append("order")
    if re.search(r"(预约|约).{0,4}(安装|上门)|上门安装|要安装", t) and not re.search(r"收费|要钱|安装费", t):
        r.append("install")
    if re.search(r"能不能退|能退吗|可以退|还能退", t):
        r.append("canret")
    return r or ["ask"]


def _last_human(messages):
    """取顾客最近说的话；若上一轮是客服在追问（哪一单/什么时间），把两句拼起来理解。"""
    hs = [i for i, m in enumerate(messages) if isinstance(m, HumanMessage) and not m.content.startswith("【系统核对】")]
    if not hs:
        return ""
    i = hs[-1]
    text = messages[i].content
    prev_ai = next((m for m in reversed(messages[:i]) if isinstance(m, AIMessage) and m.content), None)
    if prev_ai and re.search(r"哪一单|什么时候", prev_ai.content) and len(hs) > 1:
        text = messages[hs[-2]].content + " " + text
    return text


def rule(messages):
    last = messages[-1]
    text = _last_human(messages)
    if isinstance(last, HumanMessage):
        parts = [p for p in re.split(r"顺便|另外|还有|再帮我", text) if p.strip()]
        calls, seen = [], set()
        for p in parts:
            for k in intents(p):
                if k in seen:
                    continue
                seen.add(k)
                oid, slot = _oid(text), _slot(text)
                if k == "human":
                    calls.append(_call("transfer_to_human", reason="顾客要求人工"))
                elif k == "return":
                    calls.append(_call("request_return", order_id=oid) if oid else _call("my_orders"))
                elif k == "install":
                    if not oid:
                        calls.append(_call("my_orders"))
                    elif not slot:
                        return AIMessage("想约什么时候上门？可选：" + "、".join(SLOTS) + "。")
                    else:
                        calls.append(_call("request_install", order_id=oid, slot=slot))
                elif k == "order":
                    calls.append(_call("order_detail", order_id=oid) if oid else _call("my_orders"))
                elif k == "canret":
                    calls += [_call("order_detail", order_id=oid)] if oid else [_call("my_orders")]
                else:
                    calls.append(_call("search_kb", query=p.strip()))
        return AIMessage("", tool_calls=calls)

    # 拿到工具结果后组织回复
    res = []
    for m in reversed(messages):
        if not isinstance(m, ToolMessage):
            break
        res.insert(0, (m.name, json.loads(m.content)))
    ks = intents(text)
    out = []
    for name, r in res:
        if r.get("error"):
            out.append(r["error"])
        elif name == "search_kb":
            out.append(f"{r['hits'][0]['answer']}（依据：{r['hits'][0]['source']}）" if r["hits"] else "资料里没有查到这一条，我不猜。需要的话我帮你转人工。")
        elif name == "my_orders":
            lst = "；".join(f"{o['item']}（{o['order_id']}）" for o in r["orders"])
            out.append(("是哪一单？你的订单：" if {"return", "install", "canret"} & set(ks) else "你的订单：") + lst + "。")
        elif name == "order_detail":
            o = r["order"]
            if "canret" in ks:
                ok = o["days"] <= 7
                out.append(f"可以。{o['item']}签收 {o['days']} 天，在 7 天内，要办就跟我说“退货”。（依据：售后政策第 2 条）" if ok
                           else f"{o['item']}签收 {o['days']} 天，已过 7 天退货期，我不能直接办；要破例可以转人工。（依据：售后政策第 2 条）")
            else:
                out.append(f"{o['order_id']}：{o['item']}，{o['price']} 元，{o['status']}。")
        elif name in ("request_return", "request_install"):
            out.append(r["note"])
    return AIMessage("\n".join(out) or "好的。")
