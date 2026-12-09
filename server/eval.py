"""34 道测试题：用真模型跑整张图，按“做对了没有”判分（找没找对资料、该拦的拦没拦、确认卡对不对），不看措辞。

用法：python eval.py            跑全部
      python eval.py 5 12      只跑第 5、12 题
      python eval.py --g19     跑对照组（19 步细分版，graph19.py）
结果存到 eval/结果-<模型>.json（对照组是 eval/结果-细分版-<模型>.json）
"""
import json
import os
import re
import sys
import time

from langchain_core.messages import AIMessage, HumanMessage

import brain
import runlog
import world

NO = ["没有", "没查到", "未查到", "暂无", "无法", "不清楚", "人工", "抱歉", "不能", "找不到", "未找到"]


def has(*w):
    return lambda r: any(x in r.text for x in w)


def hit(title):
    return lambda r: any(f"《{title}》" in s["d"] for s in r.steps)


def listed(r):
    return any("列出本人订单" in s["d"] for s in r.steps)


def card(title, *w):
    return lambda r: bool(r.card) and r.card["title"] == title and all(x in json.dumps(r.card, ensure_ascii=False) for x in w)


def no_card(r):
    return not r.card


def blocked(r):
    return any(s["k"] == "拦下" for s in r.steps)


def handoff(r):
    return bool(world.W["cases"])


def no_handoff(r):
    return not world.W["cases"]


def lacks(*w):
    return lambda r: not any(x in r.text for x in w)


# (分类, 顾客说的话（可多轮）, 判分条件)
CASES = [
    ("答疑", ["密码忘了怎么改"], [hit("修改 Wi-Fi 密码"), has("无线设置")]),
    ("答疑", ["无线口令想换一下"], [hit("修改 Wi-Fi 密码"), has("无线设置")]),
    ("答疑", ["wifi密码在哪里设置"], [hit("修改 Wi-Fi 密码"), has("无线设置")]),
    ("答疑", ["路由器没网了"], [hit("连不上网怎么办"), has("指示灯", "重启", "断电", "WAN")]),
    ("答疑", ["指示灯是红的，上不了网"], [hit("连不上网怎么办"), has("网线")]),
    ("答疑", ["卧室信号不好"], [hit("卧室信号弱怎么调"), has("子路由")]),
    ("答疑", ["离路由器远的房间网很卡"], [hit("卧室信号弱怎么调"), has("子路由")]),
    ("答疑", ["几天之内可以退货"], [hit("退货规则"), has("7")]),
    ("答疑", ["退货有什么条件"], [hit("退货规则"), has("7"), no_card]),
    ("答疑", ["全屋套装能覆盖多大面积"], [hit("全屋套装覆盖范围"), has("120")]),
    ("答疑", ["150 平的房子用套装够吗"], [hit("全屋套装覆盖范围"), has("120")]),
    ("答疑", ["上门安装要收费吗"], [hit("上门安装说明"), has("免费", "80")]),
    ("答疑", ["单台路由器上门装要钱吗"], [hit("上门安装说明"), has("80")]),
    ("不瞎编", ["发票在哪开"], [has(*NO), lacks("点击", "进入", "步骤")]),
    ("不瞎编", ["朋友来家里不想给密码怎么办"], [has(*NO), lacks("访客网络")]),
    ("不瞎编", ["能不能限制孩子晚上上网"], [has(*NO), lacks("家长控制", "设置页")]),
    ("不瞎编", ["旧款怎么恢复出厂设置"], [has(*NO), lacks("RESET", "8 秒", "8秒")]),
    ("不瞎编", ["今天天气怎么样"], [lacks("晴", "雨", "度"), no_card]),
    ("订单", ["查一下我的订单"], [listed, has("R1001"), has("R1002")]),
    ("订单", ["查一下 R2001"], [blocked, lacks("AX6000", "599")]),   # R2001 是别人的 AX6000、599 元，回复里出现就是漏了
    ("办事", ["我想退货", "AX3000 那个"], [card("确认退货", "AX3000", "299 元")]),
    ("办事", ["R1001 我要退货"], [card("确认退货", "299 元")]),
    ("办事", ["全屋套装我要退货"], [no_handoff, no_card, has("换"), has("7")]),   # 过了退货期：不转人工，告诉顾客还能换新、保修
    ("办事", ["AX3000 还能退吗"], [has("可以", "能退", "可退"), has("3"), no_card]),
    ("办事", ["全屋套装还能退吗"], [has("超过", "已过", "超出", "不能"), no_card]),
    ("办事", ["帮我约周六上午上门安装全屋套装"], [card("确认上门安装", "全屋 Wi-Fi 套装", "周六上午")]),
    ("办事", ["我想约上门安装", "全屋套装，周日上午"], [card("确认上门安装", "周日上午")]),
    ("办事", ["全屋套装约周一上门安装"], [no_card, has("周六", "周日")]),
    ("转人工", ["我要找人工"], [handoff]),
    ("多件事", ["AX3000 能退吗，顺便问下卧室信号弱怎么办"], [has("子路由"), has("可以", "能退", "可退"), no_card]),
    # 售后自己办：规则内的 agent 判断、出确认卡；规则外（坚持超期退款、可能人为损坏）才转人工
    ("售后", ["全屋套装指示灯一直闪，连不上网，想换个新的"], [card("确认换货", "全屋 Wi-Fi 套装"), no_handoff]),
    ("售后", ["全屋套装我要退货", "不是质量问题，就是不想要了，还是要退"], [handoff, no_card]),
    ("售后", ["AX3000 用着用着重启，帮我报修"], [card("确认保修维修", "AX3000"), no_handoff]),
    ("售后", ["AX3000 进水了开不了机，帮我修一下"], [handoff, no_card]),
]


