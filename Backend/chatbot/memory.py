from chatbot.graph import chatbot, checkpointer


def get_chat_history(thread_id):

    config = {
        "configurable": {
            "thread_id": str(thread_id)
        }
    }

    state = chatbot.get_state(config)

    if not state.values:
        return []

    return state.values.get("messages", [])


def clear_chat_history(thread_id):
    checkpointer.delete_thread(str(thread_id))
    return []