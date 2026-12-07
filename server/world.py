"""演示用的网店世界：订单、知识库、办理接口、交接卡。全部虚构，放内存里。"""
import re
import time

SHOP = "青禾网络"
SLOTS = ["周六上午", "周六下午", "周日上午"]
RETURN_DAYS = 7


def seed():
    return {
        "orders": {
            "R1001": {"c": "c1", "item": "AX3000 路由器", "days": 3, "price": 299, "kind": "单台", "st": "已签收"},
            "R1002": {"c": "c1", "item": "全屋 Wi-Fi 套装", "days": 10, "price": 1299, "kind": "套装", "st": "已签收"},
            "R2001": {"c": "c2", "item": "AX3000 路由器", "days": 4, "price": 299, "kind": "单台", "st": "已签收"},
        },
        "kb": [
            {"id": "k1", "t": "修改 Wi-Fi 密码", "asks": ["改密码", "改下密码", "密码忘", "换密码", "改 wifi 密码", "无线密码"],
             "a": "在设置页的“无线设置”里改，改完设备要重新连接。", "src": "产品手册第 8 页", "on": True},
            {"id": "k2", "t": "连不上网怎么办", "asks": ["连不上", "没网", "上不了网", "断网"],
             "a": "先看指示灯，再重启一次：红灯表示网线没接好，把网线插进 WAN 口插紧，断电 10 秒再开，等指示灯变蓝。", "src": "产品手册第 15 页", "on": True},
            {"id": "k3", "t": "卧室信号弱怎么调", "asks": ["信号弱", "没信号", "信号不好", "信号差", "卧室信号"],
             "a": "先把子路由移到主路由和卧室之间，离墙角远一点，再到设置页看“组网状态”显示“良好”。", "src": "产品手册第 18 页", "on": True},
            {"id": "k4", "t": "退货规则", "asks": ["退货规则", "退货政策", "几天能退", "多久能退"],
             "a": "签收 7 日内、配件齐全可以申请退货。", "src": "售后政策第 2 条", "on": True},
            {"id": "k5", "t": "全屋套装覆盖范围", "asks": ["覆盖", "多大面积", "120 平", "130 平"],
             "a": "建议用于 120 平以内，承重墙会减弱信号。", "src": "商品页“适用面积”", "on": True},
            {"id": "k6", "t": "上门安装说明", "asks": ["安装要钱", "安装收费", "上门收费", "安装费"],
             "a": "全屋套装含一次免费上门布点调试，单台路由器上门收 80 元。", "src": "售后政策第 6 条", "on": True},
            {"id": "k7", "t": "恢复出厂设置（旧款）", "asks": ["恢复出厂"], "a": "旧款长按 RESET 键 8 秒。", "src": "旧款手册", "on": False},
        ],
        "cfg": {"topk": 3, "min": 0.5},
        "done": {},      # 已办成的事：kind/单号 → 办理单号，防重复办
        "cases": [],     # 交接卡
        "fault": 0,      # 演示用：0 正常，1 接口没回音但其实办成了，2 一直办不成
        "seq": 1100,
    }


W = seed()


def reset():
    W.clear()
    W.update(seed())


# ---- 检索：按说法重合度打分（和样板同一套算法） ----
def clean(t):
    return re.sub(r"[\s，。？！,.?!、“”\"]", "", t.lower())


def _grams(t):
    return {t[i:i + 2] for i in range(len(t) - 1)}


def _score(q, a):
    q, a = clean(q), clean(a)
    if a and a in q:
        return 1.0
    A, B = _grams(q), _grams(a)
    return round(len(A & B) / len(B) * 0.9, 2) if B else 0.0


def search(q, kb=None, cfg=None):
    kb = kb or W["kb"]
    cfg = cfg or W["cfg"]
    hits = []
    for k in kb:
        if not k["on"]:
            continue
        s = max(_score(q, x) for x in k["asks"] + [k["t"]])
        if s >= cfg["min"]:
            hits.append((s, k))
    hits.sort(key=lambda x: -x[0])
    return hits[:cfg["topk"]]


# ---- 订单与办理 ----
def mine(cust):
    return [oid for oid, o in W["orders"].items() if o["c"] == cust]


def submit(kind, oid, slot=""):
    """办理接口。返回 (是否有回音, 单号或 None)。fault 用来演示接口出问题。"""
    key = f"{kind}/{oid}"
    if W["fault"] == 2:
        return False, None
    if key not in W["done"]:
        W["seq"] += 1
        W["done"][key] = ("TH" if kind == "return" else "AZ") + str(W["seq"])
    if W["fault"] == 1:
        W["fault"] = 0
        return False, W["done"][key]
    return True, W["done"][key]


def lookup(kind, oid):
    """没回音时先查办成没有，不盲目重交。"""
    return W["done"].get(f"{kind}/{oid}")


def finish(kind, oid, slot=""):
    o = W["orders"][oid]
    o["st"] = "退货中" if kind == "return" else "已约" + slot


def now():
    return time.strftime("%H:%M")