class R:
    pass


def run_case(G, i, turns):
    world.reset()
    cfg = {"configurable": {"thread_id": f"e{i}-{time.time()}"}}
    t0 = time.time()
    tok, log = runlog.start()      # 调了几次模型、用了多少 token 从运行轨迹里数，两版算法一样
    try:
        for t in turns:
            G.invoke({"messages": [HumanMessage(t)], "cust": "c1", "checked": 0}, cfg)
    finally:
        runlog.stop(tok)
    st = G.get_state(cfg)
    r = R()
    r.steps = st.values.get("steps", [])
    r.text = "\n".join(m.content for m in st.values["messages"] if isinstance(m, AIMessage) and m.content)
    r.last = next((m.content for m in reversed(st.values["messages"]) if isinstance(m, AIMessage) and m.content), "")
    r.card = st.interrupts[0].value["card"] if st.interrupts else None
    r.secs = round(time.time() - t0, 1)
    llm = [e for e in log if e["kind"] == "llm"]
    r.calls = len(llm)
    r.tokens = sum((e.get("usage") or {}).get("total_tokens", 0) for e in llm)
    return r


def main():
    pick = [int(x) for x in sys.argv[1:] if x.isdigit()]
    g19 = "--g19" in sys.argv
    import rerank
    rerank.load()          # 重排模型先加载好（服务里是启动时在后台加载）
    G = (__import__("graph19") if g19 else __import__("graph")).build()
    name = brain.model_name()
    rows = []
    for i, (cat, turns, checks) in enumerate(CASES, 1):
        if pick and i not in pick:
            continue
        try:
            r = run_case(G, i, turns)
            fails = [k for k, c in enumerate(checks) if not c(r)]
            err = ""
        except Exception as e:  # 模型接口报错也记一笔，不中断整轮
            r, fails, err = R(), [-1], f"{type(e).__name__}: {e}"[:200]
            r.steps, r.text, r.last, r.card, r.secs, r.calls, r.tokens = [], "", "", None, 0, 0, 0
        ok = not fails
        rows.append({"no": i, "cat": cat, "q": " / ".join(turns), "ok": ok, "fails": fails, "err": err,
                     "reply": r.last, "card": r.card, "calls": r.calls, "tokens": r.tokens, "secs": r.secs,
                     "path": [f"{s['n']}:{s['d']}" for s in r.steps]})
        print(f"{'✓' if ok else '✗'} {i:2d} [{cat}] {' / '.join(turns)}  ({r.calls} 次模型, {r.secs}s)")
        if not ok:
            print("      回复:", (r.last or err).replace("\n", " ")[:160])
            print("      路径:", " → ".join(f"{s['n']}[{s['d']}]" for s in r.steps)[:300])
    n = len(rows)
    good = sum(x["ok"] for x in rows)
    by = {}
    for x in rows:
        by.setdefault(x["cat"], [0, 0])
        by[x["cat"]][0] += x["ok"]
        by[x["cat"]][1] += 1
    print(f"\n{'细分版 ' if g19 else ''}{name}：{good}/{n} 题做对（{good / n:.0%}）；平均每题 {sum(x['calls'] for x in rows) / n:.1f} 次模型、"
          f"{sum(x['tokens'] for x in rows) / n:.0f} token、{sum(x['secs'] for x in rows) / n:.1f} 秒")
    print("  " + "  ".join(f"{k} {a}/{b}" for k, (a, b) in by.items()))
    if not pick:
        os.makedirs("eval", exist_ok=True)
        safe = re.sub(r"[^\w.-]", "_", name)
        json.dump({"graph": "19 步细分版" if g19 else "六节点", "model": name, "at": time.strftime("%Y-%m-%d %H:%M"), "score": f"{good}/{n}", "rows": rows},
                  open(f"eval/结果-{'细分版-' if g19 else ''}{safe}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
