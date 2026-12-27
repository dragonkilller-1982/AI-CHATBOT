
import uuid
import logging
import shutil
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database.connection import get_db
from database.models import UploadedFile
from api.dependencies import get_current_user
from chatbot.memory import clear_chat_history
from config import UPLOAD_DIR
from services.pdf_service import get_index_path
from utils.helpers import validate_thread_id

from services.conversation_service import (
    create_thread,
    get_thread,
    get_all_threads,
    delete_thread,
    generate_title,
    get_messages,
    is_generic_title,
    is_greeting,
)

logger = logging.getLogger(__name__)
UPLOAD_ROOTS = (
    Path(UPLOAD_DIR).resolve(),
    (Path(__file__).resolve().parents[2] / "storage" / "uploads").resolve(),
)

router = APIRouter()


# Create a new conversation
@router.post("/")
def new_conversation(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):

    thread_id = str(uuid.uuid4())

    conversation = create_thread(
        db,
        current_user.id,
        thread_id
    )

    return {
        "thread_id": conversation.thread_id,
        "title": conversation.title
    }


# Get all conversations
@router.get("/")
def conversations(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):

    threads = get_all_threads(
        db,
        current_user.id
    )

    titles_updated = False
    for thread in threads:
        if not is_generic_title(thread.title):
            continue

        messages = get_messages(db, thread.thread_id)
        user_topics = [
            message.content
            for message in messages
            if message.role == "user" and not is_greeting(message.content)
        ]
        if not user_topics:
            if any(message.role == "user" for message in messages):
                thread.title = "General Conversation"
                titles_updated = True
            continue

        assistant_context = [
            message.content[:250]
            for message in messages
            if message.role == "assistant"
        ]
        updated_title = generate_title(
            "\n".join(user_topics[-8:]),
            "\n".join(assistant_context[:4]),
        )
        if thread.title != updated_title:
            thread.title = updated_title
            titles_updated = True

    if titles_updated:
        db.commit()

    return [
        {
            "thread_id": thread.thread_id,
            "title": thread.title,
            "created_at": thread.created_at,
            "updated_at": thread.updated_at
        }
        for thread in threads
    ]


@router.get("/{thread_id}/messages")
def thread_messages(
    thread_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    try:
        thread_id = validate_thread_id(thread_id)
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error

    if not get_thread(db, thread_id, current_user.id):
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return [
        {
            "id": message.id,
            "role": message.role,
            "content": message.content,
            "created_at": message.created_at,
            "attachments": [
                attachment.uploaded_file.filename
                for attachment in message.attachments
            ],
        }
        for message in get_messages(db, thread_id)
    ]


# Delete a conversation
@router.delete("/{thread_id}")
def remove_conversation(
    thread_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):

    try:
        thread_id = validate_thread_id(thread_id)
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error

    if not get_thread(db, thread_id, current_user.id):

        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    clear_chat_history(thread_id)

    uploaded_files = db.query(UploadedFile).filter(
        UploadedFile.thread_id == thread_id,
        UploadedFile.user_id == current_user.id
    ).all()

    try:
        for uploaded_file in uploaded_files:
            file_path = Path(uploaded_file.file_path).resolve()

            if not any(
                _is_within_root(file_path, root)
                for root in UPLOAD_ROOTS
            ):
                raise ValueError("Stored upload path is outside the upload directory.")

            if file_path.is_file():
                file_path.unlink()
            elif file_path.exists():
                raise OSError("Stored upload path is not a regular file.")

        index_path = Path(get_index_path(thread_id))
        if index_path.is_dir():
            shutil.rmtree(index_path)

    except (OSError, ValueError) as error:
        logger.exception("Failed to clean up conversation files")
        raise HTTPException(
            status_code=500,
            detail="Failed to clean up conversation files"
        ) from error

    deleted = delete_thread(
        db,
        thread_id,
        current_user.id
    )

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return {
        "message": "Conversation deleted successfully"
    }


def _is_within_root(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False
