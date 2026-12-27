import logging
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from api.dependencies import get_current_user
from config import UPLOAD_DIR
from database.connection import get_db
from database.models import Conversation, UploadedFile, User
from services.pdf_service import UnreadableUploadError, ingest_files
from utils.helpers import validate_thread_id
from utils.upload_validation import validate_upload_counts

logger = logging.getLogger(__name__)

router = APIRouter()
UPLOAD_DIR = Path(UPLOAD_DIR).resolve()
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_TOTAL_SIZE = 50 * 1024 * 1024
SUPPORTED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".docx"}


def _has_valid_signature(extension, file_bytes):
    signatures = {
        ".pdf": file_bytes.startswith(b"%PDF-"),
        ".png": file_bytes.startswith(b"\x89PNG\r\n\x1a\n"),
        ".jpg": file_bytes.startswith(b"\xff\xd8\xff"),
        ".jpeg": file_bytes.startswith(b"\xff\xd8\xff"),
        ".docx": file_bytes.startswith(b"PK\x03\x04"),
    }
    return signatures.get(extension, False)


@router.post("/upload/{thread_id}")
async def upload_files(
    thread_id: str,
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stored_paths = []
    uploaded_records = []
    records_committed = False

    try:
        try:
            thread_id = validate_thread_id(thread_id)
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error

        thread = db.query(Conversation).filter(
            Conversation.thread_id == thread_id,
            Conversation.user_id == current_user.id,
        ).first()
        if not thread:
            raise HTTPException(status_code=404, detail="Conversation not found")

        if not files:
            raise HTTPException(status_code=400, detail="Select at least one file.")
        try:
            validate_upload_counts(upload.filename or "" for upload in files)
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error

        prepared_files = []
        total_size = 0
        for upload in files:
            if not upload.filename:
                raise HTTPException(status_code=400, detail="A selected file has no name.")

            filename = Path(upload.filename).name
            extension = Path(filename).suffix.lower()
            if extension not in SUPPORTED_EXTENSIONS:
                raise HTTPException(
                    status_code=400,
                    detail="Supported files are PDF, PNG/JPG images, and Word DOCX documents.",
                )

            file_bytes = await upload.read(MAX_FILE_SIZE + 1)
            if len(file_bytes) > MAX_FILE_SIZE:
                raise HTTPException(
                    status_code=413,
                    detail=f"{filename} exceeds the 10 MB per-file limit.",
                )
            total_size += len(file_bytes)
            if total_size > MAX_TOTAL_SIZE:
                raise HTTPException(
                    status_code=413,
                    detail="The combined upload size cannot exceed 50 MB.",
                )
            if not _has_valid_signature(extension, file_bytes):
                raise HTTPException(
                    status_code=400,
                    detail=f"{filename} does not contain a valid {extension.upper()} file.",
                )
            prepared_files.append((filename, extension, file_bytes))

        user_folder = UPLOAD_DIR / str(current_user.id)
        user_folder.mkdir(parents=True, exist_ok=True)

        for filename, extension, file_bytes in prepared_files:
            file_path = user_folder / f"{uuid.uuid4()}{extension}"
            file_path.write_bytes(file_bytes)
            stored_paths.append(file_path)
            uploaded_records.append(
                UploadedFile(
                    user_id=current_user.id,
                    thread_id=thread_id,
                    filename=filename,
                    file_path=str(file_path),
                )
            )

        db.add_all(uploaded_records)
        db.commit()
        records_committed = True

        ingest_files(
            [
                (Path(record.file_path), record.filename)
                for record in uploaded_records
            ],
            thread_id,
        )

        return {
            "message": f"{len(uploaded_records)} file(s) uploaded and processed successfully.",
            "thread_id": thread_id,
            "files": [
                {"file_id": record.id, "filename": record.filename}
                for record in uploaded_records
            ],
        }

    except HTTPException:
        raise
    except Exception as error:
        db.rollback()
        if records_committed:
            db.query(UploadedFile).filter(
                UploadedFile.id.in_([record.id for record in uploaded_records])
            ).delete(synchronize_session=False)
            db.commit()
        for file_path in stored_paths:
            try:
                file_path.unlink(missing_ok=True)
            except OSError:
                logger.exception("Failed to remove an uploaded file after processing failed")

        if isinstance(error, UnreadableUploadError):
            raise HTTPException(status_code=422, detail=str(error)) from error

        logger.exception("Multi-file upload failed")
        raise HTTPException(
            status_code=500,
            detail=(
                "One or more files could not be read. Use text-based PDFs, "
                "readable screenshots, or DOCX documents and try again."
            ),
        ) from error
    finally:
        for upload in files:
            await upload.close()
