"""客服的“脑子”：有模型密钥就用真模型；没有就用规则顶替，保证整条流程离线也能跑、能测。

两者对流程来说是一样的：读对话 → 要么调工具，要么给出回复。
"""
import json
import os
import re

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage

from tools import TOOLS
from world import SHOP, SLOTS, W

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
4. 售后自己办，规则内不转人工：顾客明确要退货就调 request_return（原因不必问；【顾客订单】里写着不能退也要调，由系统判断并告诉你还能办什么）；说商品坏了、有毛病要换新就调 request_exchange；要修就调 request_repair；要约上门调 request_install。能不能办由系统按规则判断，你不要自己拒绝，也不要再问“是否需要办”。退不了的时候，一定把这一单还能办的（换新、保修）告诉顾客，问商品是不是有毛病，让顾客选，不要只说“不能退”。顾客只是问“能不能退/换/修”，按【顾客订单】里写的回答，不要发起办理。上门时间只能由顾客从可约时段里选，不要替顾客选。
5. 订单号、金额、天数、办理单号只能照原样写，不能自己编。办理要等系统出确认卡和结果，不要自己说“已经办好”。
6. 一句话里有几件事就逐件处理，每件都要答到。
7. 超出规则还坚持要办（如过了退货期、又不是质量问题，仍要退款）、要赔偿、对商品说法有争议、说法对不上、顾客要人工，调用 transfer_to_human。
8. 回答简短，先给结论。
9. 顾客发了图：系统看图的结果在【顾客发的图片视频】里。要按【参考资料】说清这代表什么、顾客接下来怎么做，别只复述看到了什么；资料里查不到这种情况就照第 2 条办。"""


def model_name():
    return (W["cfg"].get("model") or os.getenv("MODEL_NAME", "")) if os.getenv("MODEL_API_KEY") else "规则顶替"


def prompt():
    return W["cfg"].get("prompt") or PROMPT


def _brief(m):
    d = {"type": m.type, "text": m.content if isinstance(m.content, str) else str(m.content)}
    if getattr(m, "tool_calls", None):
        d["calls"] = [{"name": c["name"], "args": c["args"]} for c in m.tool_calls]
    if getattr(m, "name", None):
        d["name"] = m.name
    return d


def think(messages, ctx=""):
    """调一次模型。运行轨迹里记下：用的哪个模型和参数、发过去的系统提示和对话、原样回来的内容、用了多少 token。"""
    import runlog
    t = W["cfg"].get("temp")
    sysmsg = prompt() + "\n\n" + ctx
    with runlog.span("llm", model=model_name(), temp=float(os.getenv("MODEL_TEMP", "0.2")) if t is None else float(t), tools=[x.name for x in TOOLS],
                    system=sysmsg, input=[_brief(m) for m in list(messages)[-14:]], skipped=max(0, len(messages) - 14)) as e:
        msg = _llm().invoke([SystemMessage(sysmsg)] + list(messages)) if os.getenv("MODEL_API_KEY") else rule(messages)
        e["out"] = _brief(msg)
        e["usage"] = getattr(msg, "usage_metadata", None) or {}
        e["finish"] = (getattr(msg, "response_metadata", None) or {}).get("finish_reason", "")
    return msg


_cache = {}

# ---------------- 看图（限定场景） ----------------
PH = "（发了图片或视频）"   # 顾客只发图不打字时，消息里放这句占位，不给顾客看
LOOK = """你只认两类图，按格式回一行，不推测原因、不给建议：
1. 路由器指示灯照片：回「指示灯：颜色＋常亮或闪烁」，例：指示灯：红灯常亮
2. 路由器设置页或手机 App 截图：抄出页面上显示的状态文字，回「设置页：……」，例：设置页：外网状态 未连接
3. 其他图（看不清、不是路由器、商品外观、包装、损坏照片等）：只回「其他」"""


def see(path):
    """只认指示灯照片和设置页截图，其他一律“其他”。没配模型返回空，表示系统没看。"""
    if not os.getenv("MODEL_API_KEY"):
        return ""
    import base64
    import mimetypes
    from langchain_openai import ChatOpenAI
    if "v" not in _cache:
        _cache["v"] = ChatOpenAI(model=os.getenv("VISION_MODEL", "glm-4v-flash"), base_url=os.getenv("MODEL_BASE_URL"),
                                 api_key=os.getenv("MODEL_API_KEY"), temperature=0.1, timeout=60)
    import runlog
    mt = mimetypes.guess_type(path)[0] or "image/jpeg"
    b64 = base64.b64encode(open(path, "rb").read()).decode()
    with runlog.span("vision", model=os.getenv("VISION_MODEL", "glm-4v-flash"), prompt=LOOK, file=os.path.basename(path)) as e:
        r = _cache["v"].invoke([HumanMessage(content=[{"type": "text", "text": LOOK}, {"type": "image_url", "image_url": {"url": f"data:{mt};base64,{b64}"}}])])
        e["raw"] = r.content
        e["usage"] = getattr(r, "usage_metadata", None) or {}
        t = (r.content or "").strip().splitlines()
        t = t[0].strip("「」 ") if t else "其他"
        t = t[:60] if re.match(r"(指示灯|设置页)[:：]", t) else "其他"
        e["out"] = t
    return t


def useful(seen):
    return [x for x in (seen or []) if re.match(r"(指示灯|设置页)[:：]", x or "")]


def words(m):
    """一条顾客消息“说了什么”：打的字＋系统看图认出的内容。"""
    t = "" if m.content == PH else m.content
    return " ".join([t] + useful(m.additional_kwargs.get("seen"))).strip()


def _llm():
    t = W["cfg"].get("temp")
    key = (model_name(), float(os.getenv("MODEL_TEMP", "0.2")) if t is None else float(t))
    if key not in _cache:          # 按“模型＋发散程度”各建一个，画布改配置、复测草稿时不互相影响
        from langchain_openai import ChatOpenAI
        m = ChatOpenAI(model=key[0], base_url=os.getenv("MODEL_BASE_URL"), api_key=os.getenv("MODEL_API_KEY"), temperature=key[1], timeout=60)
        _cache[key] = m.bind_tools(TOOLS)
    return _cache[key]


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
    messages = [HumanMessage(words(m), id=m.id) if isinstance(m, HumanMessage) else m for m in messages]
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
            out.append(r["error"] + (f"不过{r['这一单还能办'].split('；', 1)[-1]}，要办跟我说。" if r.get("这一单还能办") else ""))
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
                           else f"{o['item']}签收 {o['days']} 天，已过 7 天退货期，不能直接退；{o['售后'].split('；', 1)[-1]}。（依据：售后政策第 2、4、5 条）")
            else:
                out.append(f"{o['order_id']}：{o['item']}，{o['price']} 元，{o['status']}。")
        elif name.startswith("request_"):
            out.append(r["note"])
    return AIMessage("\n".join(out) or "好的。")
