"""运行时轨迹：一轮对话里每个节点做了什么——调模型、看图、查资料、调工具、回话核对——带耗时和原样的输入输出。
给双窗演示的“详细链路”（开发者调试面板）看。节点函数里随手 add/span 记一笔，由 app.run 按节点收拢。"""
import time
from contextlib import contextmanager
from contextvars import ContextVar

_rec = ContextVar("trace_rec", default=None)


def start():
    """开始记一轮，返回（还原用的令牌，这一轮的记录列表）。"""
    lst = []
    return _rec.set(lst), lst


def stop(tok):
    _rec.reset(tok)


def add(kind, **d):
    r = _rec.get()
    if r is not None:
        r.append({"kind": kind, "t0": d.pop("t0", time.time()), **d})


@contextmanager
def span(kind, **d):
    """量耗时：with span("llm", model=...) as e: ...; e["out"] = ...  出了异常也记下来再抛。"""
    t = time.time()
    try:
        yield d
    except Exception as ex:
        d["error"] = f"{type(ex).__name__}: {ex}"[:300]
        raise
    finally:
        add(kind, t0=t, ms=round((time.time() - t) * 1000), **d)
