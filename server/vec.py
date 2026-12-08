"""向量数据库：Qdrant 独立服务，数据写在磁盘上，服务重启不用重算。

存两类：知识条目（集合 kb）、上传资料切出来的段落（集合 chunks）。每一条存两种向量：
  dense：稠密向量，模型接口（智谱 embedding-3）算的，按意思找；
  bm25 ：稀疏向量，jieba 分词后按 BM25 算的词频分，库里按全部文档统计 IDF（Qdrant 的 IDF 修正），按关键词找。
知识或资料一改，只把改了的那几条重新算向量写回去（按文字指纹判断）。
没配模型密钥或者向量库连不上，检索就只用说法重合度。
"""
import hashlib
import json
import logging
import math
import os
import re
import threading
import uuid
import zlib
from collections import Counter

import world

URL = os.getenv("QDRANT_URL", "http://127.0.0.1:6333")
KB, CH = "kb", "chunks"
_lock = threading.RLock()
_s = {"c": None, "err": "", "h": {}}     # h：集合 → {点 id: (文字指纹, 附带信息指纹)}，用来判断哪些要重算


def _client():
    if _s["c"] is None:
        from qdrant_client import QdrantClient
        _s["c"] = QdrantClient(url=URL, timeout=10, check_compatibility=False)
    return _s["c"]


def on():
    """能用向量检索：有模型密钥（能算向量），并且向量库连得上。"""
    if not world._embedder():
        return False
    try:
        _client().get_collections()
        _s["err"] = ""
        return True
    except Exception as e:
        _s["err"] = f"向量库连不上（{URL}）：{type(e).__name__}"
        return False


def _pid(key):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, key))


def _fp(x):
    s = x if isinstance(x, str) else json.dumps(x, ensure_ascii=False, sort_keys=True)
    return hashlib.md5((os.getenv("EMBED_MODEL", "embedding-3") + "|" + s).encode()).hexdigest()


def embed(texts):
    return world._embedder().embed_documents(list(texts)) if texts else []


def cos(a, b):
    return sum(x * y for x, y in zip(a, b)) / math.sqrt(sum(x * x for x in a) * sum(y * y for y in b))


# ---- BM25 关键词：jieba 分词，词频按 BM25 饱和，IDF 交给 Qdrant 按库里全部文档算 ----
K1, B = 1.2, 0.75
STOP = set("的 了 吗 呢 吧 啊 呀 么 嘛 是 我 你 他 她 它 我们 你们 在 有 和 与 及 或 也 就 都 要 会 能 可以 怎么 怎样 如何 "
           "什么 一下 一个 这个 那个 请问 请 想 问 下 个 把 被 给 让 就是 还 又 再 很 太 呢 哦 嗯".split())


def toks(t):
    import jieba
    jieba.setLogLevel(logging.WARNING)
    return [w for w in (x.strip() for x in jieba.lcut_for_search((t or "").lower())) if w and w not in STOP and re.search(r"\w", w)]


def _ix(w):
    return zlib.crc32(w.encode()) & 0x7FFFFFFF


def sparse_doc(t, avg):
    from qdrant_client import models as M
    tf = Counter(toks(t))
    dl, d = sum(tf.values()) or 1, {}
    for w, f in tf.items():
        d[_ix(w)] = d.get(_ix(w), 0) + f * (K1 + 1) / (f + K1 * (1 - B + B * dl / avg))
    return M.SparseVector(indices=list(d), values=[round(v, 4) for v in d.values()])


def sparse_q(q):
    from qdrant_client import models as M
    ix = sorted({_ix(w) for w in toks(q)})
    return M.SparseVector(indices=ix, values=[1.0] * len(ix)) if ix else None


def _old(c, coll):
    """早先建的集合：按默认分段（每个 CPU 核一个，各预占几十 MB）或者还没有 BM25 稀疏向量，删了按现在的配置重建。"""
    cf = c.get_collection(coll).config
    return cf.optimizer_config.default_segment_number != 1 or "bm25" not in (cf.params.sparse_vectors or {})


