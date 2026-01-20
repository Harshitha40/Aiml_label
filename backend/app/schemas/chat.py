from pydantic import BaseModel
from typing import Optional

class ChatRequest(BaseModel):
    visit_id: str
    question: str

class ChatResponse(BaseModel):
    answer: str