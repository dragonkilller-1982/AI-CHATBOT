import os
import logging
import shutil
import tempfile
from pathlib import Path
from threading import Lock

from docx import Document as WordDocument
from langchain_core.documents import Document
from langchain_community.document_loaders import PyPDFLoader
from langchain_community.vectorstores import FAISS
from langchain_text_splitters import RecursiveCharacterTextSplitter

from services.embedding_service import embeddings
from config import INDEX_DIR
from utils.helpers import validate_thread_id

logger = logging.getLogger(__name__)
_ocr_engine = None
_ocr_lock = Lock()


class UnreadableUploadError(ValueError):
    pass


def get_index_path(thread_id):
    safe_thread_id = validate_thread_id(thread_id)
    return os.path.join(INDEX_DIR, safe_thread_id)


def _save_index_atomically(vector_store, index_path):
    index_dir = Path(index_path)
    index_dir.parent.mkdir(parents=True, exist_ok=True)
    staging_dir = Path(tempfile.mkdtemp(
        prefix=f".{index_dir.name}-",
        dir=index_dir.parent
    ))
    backup_dir = None

    try:
        vector_store.save_local(str(staging_dir))

        if index_dir.exists():
            backup_dir = Path(tempfile.mkdtemp(
                prefix=f".{index_dir.name}-backup-",
                dir=index_dir.parent
            ))
            backup_dir.rmdir()
            index_dir.rename(backup_dir)

        try:
            staging_dir.rename(index_dir)
        except OSError:
            if backup_dir is not None:
                try:
                    backup_dir.rename(index_dir)
                    backup_dir = None
                except OSError:
                    logger.exception("Failed to restore the previous PDF index")
            raise

        if backup_dir is not None:
            try:
                shutil.rmtree(backup_dir)
            except OSError:
                logger.exception("Failed to remove the previous PDF index backup")
            backup_dir = None
    finally:
        if staging_dir.exists():
            shutil.rmtree(staging_dir)


def _load_file_documents(file_path, filename):
    extension = Path(filename).suffix.lower()

    if extension == ".pdf":
        documents = PyPDFLoader(str(file_path)).load()
        for document in documents:
            document.metadata["source"] = filename
        return documents

    if extension == ".docx":
        word_document = WordDocument(str(file_path))
        parts = [
            paragraph.text.strip()
            for paragraph in word_document.paragraphs
            if paragraph.text.strip()
        ]
        for table in word_document.tables:
            for row in table.rows:
                values = [cell.text.strip() for cell in row.cells]
                if any(values):
                    parts.append(" | ".join(values))
        text = "\n".join(parts)
        if not text:
            raise UnreadableUploadError(f"No readable text found in {filename}.")
        return [Document(page_content=text, metadata={"source": filename})]

    if extension in {".png", ".jpg", ".jpeg"}:
        global _ocr_engine
        with _ocr_lock:
            if _ocr_engine is None:
                from rapidocr_onnxruntime import RapidOCR

                _ocr_engine = RapidOCR()
            results, _ = _ocr_engine(str(file_path))

        lines = [
            result[1].strip()
            for result in (results or [])
            if len(result) > 1 and isinstance(result[1], str) and result[1].strip()
        ]
        text = "\n".join(lines)
        if not text:
            raise UnreadableUploadError(
                f"No readable text found in image {filename}."
            )
        return [Document(page_content=text, metadata={"source": filename})]

    raise ValueError(f"Unsupported file type: {extension or 'unknown'}.")


def ingest_files(files, thread_id):
    index_path = get_index_path(thread_id)
    documents = []
    for file_path, filename in files:
        documents.extend(_load_file_documents(file_path, filename))

    if not documents:
        raise UnreadableUploadError(
            "No readable content found in the uploaded files."
        )

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200
    )

    chunks = splitter.split_documents(documents)

    if not chunks:
        raise UnreadableUploadError("No readable text could be extracted.")

    # Add to an existing index if one exists.
    if os.path.exists(index_path):

        vector_store = FAISS.load_local(
            index_path,
            embeddings,
            allow_dangerous_deserialization=True
        )

        vector_store.add_documents(chunks)

    else:
        vector_store = FAISS.from_documents(
            chunks,
            embeddings
        )

    _save_index_atomically(vector_store, index_path)

    return {
        "filenames": [os.path.basename(filename) for _, filename in files],
        "documents": len(documents),
        "chunks": len(chunks)
    }


def ingest_pdf(pdf_path, thread_id, filename):
    result = ingest_files([(pdf_path, filename)], thread_id)
    return result


def search_pdf(query, thread_id):

    index_path = get_index_path(thread_id)

    if not os.path.exists(index_path):
        return []

    vector_store = FAISS.load_local(
        index_path,
        embeddings,
        allow_dangerous_deserialization=True
    )

    results = vector_store.similarity_search(
        query,
        k=4
    )

    return [
        {
            "content": doc.page_content,
            "source": doc.metadata.get("source"),
            "page": doc.metadata.get("page")
        }
        for doc in results
    ]