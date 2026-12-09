"""场景自测：每个场景真跑一遍 LangGraph 图，核对走过的节点和回复。用法：python run.py [-v]"""
import os
if "--model" not in __import__("sys").argv:
    os.environ["MODEL_API_KEY"] = ""  # 场景自测默认用规则顶替，结果稳定
import sys

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.types import Command

import brain
import world
from graph import build

V = "-v" in sys.argv
G = build()
_t = [0]
ok_n = bad_n = 0


class Chat:
    def __init__(self, cust="c1"):
        _t[0] += 1
        self.cfg = {"configurable": {"thread_id": f"t{_t[0]}"}}
        self.cust = cust

    def _run(self, inp):
        before = len(G.get_state(self.cfg).values.get("steps", []))
        n_msg = len(G.get_state(self.cfg).values.get("messages", []))
        G.invoke(inp, self.cfg)
        st = G.get_state(self.cfg)
        msgs = st.values["messages"][n_msg:]
        self.replies = [m.content for m in msgs if isinstance(m, AIMessage) and m.content]
        self.steps = st.values["steps"][before:]
        self.path = [x["n"] for x in self.steps]
        self.card = st.interrupts[0].value["card"] if st.interrupts else None
        if V:
            print("   ", " → ".join(f"{x['n']}[{x['d']}]" for x in self.steps))
            for r in self.replies:
                print("    回复:", r.replace("\n", " / "))
            if self.card:
                print("    确认卡:", self.card)
        return self

    def say(self, text):
        return self._run({"messages": [HumanMessage(text)], "cust": self.cust, "checked": 0})

    def tap(self, ok=True, text=""):
        return self._run(Command(resume={"ok": ok, "text": text}))

    def staff(self, case, decision, why=""):
        return self._run({"staff": {"case": case, "decision": decision, "why": why}, "checked": 0})


def expect(name, cond):
    cond = bool(cond)
    global ok_n, bad_n
    print(("  ✓ " if cond else "  ✗ ") + name)
    ok_n += cond
    bad_n += not cond


def scene(title):
    world.reset()
    print("\n■ " + title)


scene("问用法：有资料就照资料答，带依据")
c = Chat().say("密码忘了怎么改")
expect("答的是修改密码那条，带依据", "无线设置" in c.replies[-1] and "产品手册第 8 页" in c.replies[-1])
expect("回复前做了回话核对", c.path[-1] == "回话核对")

scene("问资料里没有的：直说没有，不猜")
c = Chat().say("发票在哪开")
expect("说资料里没有", "没有查到" in c.replies[-1])

scene("要退货没说哪一单：先追问，再出确认卡，确认后办好")
c = Chat().say("买错了想退货")
expect("追问是哪一单", "哪一单" in c.replies[-1])
c.say("R1001")
expect("出确认卡，金额由系统填 299 元", c.card and c.card["title"] == "确认退货" and "299 元" in str(c.card))
c.tap(True)
expect("办好，有退货单号", any("退货已办好" in r and "TH" in r for r in c.replies))
expect("订单状态变成退货中", world.W["orders"]["R1001"]["st"] == "退货中")
c.say("R1001 我要退货")
expect("同一单再退被拦：已经办过", "已经办过" in c.replies[-1])

scene("确认卡上点“不办了”")
c = Chat().say("R1001 我要退货")
c.tap(False)
expect("没有提交", c.replies[-1] == "好的，没有提交。" and not world.W["done"])

scene("确认卡没点，直接改说别的")
c = Chat().say("R1001 我要退货")
c.tap(False, "卧室信号不好怎么办")
expect("没提交，转去回答新问题", not world.W["done"] and "子路由" in c.replies[-1])

scene("查别人的订单：系统拦下")
c = Chat().say("查一下 R2001")
expect("拒绝", "没有查到这一单" in c.replies[-1] and any(x["k"] == "拦下" for x in c.steps))

scene("超过 7 天要退：先告诉顾客还能换新、保修；顾客坚持退款才整理交接卡给人")
c = Chat().say("全屋套装我要退货")
expect("不转人工，告诉顾客还能换新", not world.W["cases"] and "换新" in c.replies[-1])
c.say("不是质量问题，就是要退，转人工")
expect("走到人来定，生成交接卡", "人来定" in c.path and world.W["cases"] and world.W["cases"][0]["order"] == "R1002")
expect("交接卡事实由系统填：签收 10 天、1299 元", "签收 10 天，1299 元" in str(world.W["cases"][0]["facts"]))
cid = world.W["cases"][0]["id"]
c.staff(cid, "同意退货", "本次情况特殊，破例一次")
expect("人工同意后回到流程办好", any("退货已办好" in r for r in c.replies) and world.W["orders"]["R1002"]["st"] == "退货中")

