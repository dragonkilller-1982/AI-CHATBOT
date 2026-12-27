
from tools.search import web_search
from tools.calculator import calculator
from tools.rag import rag_tool
from tools.stock import get_stock_price


def get_all_tools():
    return [
        web_search,
        calculator,
        rag_tool,
        get_stock_price
    ]
