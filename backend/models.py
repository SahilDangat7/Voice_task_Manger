from pydantic import BaseModel
from typing import Optional, List

class TranscriptRequest(BaseModel):
    transcript: str
    conversation_history: Optional[List[dict]] = []

class TaskReponse(BaseModel):
    id: int
    title: str
    datetime: Optional[str] = None
    completed: bool = False
    created_at: Optional[str] = None

    