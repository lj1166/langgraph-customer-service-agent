"""客服能用的工具。模型只决定“用哪个、填什么”，真正执行和把关在 graph.py 的「系统把关」里。"""
from langchain_core.tools import tool


@tool
def search_kb(query: str) -> str:
    """查店铺资料（产品手册、售后政策、商品页）。顾客问怎么用、规则、价格范围等都先查这里。查不到可以换个说法再查一次。"""


@tool
def my_orders() -> str:
    """列出这位顾客自己的订单。"""


@tool
def order_detail(order_id: str) -> str:
    """查一张订单的详情（商品、签收天数、价格、状态）。order_id 形如 R1001。"""


@tool
def request_return(order_id: str, reason: str = "") -> str:
    """顾客明确要退货时调用。系统会核对是不是本人订单、有没有超过退货期，通过后给顾客出确认卡。"""


@tool
def request_install(order_id: str, slot: str) -> str:
    """顾客要约上门安装时调用。slot 只能是：周六上午、周六下午、周日上午。"""


@tool
def transfer_to_human(reason: str) -> str:
    """顾客要找人工，或者事情超出你能办的范围（破例、赔偿、争议、说法对不上）时调用。reason 用一句话说清楚为什么转。"""


TOOLS = [search_kb, my_orders, order_detail, request_return, request_install, transfer_to_human]
READS = {"search_kb", "my_orders", "order_detail"}
