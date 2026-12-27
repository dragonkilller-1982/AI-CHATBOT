from pydantic import BaseModel, Field

from utils.upload_validation import MAX_FILES_PER_MESSAGE


class ChatRequest(BaseModel):

    thread_id: str

    message: str = Field(
        min_length=1,
        max_length=10000
    )

    uploaded_file_ids: list[int] = Field(
        default_factory=list,
        max_length=MAX_FILES_PER_MESSAGE,
    )


class ThreadTitleRequest(BaseModel):

    title: str = Field(
        min_length=1,
        max_length=100
    )