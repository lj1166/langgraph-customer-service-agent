"""演示用的网店世界：订单、知识库、办理接口、交接卡。全部虚构，放内存里。"""
import math
import copy
import os
from collections.abc import MutableMapping
from contextvars import ContextVar
import re
import time

SHOP = "青禾网络"
SLOTS = ["周六上午", "周六下午", "周日上午"]
RETURN_DAYS = 7


# 知识分类；CAT0 是初始几条的分类（早先存下的知识库没有分类时按它补）
CATS = ["使用设置", "故障排查", "选购咨询", "售后政策", "上门安装"]
CAT0 = {"k1": "使用设置", "k2": "故障排查", "k9": "故障排查", "k3": "故障排查", "k4": "售后政策", "k5": "选购咨询",
        "k6": "上门安装", "k8": "选购咨询", "k7": "使用设置"}


def seed():
    return {
        "orders": {
            "R1001": {"c": "c1", "item": "AX3000 路由器", "days": 3, "price": 299, "kind": "单台", "st": "已签收"},
            "R1002": {"c": "c1", "item": "全屋 Wi-Fi 套装", "days": 10, "price": 1299, "kind": "套装", "st": "已签收"},
            "R2001": {"c": "c2", "item": "AX6000 路由器", "days": 4, "price": 599, "kind": "单台", "st": "已签收"},
        },
        "kb": [
            {"id": "k1", "t": "修改 Wi-Fi 密码", "asks": ["改密码", "改下密码", "密码忘", "换密码", "改 wifi 密码", "无线密码"],
             "a": "在设置页的“无线设置”里改，改完设备要重新连接。", "src": "产品手册第 8 页", "on": True, "steps": [{"t": "手机连上路由器，打开设置页，输入管理密码登录。", "s": "login", "b": "pwd"}, {"t": "点左侧“无线设置”。", "s": "home", "b": "m-wifi"}, {"t": "在“无线密码”里填新密码，至少 8 位。", "s": "wifi", "b": "wpwd"}, {"t": "点“保存”，再用新密码重新连接。", "s": "wifi", "b": "save"}]},
            {"id": "k2", "t": "连不上网怎么办", "asks": ["连不上", "没网", "上不了网", "断网"],
             "a": "先看指示灯，再重启一次：红灯表示网线没接好，把网线插进 WAN 口插紧，断电 10 秒再开，等指示灯变蓝。", "src": "产品手册第 15 页", "on": True, "steps": [{"t": "看路由器指示灯：红灯表示网线没接好。", "s": "led", "b": "lamp"}, {"t": "网线插进 WAN 口，重新插紧。", "s": "led", "b": "wan"}, {"t": "断电 10 秒再开，等指示灯变蓝。", "s": "led", "b": "power"}]},
            {"id": "k9", "t": "指示灯是什么意思", "asks": ["指示灯", "红灯", "红色", "蓝灯", "白灯", "灯一直闪", "外网状态 未连接", "未连接"],
             "a": "蓝灯常亮是正常；红灯常亮是宽带没连上，查网线是否插紧在 WAN 口、光猫是否开着；红灯闪是正在启动，等 1 分钟；白灯闪是在和子路由配对。设置页显示“外网状态 未连接”和红灯常亮是一回事。", "src": "产品手册第 14 页", "on": True},
            {"id": "k3", "t": "卧室信号弱怎么调", "asks": ["信号弱", "没信号", "信号不好", "信号差", "卧室信号"],
             "a": "先把子路由移到主路由和卧室之间，离墙角远一点，再到设置页看“组网状态”显示“良好”。", "src": "产品手册第 18 页", "on": True, "steps": [{"t": "把子路由放到主路由和卧室之间，不要贴墙角。", "s": "place", "b": "sub"}, {"t": "回到设置页看“组网状态”，信号显示“良好”就可以。", "s": "home", "b": "mesh"}]},
            {"id": "k4", "t": "退货规则", "asks": ["退货规则", "退货政策", "几天能退", "多久能退"],
             "a": "签收 7 日内、配件齐全可以申请退货。", "src": "售后政策第 2 条", "on": True},
            {"id": "k5", "t": "全屋套装覆盖范围", "asks": ["覆盖", "多大面积", "120 平", "130 平"],
             "a": "建议用于 120 平以内，承重墙会减弱信号。", "src": "商品页“适用面积”", "on": True},
            {"id": "k6", "t": "上门安装说明", "asks": ["安装要钱", "安装收费", "上门收费", "安装费"],
             "a": "全屋套装含一次免费上门布点调试，单台路由器上门收 80 元。", "src": "售后政策第 6 条", "on": True},
            {"id": "k8", "t": "两款产品怎么选", "asks": ["买哪个", "选哪款", "两款区别", "多大面积用哪个"],
             "a": "AX3000 路由器 299 元，适合 80 平以内、20 台设备，自己插上就能用；全屋 Wi-Fi 套装 1299 元，适合 120 平以内、60 台设备，含一次上门布点。超过 120 平资料里没有对应产品。", "src": "商品页参数", "on": True},
            {"id": "k7", "t": "恢复出厂设置（旧款）", "asks": ["恢复出厂"], "a": "旧款长按 RESET 键 8 秒。", "src": "旧款手册", "on": False},
        ],
        # 画布上能调的配置。min：说法重合度门槛；vmin：语义相似度门槛（30 题标定）；retry：没办成最多再试几次；
        # ground：回复内容在资料里找得到的比例低于它就算“像是编的”；prompt/model/temp 为空表示用默认
        "cfg": {"topk": 3, "min": 0.5, "vmin": 0.52, "retry": 2, "ground": 0.5, "prompt": "", "model": "", "temp": None},
        "done": {},      # 已办成的事：kind/单号 → 办理单号，防重复办
        "cases": [],     # 交接卡
        "fault": 0,      # 演示用：0 正常，1 接口没回音但其实办成了，2 一直办不成
        "seq": 1100,
    }


