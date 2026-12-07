"""向量数据库：Qdrant 独立服务，数据写在磁盘上，服务重启不用重算。

存两类：知识条目（集合 kb）、上传资料切出来的段落（集合 chunks）。
检索时把顾客的话转成向量去库里查；知识或资料一改，只把改了的那几条重新算向量写回去（按文字指纹判断）。
向量由模型接口（智谱 embedding-3）算；没配模型密钥或者向量库连不上，检索就只用说法重合度。
"""
import hashlib
import json
import math
import os
import threading
import uuid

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


def _sync(coll, items):
    """items：[(键, 文字, 附带信息)]。库里没有或文字变了的重新算向量写入；只改了附带信息的只改信息；多出来的删掉。"""
    from qdrant_client import models as M
    c = _client()
    with _lock:
        have = c.collection_exists(coll)
        if have and coll not in _s["h"] and c.get_collection(coll).config.optimizer_config.default_segment_number != 1:
            c.delete_collection(coll)      # 早先按默认（每个 CPU 核一个分段，各自预占几十 MB 磁盘）建的，删了按小配置重建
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
        for at in range(0, len(new), 32):
            part = new[at:at + 32]
            vs = embed([t for _, t, _ in part])
            if not have:
                # 数据量小：一个分段、小日志，免得每个 CPU 核一个分段各自预占几十 MB 磁盘
                c.create_collection(coll, vectors_config=M.VectorParams(size=len(vs[0]), distance=M.Distance.COSINE),
                                    optimizers_config=M.OptimizersConfigDiff(default_segment_number=1),
                                    wal_config=M.WalConfigDiff(wal_capacity_mb=4))
                have = True
            c.upsert(coll, points=[M.PointStruct(id=i, vector=v, payload={**p, "text": t, "h": _fp(t), "ph": _fp(p)})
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


def kb_scores(q, entries):
    """每条知识和这句话的语义相似度。在库里的直接查库；沙盒里临时改过、库里没有的现算（不存）。"""
    sync_kb()
    qv = world._embedder().embed_query(q)
    n = max(1, len(_s["h"].get(KB, {})))
    res = _client().query_points(KB, query=qv, limit=n, with_payload=["h"]).points
    by_h = {p.payload["h"]: p.score for p in res}
    out, miss = {}, []
    for k in entries:
        f = _fp(world.doc_text(k))
        if f in by_h:
            out[k["id"]] = by_h[f]
        else:
            miss.append(k)
    for k, v in zip(miss, embed([world.doc_text(k) for k in miss])):
        out[k["id"]] = cos(qv, v)
    return {k: round(s, 2) for k, s in out.items()}


def search_chunks(q, limit=8):
    """在全部资料段落里按意思找。"""
    sync_chunks()
    qv = world._embedder().embed_query(q)
    res = _client().query_points(CH, query=qv, limit=limit, with_payload=True).points
    return [{**{k: p.payload[k] for k in ("did", "doc", "i", "t", "cite", "text")}, "score": round(p.score, 3)} for p in res]


def info():
    d = {"engine": "Qdrant", "url": URL, "model": bool(world._embedder()), "ok": False, "kb": 0, "chunks": 0,
         "dim": None, "err": ""}
    try:
        c = _client()
        for coll in (KB, CH):
            if c.collection_exists(coll):
                d[coll] = c.count(coll).count
                d["dim"] = c.get_collection(coll).config.params.vectors.size
        d["ok"] = True
        d["err"] = "" if d["model"] else "没配模型密钥，算不了向量"
    except Exception as e:
        d["err"] = f"向量库连不上：{type(e).__name__}"
    return d
