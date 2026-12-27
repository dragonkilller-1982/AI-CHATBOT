from langchain_community.tools import DuckDuckGoSearchRun

from langchain_core.tools import tool


search_engine = DuckDuckGoSearchRun(region="us-en")


@tool
def web_search(query: str) -> str:
    """
    Search the internet for current information.
    Use this when the user asks for recent information,
    news, current facts or information from websites.
    """

    try:
        return search_engine.invoke(query)

    except Exception as error:
        return f"Search failed: {str(error)}"