class World(MutableMapping):
    """全局数据。画布调试时每次试跑用自己的一份（沙盒），靠 ContextVar 按请求切换，不会改到顾客那边的订单和交接卡。"""
    def __init__(self, d):
        self.live = d

    def _d(self):
        return _box.get() or self.live

    def __getitem__(self, k):
        return self._d()[k]

    def __setitem__(self, k, v):
        self._d()[k] = v

    def __delitem__(self, k):
        del self._d()[k]

    def __iter__(self):
        return iter(self._d())

    def __len__(self):
        return len(self._d())


_box = ContextVar("world_box", default=None)
W = World(seed())


def sandbox(fault=0):
    """按现在的线上数据复制一份给调试用：订单、资料、配置照抄，交接卡清空。"""
    d = copy.deepcopy(W.live)
    d.update(cases=[], fault=fault)
    return d


def use(box):
    """之后（同一个请求里）读写的都是这份数据；返回的令牌用来还原。"""
    return _box.set(box)


def reset():
    """数据回到初始，已发布的配置保留。调试沙盒里调用就只重置沙盒。"""
    d = W._d()
    keep = {k: d[k] for k in ("cfg", "kb") if k in d}   # 配置和知识库是平台的东西，“从头开始”不动它们
    d.clear()
    d.update(seed())
    d.update(keep)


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


# 语义检索：有模型密钥就用向量（智谱 embedding-3），向量算一次缓存起来；没有就只用说法重合度
_vec, _emb = {}, {}


def _embedder():
    if not os.getenv("MODEL_API_KEY"):
        return None
    if "e" not in _emb:
        from langchain_openai import OpenAIEmbeddings
        _emb["e"] = OpenAIEmbeddings(model=os.getenv("EMBED_MODEL", "embedding-3"), base_url=os.getenv("MODEL_BASE_URL"),
                                     api_key=os.getenv("MODEL_API_KEY"), check_embedding_ctx_length=False)
    return _emb["e"]


