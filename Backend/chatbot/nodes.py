from langchain_core.messages import SystemMessage
from services.tool_service import llm_with_tools

from chatbot.prompts import get_system_prompt


def chat_node(state, config):

    thread_id = config["configurable"]["thread_id"]

    system_message = SystemMessage(
        content=get_system_prompt(thread_id)
    )

    messages = [
        system_message,
        *state["messages"]
    ]

    response = llm_with_tools.invoke(
        messages,
        config=config
    )

    return {
        "messages": [response]
    }