scene("约上门，接口没回音：先查办成没有，不重复提交")
world.W["fault"] = 1
c = Chat().say("全屋套装约周日上午上门安装")
c.tap(True)
expect("查到单子已在，只提交了一次", sum("次提交" in x["d"] for x in c.steps) == 1 and any("单子已经在" in x["d"] for x in c.steps))
expect("办好", any("上门安装已办好" in r for r in c.replies))

scene("约上门，接口一直没回音：试 3 次停手转人工")
world.W["fault"] = 2
c = Chat().say("全屋套装约周日上午上门安装")
c.tap(True)
expect("试了 3 次", sum("次提交" in x["d"] for x in c.steps) == 3)
expect("没办成，转人工", "没有办成" in " ".join(c.replies) and world.W["cases"])

scene("一句话两件事：都要答到")
c = Chat().say("AX3000 能退吗 顺便问下卧室信号弱怎么办")
r = " ".join(c.replies)
expect("能不能退答了（3 天，在 7 天内）", "签收 3 天" in r)
expect("信号弱也答了", "子路由" in r)

scene("顾客要人工")
c = Chat().say("我要找人工")
expect("生成交接卡", world.W["cases"] and world.W["cases"][0]["intent"] == "human")

scene("回话核对：模型写错单号会被退回重写")
real = brain.think
calls = []


def wrong_once(messages, ctx=""):
    calls.append(1)
    if len(calls) == 2:
        return AIMessage("你的订单是 R9999。")
    return real(messages, ctx)


brain.think = wrong_once
c = Chat().say("查一下我的订单")
brain.think = real
expect("第一次写了 R9999 被拦，重写后对", any("R9999" in x["d"] for x in c.steps) and "R9999" not in c.replies[-1] and "R1001" in c.replies[-1])

scene("漏洞回归：模型一次提两单退货（一单超期），没超期那单也必须等顾客确认")
from brain import _call
two = [0]


def both(messages, ctx=""):
    two[0] += 1
    if two[0] == 1:
        return AIMessage("", tool_calls=[_call("request_return", order_id="R1001"), _call("request_return", order_id="R1002")])
    return real(messages, ctx)


brain.think = both
c = Chat().say("两个都退了吧")
brain.think = real
expect("超期那单没办也没转人工，告诉顾客还能换新保修", not world.W["cases"] and "R1002" not in str(world.W["done"]))
expect("没超期那单没被直接办掉，而是出确认卡", not world.W["done"] and c.card and c.card["title"] == "确认退货")

scene("模型直接转人工（没走退货）：系统从原话对出订单和意图，交接卡照样能“同意退货”")
once = [0]


def to_human(messages, ctx=""):
    once[0] += 1
    return AIMessage("", tool_calls=[_call("transfer_to_human", reason="已过退货期")]) if once[0] == 1 else real(messages, ctx)


brain.think = to_human
c = Chat().say("全屋套装我要退货")
brain.think = real
cs = world.W["cases"][0] if world.W["cases"] else {}
expect("交接卡对上 R1002、意图是退货、标题是否破例退货", cs.get("order") == "R1002" and cs.get("intent") == "return" and cs.get("title") == "是否破例退货")

scene("AI 先问要不要转人工、顾客只回“转人工”：系统往回看，交接卡照样对上订单和退货")
once = [0]


def ask_first(messages, ctx=""):
    once[0] += 1
    if once[0] == 1:
        return AIMessage("全屋套装签收 10 天，已过 7 天退货期，我不能直接办。需要帮你转人工吗？")
    return real(messages, ctx)


brain.think = ask_first
c = Chat().say("全屋套装我要退货").say("转人工")
brain.think = real
cs = world.W["cases"][0] if world.W["cases"] else {}
expect("交接卡对上 R1002、标题是否破例退货", cs.get("order") == "R1002" and cs.get("title") == "是否破例退货")

scene("还在等顾客确认，模型却说“已为您提交”：回话核对改写，免得顾客以为办了")
once = [0]


def claims(messages, ctx=""):
    once[0] += 1
    if once[0] == 1:
        return AIMessage("", tool_calls=[_call("request_return", order_id="R1001")])
    return AIMessage("已为您提交 AX3000 路由器的退货申请，请等待确认。") if once[0] == 2 else real(messages, ctx)


brain.think = claims
c = Chat().say("我要退 AX3000")
brain.think = real
expect("改成“还没提交，请核对”", "还没提交" in c.replies[-1] and not any("已为您提交" in r for r in c.replies))
expect("照样停在确认卡", bool(c.card))

print(f"\n{ok_n} 项通过，{bad_n} 项没过（模型：{brain.model_name()}）")
sys.exit(1 if bad_n else 0)