def _vecs(texts):
    miss = [t for t in dict.fromkeys(texts) if t not in _vec]
    if miss:
        for t, v in zip(miss, _embedder().embed_documents(miss)):
            _vec[t] = v
    return [_vec[t] for t in texts]


def _cos(a, b):
    return sum(x * y for x, y in zip(a, b)) / math.sqrt(sum(x * x for x in a) * sum(y * y for y in b))


def doc_text(k):
    return k["t"] + "：" + k["a"]


# 顾客上传的图片和视频放这里，网页按 /files/文件名 取
UP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")


def upfile(url):
    return os.path.join(UP, os.path.basename(url))


def scores(q, kb=None, cfg=None):
    """每条资料对这句话的两种分数：说法重合度（lex）、语义相似度（vec），以及算不算找到。知识库页“试一下”也用它。"""
    kb = kb if kb is not None else W["kb"]
    cfg = cfg or W["cfg"]
    vs = {}
    on = [k for k in kb if k["on"]]
    if q.strip() and on and _embedder():
        try:
            qv, *dv = _vecs([q] + [doc_text(k) for k in on])
            vs = {k["id"]: round(_cos(qv, d), 2) for k, d in zip(on, dv)}
        except Exception:  # 向量接口出问题时退回只用说法重合度
            vs = {}
    out = []
    for k in kb:
        lex = max(_score(q, x) for x in k["asks"] + [k["t"]])
        vec = vs.get(k["id"], 0)
        out.append({"k": k, "lex": lex, "vec": vec, "hit": k["on"] and (lex >= cfg["min"] or vec >= cfg.get("vmin", 1))})
    out.sort(key=lambda x: -max(x["lex"], x["vec"]))
    return out


def search(q, kb=None, cfg=None, why=""):
    """返回 [(分数, 资料)]：说法重合度过 min 或语义相似度过 vmin 都算找到。why 是谁在查，记进运行轨迹。"""
    import runlog
    cfg = cfg or W["cfg"]
    with runlog.span("search", why=why, q=q, min=cfg["min"], vmin=cfg.get("vmin", 1), topk=cfg["topk"], vector=bool(_embedder())) as e:
        sc = scores(q, kb, cfg)
        hits = [(max(x["lex"], x["vec"]), x["k"]) for x in sc if x["hit"]]
        e["rows"] = [{"id": x["k"]["id"], "t": x["k"]["t"], "lex": round(x["lex"], 2), "vec": x["vec"], "hit": x["hit"], "on": x["k"]["on"]} for x in sc[:8]]
        e["used"] = [k["t"] for _, k in hits[:cfg["topk"]]]
    return hits[:cfg["topk"]]


# ---- 订单与办理 ----
def mine(cust):
    return [oid for oid, o in W["orders"].items() if o["c"] == cust]


def resolve(cust, ref):
    """顾客说的可能是单号，也可能是商品名（“全屋套装”“AX3000 那个”）；由系统对到本人的单号，对不上或对上多张返回空。"""
    ref = (ref or "").strip()
    if ref in W["orders"]:
        return ref
    got = [oid for oid in mine(cust) if any(w in ref for w in W["orders"][oid]["item"].split() if w != "路由器") or ref and ref in W["orders"][oid]["item"]]
    return got[0] if len(got) == 1 else ""


def submit(kind, oid, slot=""):
    """办理接口。返回 (是否有回音, 单号或 None)。fault 用来演示接口出问题。"""
    key = f"{kind}/{oid}"
    W["calls"] = W.get("calls", 0) + 1     # 接口被调了几次（发布前验“不重复建单”用）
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


# 北京时间。用固定的 +8 小时，Windows 没有时区库也能用
from datetime import datetime, timedelta, timezone  # noqa: E402

BJ = timezone(timedelta(hours=8))


def now_day():
    return datetime.now(BJ).strftime("%m-%d")


def now():
    return datetime.now(BJ).strftime("%H:%M")
