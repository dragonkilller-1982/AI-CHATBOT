
import re
import logging

from sqlalchemy.orm import Session

from database.models import Conversation, Message, MessageAttachment

logger = logging.getLogger(__name__)


# Create a new conversation
def create_thread(db: Session, user_id: int, thread_id: str):

    conversation = Conversation(
        thread_id=thread_id,
        user_id=user_id,
        title="New Chat"
    )

    db.add(conversation)
    db.commit()

    return conversation


# Get all conversations of a user
def get_all_threads(db: Session, user_id: int):

    return (
        db.query(Conversation)
        .filter(Conversation.user_id == user_id)
        .order_by(Conversation.updated_at.desc())
        .all()
    )


# Get one conversation belonging to a user
def get_thread(db: Session, thread_id: str, user_id: int):

    return (
        db.query(Conversation)
        .filter(
            Conversation.thread_id == thread_id,
            Conversation.user_id == user_id
        )
        .first()
    )


def get_thread_by_id(db: Session, thread_id: str):

    return (
        db.query(Conversation)
        .filter(Conversation.thread_id == thread_id)
        .first()
    )


def is_greeting(message: str):
    return bool(
        re.fullmatch(
            r"(hi|hello|hey|good morning|good afternoon|good evening)[!. ]*",
            message.strip(),
            flags=re.IGNORECASE,
        )
    )


def is_generic_title(title: str):
    normalized = " ".join(
        "".join(
            character
            for character in title.lower()
            if character.isalnum() or character.isspace()
        ).split()
    )
    return normalized in {
        "new chat",
        "hi",
        "hello",
        "hey",
        "hi there",
        "hello there",
        "good morning",
        "good afternoon",
        "good evening",
        "general conversation",
        "user greeting and assistant response",
    }


def generate_title(user_message: str, assistant_message: str = ""):
    from langchain_core.messages import HumanMessage, SystemMessage
    from services.llm_services import llm

    if is_greeting(user_message):
        return "General Conversation"

    try:
        response = llm.invoke(
            [
                SystemMessage(
                    content=(
                        "Create a concise, informative title for this chat. "
                        "Summarize its main topic in 3 to 7 words. "
                        "Return only the title, with no quotes or explanation."
                    )
                ),
                HumanMessage(
                    content=(
                        f"User: {user_message[:1500]}\n"
                        f"Assistant: {assistant_message[:1500]}"
                    )
                ),
            ]
        )
        title = re.sub(r"\s+", " ", str(response.content)).strip(" \t\r\n\"'`")
        title = title.rstrip(".!?")
        if title and not is_generic_title(title):
            return title[:80].rstrip()
    except Exception:
        logger.exception("Could not generate a conversation title")

    message = re.sub(r"\s+", " ", user_message).strip()
    if is_greeting(message):
        return "General Conversation"

    message = re.sub(
        r"^(please\s+)?(can you|could you|would you|tell me|explain)\s+",
        "",
        message,
        flags=re.IGNORECASE,
    )
    words = message.split()
    return " ".join(words[:7]).rstrip(".,!?")[:80] or "New Chat"


# Update conversation title
def update_thread_title(db: Session, thread_id: str, title: str):

    conversation = db.query(Conversation).filter(
        Conversation.thread_id == thread_id
    ).first()

    if conversation:

        conversation.title = title
        db.commit()

    return conversation


# Save a message
def get_messages(db: Session, thread_id: str):
    return (
        db.query(Message)
        .filter(Message.thread_id == thread_id)
        .order_by(Message.created_at, Message.id)
        .all()
    )


def save_message(
    db: Session,
    thread_id: str,
    role: str,
    content: str,
    uploaded_file_ids=None,
):

    message = Message(
        thread_id=thread_id,
        role=role,
        content=content
    )

    db.add(message)
    db.flush()

    for uploaded_file_id in uploaded_file_ids or []:
        db.add(
            MessageAttachment(
                message_id=message.id,
                uploaded_file_id=uploaded_file_id,
            )
        )

    conversation = db.query(Conversation).filter(
        Conversation.thread_id == thread_id
    ).first()

    if conversation:
        conversation.updated_at = func_now()

    db.commit()

    return message


# Delete a conversation
def delete_thread(db: Session, thread_id: str, user_id: int):

    conversation = get_thread(db, thread_id, user_id)

    if conversation:
        db.delete(conversation)
        db.commit()
        return True

    return False


def func_now():
    from datetime import datetime, timezone
    return datetime.now(timezone.utc)
