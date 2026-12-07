"""客服的“脑子”：有模型密钥就用真模型；没有就用规则顶替，保证整条流程离线也能跑、能测。

两者对流程来说是一样的：读对话 → 要么调工具，要么给出回复。
"""
import json
import os
import re

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage

from tools import TOOLS
from world import SHOP, SLOTS

def _load_env():
    """读 server/.env（不依赖额外的包）。已经在环境里的变量优先。"""
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            k, _, v = line.strip().partition("=")
            if k and not k.startswith("#") and v and k not in os.environ:
                os.environ[k] = v
    os.environ.setdefault("MODEL_BASE_URL", "https://open.bigmodel.cn/api/paas/v4/")
    os.environ.setdefault("MODEL_NAME", "glm-4-flash")


_load_env()

PROMPT = f"""你是「{SHOP}」网店的客服，店里卖家用路由器和全屋 Wi-Fi 套装。顾客身份系统已经识别好了，下面附有【顾客订单】和按顾客原话预查到的【参考资料】。
1. 产品怎么用、售后规则这类问题，只按【参考资料】或 search_kb 查到的资料回答，末尾写“依据：来源名”。参考资料不够就用 search_kb 换个说法再查。
2. 资料里没有的，直说“资料里没有这一条”，可以提出帮忙转人工；绝不用自己的常识或别家产品的做法来补。
3. 顾客说商品名（如“套装”“AX3000”）时，按【顾客订单】对到单号，不要让顾客报单号；只有分不清是哪一单时才追问，并列出可选的订单。
4. 顾客明确说要退货、要约上门，就直接调用 request_return / request_install，能不能办由系统判断，你不要自己拒绝，也不要再问“是否需要退货”；退货原因不是必填，不要追问。顾客只是问“能不能退”，按订单的签收天数和退货规则回答，不要发起办理。上门时间只能由顾客从可约时段里选，不要替顾客选。
5. 订单号、金额、天数、办理单号只能照原样写，不能自己编。办理要等系统出确认卡和结果，不要自己说“已经办好”。
6. 一句话里有几件事就逐件处理，每件都要答到。
7. 破例、赔偿、争议、说法对不上、顾客要人工，调用 transfer_to_human。
8. 回答简短，先给结论。"""


def model_name():
    return os.getenv("MODEL_NAME", "") if os.getenv("MODEL_API_KEY") else "规则顶替"


def think(messages, ctx=""):
    if os.getenv("MODEL_API_KEY"):
        return _llm().invoke([SystemMessage(PROMPT + "\n\n" + ctx)] + list(messages))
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