def _sync(coll, items):
    """items：[(键, 文字, 附带信息)]。库里没有或文字变了的重新算向量写入；只改了附带信息的只改信息；多出来的删掉。"""
    from qdrant_client import models as M
    c = _client()
    with _lock:
        have = c.collection_exists(coll)
        if have and coll not in _s["h"] and _old(c, coll):
            c.delete_collection(coll)
            have = False
        if not have:
            _s["h"][coll] = {}
        elif coll not in _s["h"]:
            h, off = {}, None
            while True:
                pts, off = c.scroll(coll, limit=256, offset=off, with_payload=["h", "ph"], with_vectors=False)
                h.update({str(p.id): (p.payload.get("h"), p.payload.get("ph")) for p in pts})
                if off is None:
                    break
            _s["h"][coll] = h
        h = _s["h"][coll]
        want = {_pid(k): (t, p) for k, t, p in items}
        new = [(i, t, p) for i, (t, p) in want.items() if (h.get(i) or (None,))[0] != _fp(t)]
        moved = [(i, t, p) for i, (t, p) in want.items() if i in h and h[i][0] == _fp(t) and h[i][1] != _fp(p)]
        gone = [i for i in h if i not in want]
        avg = sum(len(toks(t)) for _, t, _ in items) / max(1, len(items)) or 1   # 平均文档长度，BM25 用
        for at in range(0, len(new), 32):
            part = new[at:at + 32]
            vs = embed([t for _, t, _ in part])
            if not have:
                # 数据量小：一个分段、小日志，免得每个 CPU 核一个分段各自预占几十 MB 磁盘
                c.create_collection(coll, vectors_config={"dense": M.VectorParams(size=len(vs[0]), distance=M.Distance.COSINE)},
                                    sparse_vectors_config={"bm25": M.SparseVectorParams(modifier=M.Modifier.IDF)},
                                    optimizers_config=M.OptimizersConfigDiff(default_segment_number=1),
                                    wal_config=M.WalConfigDiff(wal_capacity_mb=4))
                have = True
            c.upsert(coll, points=[M.PointStruct(id=i, vector={"dense": v, "bm25": sparse_doc(t, avg)}, payload={**p, "text": t, "h": _fp(t), "ph": _fp(p)})
                                   for (i, t, p), v in zip(part, vs)])
            h.update({i: (_fp(t), _fp(p)) for i, t, p in part})
        for i, t, p in moved:
            c.overwrite_payload(coll, payload={**p, "text": t, "h": _fp(t), "ph": _fp(p)}, points=[i])
            h[i] = (_fp(t), _fp(p))
        if gone and have:
            c.delete(coll, points_selector=M.PointIdsList(points=gone))
            for i in gone:
                h.pop(i, None)
        return {"new": len(new), "moved": len(moved), "gone": len(gone)}


def sync_kb():
    kb = world.W.live["kb"]
    return _sync(KB, [("kb:" + k["id"], world.doc_text(k), {"kid": k["id"], "t": k["t"], "cat": k.get("cat", ""),
                                                            "src": k.get("src", ""), "on": k["on"]}) for k in kb])


def sync_chunks():
    import library
    return _sync(CH, [(f"{d['id']}:{c['i']}", c["t"] + "\n" + c["x"],
                       {"did": d["id"], "doc": d["name"], "i": c["i"], "t": c["t"], "cite": c["cite"]})
                      for d in library.D["docs"] for c in d["chunks"]])


def sync_all():
    if not on():
        return None
    try:
        return {"kb": sync_kb(), "chunks": sync_chunks()}
    except Exception as e:
        _s["err"] = f"写向量库出错：{e}"[:160]
        return None


def stored(did, i, text):
    """这一段的向量是不是已经在库里（文字也对得上）。"""
    h = _s["h"].get(CH, {}).get(_pid(f"{did}:{i}"))
    return bool(h and h[0] == _fp(text))


def _hybrid(coll, q, limit, flt=None):
    """两路各查一次：稠密向量按意思、BM25 稀疏向量按关键词。返回 {点 id: (点, 意思分, 关键词分)}。"""
    c = _client()
    qv = world._embedder().embed_query(q)
    out = {}
    for p in c.query_points(coll, query=qv, using="dense", limit=limit, query_filter=flt, with_payload=True).points:
        out[str(p.id)] = [p, p.score, 0.0]
    sq = sparse_q(q)
    if sq:
        for p in c.query_points(coll, query=sq, using="bm25", limit=limit, query_filter=flt, with_payload=True).points:
            out.setdefault(str(p.id), [p, 0.0, 0.0])[2] = p.score
    return out, qv


