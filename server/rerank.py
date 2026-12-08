"""重排模型：召回来的几条候选，再用交叉编码模型逐条和顾客原话一起看一遍，打 0～1 的相关分。

用本机跑的 BAAI/bge-reranker-v2-m3（int8 量化，约 0.6 GB，中英文都行），第一次用时自动下载到仓库根目录的 models/。
没装好或还在下载时，检索照旧按向量相近度判断，不卡顾客。
（智谱也有重排接口，试过：不管问什么都打 0.97～1.0 分，分不出相关不相关，所以没用。）
"""
import math
import os
import threading

MODEL = os.getenv("RERANK_MODEL", "BAAI/bge-reranker-v2-m3-int8")
DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")
_s = {"m": None, "err": "", "st": "没加载"}
_lock = threading.Lock()


def load():
    """加载模型（第一次会下载）。服务启动时在后台调用；评测脚本直接调用。"""
    with _lock:
        if _s["m"] is not None or os.getenv("RERANK", "1") == "0":
            return _s["m"]
        _s["st"] = "加载中（第一次要下载约 0.6 GB）"
        try:
            import warnings
            warnings.filterwarnings("ignore")
            from fastembed.rerank.cross_encoder import TextCrossEncoder
            _s["m"] = TextCrossEncoder(MODEL, cache_dir=DIR)
            _s["st"], _s["err"] = "已加载", ""
        except Exception as e:
            _s["st"], _s["err"] = "没装好", f"{type(e).__name__}: {e}"[:200]
    return _s["m"]


def on():
    return _s["m"] is not None


def score(q, docs):
    """每段文字和这句话的相关分，0～1。"""
    return [round(1 / (1 + math.exp(-x)), 3) for x in _s["m"].rerank(q, list(docs))]


def info():
    return {"model": MODEL.split("/")[-1], "on": on(), "st": _s["st"], "err": _s["err"]}
