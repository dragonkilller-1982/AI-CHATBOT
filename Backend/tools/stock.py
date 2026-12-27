import requests

from langchain_core.tools import tool
from config import STOCK_API_KEY


@tool
def get_stock_price(symbol: str) -> dict:
    """
    Get the latest stock price for a given symbol.
    Example: AAPL, TSLA
    """

    if not STOCK_API_KEY:
        return {"error": "Stock API key is not configured."}

    url = "https://www.alphavantage.co/query"

    params = {
        "function": "GLOBAL_QUOTE",
        "symbol": symbol,
        "apikey": STOCK_API_KEY
    }

    try:
        response = requests.get(
            url,
            params=params,
            timeout=15
        )

        response.raise_for_status()

        return response.json()

    except requests.RequestException as error:
        return {"error": str(error)}