def kb_scores(q, entries):
    """每条知识和这句话的意思分（向量）和关键词分（BM25）。在库里的直接查库；沙盒里临时改过、库里没有的现算意思分（不存）。"""
    sync_kb()
    n = max(1, len(_s["h"].get(KB, {})))
    got, qv = _hybrid(KB, q, n)
    by_h = {p.payload["h"]: (a, b) for p, a, b in got.values()}
    vs, bs, miss = {}, {}, []
    for k in entries:
        f = _fp(world.doc_text(k))
        if f in by_h:
            vs[k["id"]], bs[k["id"]] = by_h[f]
        else:
            miss.append(k)
    for k, v in zip(miss, embed([world.doc_text(k) for k in miss])):
        vs[k["id"]], bs[k["id"]] = cos(qv, v), 0.0
    return {k: round(s, 2) for k, s in vs.items()}, {k: round(s, 2) for k, s in bs.items()}


def search_chunks(q, limit=8):
    """在全部资料段落里找：向量和 BM25 各召回一批，RRF 融合，再用重排模型打分排序。"""
    import rerank
    sync_chunks()
    got, _ = _hybrid(CH, q, max(limit * 3, 20))
    rows = [{**{k: p.payload[k] for k in ("did", "doc", "i", "t", "cite", "text")}, "vec": round(a, 3), "bm25": round(b, 2)}
            for p, a, b in got.values()]
    fuse(rows, ("vec", "bm25"))
    rows = sorted(rows, key=lambda r: -r["rrf"])[:max(limit * 2, 10)]
    if rerank.on() and rows:
        for r, s in zip(rows, rerank.score(q, [r["t"] + "\n" + r["text"] for r in rows])):
            r["rr"] = s
    for r in rows:
        r["score"] = r.get("rr", r["vec"])
    return sorted(rows, key=lambda r: -r["score"])[:limit]


def doc_points(did, idx):
    """一份资料在向量库里的样子：按资料编号过滤数出几个点，每段的稀疏向量有几个词。"""
    from qdrant_client import models as M
    c = _client()
    if not c.collection_exists(CH):
        return {"points": 0, "terms": {}, "dim": None}
    flt = M.Filter(must=[M.FieldCondition(key="did", match=M.MatchValue(value=did))])
    n = c.count(CH, count_filter=flt, exact=True).count
    pts = c.retrieve(CH, ids=[_pid(f"{did}:{i}") for i in idx], with_payload=["i"], with_vectors=["bm25"])
    terms = {str(p.payload["i"]): len(p.vector["bm25"].indices) for p in pts if p.vector and "bm25" in p.vector}
    v = c.get_collection(CH).config.params.vectors
    return {"points": n, "terms": terms, "dim": (v.get("dense") if isinstance(v, dict) else v).size}


def fuse(rows, keys, k=60):
    """RRF 倒数排名融合：每一路按分数排名次，名次越靠前加得越多（1/(60+名次)）；没召回到的那一路不加。"""
    for r in rows:
        r["rrf"] = 0.0
    for key in keys:
        for i, r in enumerate(sorted([r for r in rows if r.get(key, 0) > 0], key=lambda r: -r[key])):
            r["rrf"] += 1 / (k + i + 1)
    for r in rows:
        r["rrf"] = round(r["rrf"], 4)


def info():
    d = {"engine": "Qdrant", "url": URL, "model": bool(world._embedder()), "ok": False, "kb": 0, "chunks": 0,
         "dim": None, "err": "", "rerank": None}
    try:
        c = _client()
        for coll in (KB, CH):
            if c.collection_exists(coll):
                d[coll] = c.count(coll).count
                v = c.get_collection(coll).config.params.vectors
                d["dim"] = (v.get("dense") if isinstance(v, dict) else v).size
        d["ok"] = True
        d["err"] = "" if d["model"] else "没配模型密钥，算不了向量"
        import rerank
        d["rerank"] = rerank.info()
    except Exception as e:
        d["err"] = f"向量库连不上：{type(e).__name__}"
    return d
