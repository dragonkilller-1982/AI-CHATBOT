import psycopg
from psycopg.rows import dict_row
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import START, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from chatbot.nodes import chat_node
from chatbot.state import ChatState
from config import DATABASE_URL
from services.tool_service import tools

# Convert SQLAlchemy URL (e.g. postgresql+psycopg://...) to a psycopg DSN
pg_dsn = DATABASE_URL.replace("postgresql+psycopg://", "postgresql://", 1)

conn = psycopg.connect(
    pg_dsn,
    autocommit=True,
    row_factory=dict_row,
)

checkpointer = PostgresSaver(conn)
checkpointer.setup()

graph = StateGraph(ChatState)

graph.add_node("chat_node", chat_node)
graph.add_node("tools", ToolNode(tools))

graph.add_edge(START, "chat_node")
graph.add_conditional_edges("chat_node", tools_condition)
graph.add_edge("tools", "chat_node")

chatbot = graph.compile(checkpointer=checkpointer)