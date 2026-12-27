from services.llm_services import llm
from tools import get_all_tools


tools = get_all_tools()

llm_with_tools = llm.bind_tools(tools)