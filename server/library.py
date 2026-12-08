"""原始资料库：上传的手册、政策（PDF / Word / Markdown / 纯文本），切成一段一段。
- 切法两种：按标题（Markdown 的 #、Word 的标题样式、“第 N 页 / 第 N 条”这类行）或按段落；每段超过字数上限再往下切。
- 每段有一个出处（比如“产品手册第 12 页”）。知识库里出处相同的那条就算“已收录”，没有就是“待收录”。
- 待收录的段落是需求卡拟稿唯一能用的依据（ops.py），AI 不许写原文以外的东西。
数据存 DOCS_FILE（默认 server/data/docs.json），后端重启还在；自测时设成空就不读不写。
"""
import io
import json
import os
import re
import threading
from datetime import datetime

import world

FILE = os.getenv("DOCS_FILE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "docs.json"))
_lock = threading.RLock()

# 第一次启动时的两份资料。知识库里已有的几条就是从这里收的，另外几段还没收（需求卡会从这里找依据）
SEED = [
    ("产品手册.md", """# 第 8 页 修改 Wi-Fi 密码
手机连上路由器，打开设置页，输入管理密码登录。点左侧“无线设置”，在“无线密码”里填新密码，至少 8 位。点“保存”，再用新密码重新连接，已经连着的手机、电脑都要重新输一次密码。

# 第 12 页 访客网络
访客网络：登录设置页，点左侧“访客网络”，打开开关，设置访客 Wi-Fi 的名称和密码，点“保存”，再把访客名称和密码告诉客人。访客设备只能上网，不能访问家里的电脑、摄像头等设备，家里的主 Wi-Fi 密码不用告诉别人。

# 第 14 页 指示灯说明
蓝灯常亮是正常；红灯常亮是宽带没连上，查网线是否插紧在 WAN 口、光猫是否开着；红灯闪是正在启动，等 1 分钟；白灯闪是在和子路由配对。设置页显示“外网状态 未连接”和红灯常亮是一回事。

# 第 15 页 连不上网
先看指示灯：红灯表示网线没接好。把网线插进 WAN 口，重新插紧。断电 10 秒再开，等指示灯变蓝。还是不行，用手机流量打开设置页看“外网状态”。

# 第 16 页 子路由指示灯
子路由指示灯：蓝灯常亮表示和主路由组网正常；黄灯常亮表示离主路由太远、信号弱，把子路由往主路由方向挪近一些，等黄灯变蓝；红灯常亮表示没有连上主路由，长按子路由背面的配对键 3 秒，等指示灯闪白后重新配对。

# 第 18 页 卧室信号弱
把子路由放到主路由和卧室之间，不要贴墙角，离微波炉、鱼缸远一点。回到设置页看“组网状态”，信号显示“良好”就可以。

# 第 22 页 更换宽带运营商
换了宽带运营商：把新光猫的网线插到路由器的 WAN 口，登录设置页，进“网络设置 → 上网方式”，按新运营商给的宽带账号密码选“宽带拨号”，或者光猫已拨号时选“自动获取”，保存即可，Wi-Fi 名称密码等其他设置不用改。
"""),
    ("售后政策.md", """# 第 2 条 退货
签收 7 日内、配件齐全可以申请退货，在订单里点“申请退货”，审核通过后寄回。

# 第 4 条 换货
签收 15 日内出现质量问题可以换新，在订单里点“申请换货”，寄回的运费由商家承担。

# 第 5 条 保修
整机保修 1 年，电源适配器保修 6 个月，凭订单号免费维修；人为损坏、进水不在保修范围。

# 第 6 条 上门安装
全屋套装含一次免费上门布点调试，单台路由器上门收 80 元，在订单里预约时间。
"""),
]


def now():
    return datetime.now(world.BJ).strftime("%Y-%m-%d %H:%M")


# ---------------- 读文件 ----------------
def read(name, data):
    """把上传的文件变成纯文本；标题行统一写成 Markdown 的 #，切段时好认。"""
    ext = os.path.splitext(name)[1].lower()
    if ext == ".pdf":
        from pypdf import PdfReader
        pages = [(p.extract_text() or "").strip() for p in PdfReader(io.BytesIO(data)).pages]
        return "\n\n".join(f"# 第 {i} 页\n{t}" for i, t in enumerate(pages, 1) if t)
    if ext == ".docx":
        import docx
        out = []
        for p in docx.Document(io.BytesIO(data)).paragraphs:
            t = p.text.strip()
            if not t:
                continue
            st = (p.style.name or "") if p.style is not None else ""
            m = re.search(r"(\d)", st)
            out.append(("#" * int(m.group(1) if m else 1) + " " + t) if re.match(r"Heading|标题|Title", st) else t)
        return "\n\n".join(out)
    if ext in (".md", ".txt", ".markdown", ""):
        for enc in ("utf-8-sig", "gbk"):
            try:
                return data.decode(enc)
            except UnicodeDecodeError:
                pass
    raise ValueError("只认 PDF、Word（.docx）、Markdown 和 .txt 文件")


# ---------------- 切段 ----------------
HEAD = re.compile(r"^\s*(?:#{1,4}\s+(.+?)|(第\s*\d+\s*[页条章节][^。；;]{0,20}))\s*$")


def _pieces(body, size):
    """一段太长就按句子往下切，每块不超过 size 字。"""
    if len(body) <= size:
        return [body]
    out, cur = [], ""
    for s in re.split(r"(?<=[。！？；\n])", body):
        if cur and len(cur) + len(s) > size:
            out.append(cur.strip())
            cur = ""
        cur += s
    if cur.strip():
        out.append(cur.strip())
    return out


def split(text, by="title", size=300):
    """返回 [(标题, 正文)]。按标题：遇到标题行开新段；按段落：空行隔开的每段一块，太短的并到下一块。"""
    secs = []
    if by == "title":
        t, buf = "", []
        for ln in text.splitlines():
            m = HEAD.match(ln)
            if m:
                if "".join(buf).strip():
                    secs.append((t, "\n".join(buf).strip()))
                t, buf = (m.group(1) or m.group(2)).strip(), []
            else:
                buf.append(ln)
        if "".join(buf).strip():
            secs.append((t, "\n".join(buf).strip()))
    else:
        cur = ""
        for p in re.split(r"\n\s*\n", text):
            p = re.sub(r"^\s*#{1,4}\s+", "", p.strip())
            if not p:
                continue
            cur = (cur + "\n" + p).strip()
            if len(cur) >= size * 0.4:
                secs.append(("", cur))
                cur = ""
        if cur:
            secs.append(("", cur))
    out = []
    for t, body in secs:
        parts = _pieces(body, size)
        for j, x in enumerate(parts):
            title = t or re.split(r"[。！？；：:，,\n]", x)[0][:16]
            out.append((title + (f"（{j + 1}）" if len(parts) > 1 else ""), x))
    return out


def cite_of(doc, title):
    """出处：文件名 + “第 N 页/条”；没有页码就文件名 · 段标题。"""
    stem = os.path.splitext(doc["name"])[0]
    m = re.match(r"(第\s*\d+\s*[页条章节])", title)
    return stem + (re.sub(r"\s+", " ", m.group(1)) if m else "·" + title)


def chunk(doc):
    doc["chunks"] = [{"i": i, "t": t, "x": x, "cite": cite_of(doc, t)} for i, (t, x) in enumerate(split(doc["text"], doc["by"], doc["size"]))]
    return doc


# ---------------- 存取 ----------------
D = {"docs": [], "n": 0, "hits": {}}
# 上传的原文件留一份，资料页预览用；和 docs.json 放在同一个目录下
FILES = os.path.join(os.path.dirname(FILE), "docfiles") if FILE else ""


def file_of(doc):
    if not FILES:
        return ""
    p = os.path.join(FILES, doc["id"] + os.path.splitext(doc["name"])[1].lower())
    return p if os.path.exists(p) else ""


def save():
    if FILE:
        with _lock:
            os.makedirs(os.path.dirname(FILE), exist_ok=True)
            json.dump(D, open(FILE, "w", encoding="utf-8"), ensure_ascii=False)


def add(name, data=None, text=None):
    text = text if text is not None else read(name, data)
    if not text.strip():
        raise ValueError("文件里没读出文字（扫描版 PDF 要先转成文字）")
    with _lock:
        D["n"] += 1
        doc = chunk({"id": f"d{D['n']}", "name": name, "at": now(), "bytes": len(data) if data else len(text.encode()),
                     "text": text, "by": "title", "size": 300})
        D["docs"].insert(0, doc)
        if data and FILES:
            os.makedirs(FILES, exist_ok=True)
            open(os.path.join(FILES, doc["id"] + os.path.splitext(name)[1].lower()), "wb").write(data)
    save()
    return doc


def remove(did):
    doc = get(did)
    if doc and file_of(doc):
        os.remove(file_of(doc))
    D["docs"] = [x for x in D["docs"] if x["id"] != did]
    D["hits"].pop(did, None)
    save()


def hit(did, i, how, q):
    """记一次：这份资料的第 i 段被搜到了。how：search 按意思搜资料 / basis 需求卡找依据。资料监控页看。"""
    day = now()[:10]
    with _lock:
        h = D["hits"].setdefault(did, {"search": 0, "basis": 0, "ck": {}, "days": {}, "qs": [], "last": ""})
        h[how] += 1
        h["ck"][str(i)] = h["ck"].get(str(i), 0) + 1
        h["days"][day] = h["days"].get(day, 0) + 1
        h["last"] = now()
        if q not in h["qs"]:
            h["qs"].insert(0, q)
            del h["qs"][10:]


def preview(doc):
    """原文预览：PDF 给原文件地址，浏览器自己显示；Word 转成网页（标题、段落、表格）；Markdown、TXT 给文字。"""
    import html
    ext = os.path.splitext(doc["name"])[1].lower()
    f = file_of(doc)
    if ext == ".pdf" and f:
        return {"kind": "pdf", "url": f"/api/docs/{doc['id']}/file"}
    if ext == ".docx" and f:
        import docx
        from docx.table import Table
        from docx.text.paragraph import Paragraph
        d = docx.Document(f)
        out = []
        body = d.element.body
        for el in body.iterchildren():
            tag = el.tag.split("}")[-1]
            if tag == "p":
                p = Paragraph(el, d)
                t = html.escape(p.text.strip())
                if not t:
                    continue
                st = (p.style.name or "") if p.style is not None else ""
                m = re.search(r"(\d)", st)
                out.append(f"<h{min(4, int(m.group(1)) if m else 1) + 1}>{t}</h{min(4, int(m.group(1)) if m else 1) + 1}>" if re.match(r"Heading|标题|Title", st) else f"<p>{t}</p>")
            elif tag == "tbl":
                tb = Table(el, d)
                rows = "".join("<tr>" + "".join(f"<td>{html.escape(c.text.strip())}</td>" for c in r.cells) + "</tr>" for r in tb.rows)
                out.append(f"<table>{rows}</table>")
        return {"kind": "html", "html": "\n".join(out)}
    return {"kind": "md" if ext in (".md", ".markdown") else "txt", "text": doc["text"] if not f or ext not in (".md", ".txt", ".markdown") else read(doc["name"], open(f, "rb").read())}


if FILE and os.path.exists(FILE):
    D.update(json.load(open(FILE, encoding="utf-8")))
else:
    for nm, tx in reversed(SEED):
        add(nm, text=tx)


def get(did):
    return next((d for d in D["docs"] if d["id"] == did), None)


def kb_by_cite():
    return {k["src"]: k for k in world.W.live["kb"]}


def view(doc):
    """给网页看的样子：每段标上收录到了哪条知识。"""
    have = kb_by_cite()
    return {**{k: v for k, v in doc.items() if k not in ("text", "chunks")}, "chars": len(doc["text"]),
            "chunks": [{**c, "kid": (have.get(c["cite"]) or {}).get("id")} for c in doc["chunks"]]}


def raw():
    """还没收进知识库的段落：需求卡拟稿只能从这里找依据。"""
    have = kb_by_cite()
    return [{"src": c["cite"], "t": c["t"], "x": c["x"]} for d in D["docs"] for c in d["chunks"] if c["cite"] not in have]
