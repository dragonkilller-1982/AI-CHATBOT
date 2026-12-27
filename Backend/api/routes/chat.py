
import logging
import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from langchain_core.messages import HumanMessage

from database.connection import SessionLocal, get_db
from api.dependencies import get_current_user

from chatbot.graph import chatbot
from database.models import UploadedFile
from schemas.chat_schema import ChatRequest

from services.conversation_service import (
    get_thread,
    get_thread_by_id,
    create_thread,
    generate_title,
    is_generic_title,
    update_thread_title,
    save_message
)
from utils.helpers import validate_thread_id

router = APIRouter()
logger = logging.getLogger(__name__)


def _text_from_content(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            part.get("text", "")
            for part in content
            if isinstance(part, dict) and isinstance(part.get("text"), str)
        )
    return ""


@router.post("/chat")
def chat(
    request: ChatRequest,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):

    try:
        thread_id = validate_thread_id(request.thread_id)
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error

    # Check conversation
    conversation = get_thread(
        db,
        thread_id,
        current_user.id
    )

    # Create conversation if it does not exist
    if not conversation:
        try:
            conversation = create_thread(
                db,
                current_user.id,
                thread_id
            )
        except IntegrityError as error:
            db.rollback()
            if get_thread_by_id(db, thread_id):
                raise HTTPException(
                    status_code=404,
                    detail="Conversation not found"
                ) from error
            raise

    if len(set(request.uploaded_file_ids)) != len(request.uploaded_file_ids):
        raise HTTPException(
            status_code=400,
            detail="A file cannot be attached more than once to the same message.",
        )

    uploaded_files = []
    if request.uploaded_file_ids:
        uploaded_files = (
            db.query(UploadedFile)
            .filter(
                UploadedFile.id.in_(request.uploaded_file_ids),
                UploadedFile.thread_id == thread_id,
                UploadedFile.user_id == current_user.id,
            )
            .all()
        )
        if len(uploaded_files) != len(request.uploaded_file_ids):
            raise HTTPException(
                status_code=400,
                detail="One or more attached files do not belong to this conversation.",
            )

    is_first_message = len(conversation.messages) == 0

    save_message(
        db,
        thread_id,
        "user",
        request.message,
        uploaded_file_ids=request.uploaded_file_ids,
    )

    config = {"configurable": {"thread_id": thread_id}}

    def stream_response():
        answer_parts = []
        try:
            for chunk, metadata in chatbot.stream(
                {"messages": [HumanMessage(content=request.message)]},
                config=config,
                stream_mode="messages",
            ):
                if metadata.get("langgraph_node") != "chat_node":
                    continue
                text = _text_from_content(chunk.content)
                if text:
                    answer_parts.append(text)
                    yield json.dumps(
                        {"type": "token", "text": text},
                        ensure_ascii=False,
                    ) + "\n"

            answer = "".join(answer_parts)
            if not answer:
                raise RuntimeError("The model returned an empty response.")

            stream_db = SessionLocal()
            try:
                stream_conversation = get_thread(
                    stream_db,
                    thread_id,
                    current_user.id,
                )
                if not stream_conversation:
                    raise RuntimeError("Conversation no longer exists.")

                title = stream_conversation.title
                if is_first_message or is_generic_title(title):
                    title = generate_title(request.message, answer)
                    update_thread_title(stream_db, thread_id, title)

                save_message(stream_db, thread_id, "assistant", answer)
            finally:
                stream_db.close()

            yield json.dumps(
                {
                    "type": "done",
                    "thread_id": thread_id,
                    "message": answer,
                    "title": title,
                },
                ensure_ascii=False,
            ) + "\n"
        except Exception:
            logger.exception("Chat generation failed for thread %s", thread_id)
            yield json.dumps(
                {
                    "type": "error",
                    "message": (
                        "The AI service could not finish this response. "
                        "Please try again."
                    ),
                },
                ensure_ascii=False,
            ) + "\n"

    return StreamingResponse(
        stream_response(),
        media_type="application/x-ndjson",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
