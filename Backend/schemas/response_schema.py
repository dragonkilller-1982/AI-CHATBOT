from pydantic import BaseModel
from typing import Any, Optional


class ChatResponse(BaseModel):

    thread_id: str
    response: str


class APIResponse(BaseModel):

    success: bool
    message: str
    data: Optional[Any] = None