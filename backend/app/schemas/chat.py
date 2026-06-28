from pydantic import BaseModel, Field
from datetime import datetime
from app.schemas.document import DocumentResponse

class ChatCreate(BaseModel):
    title: str = "New Chat"

class ChatResponse(BaseModel):
    id: int
    title: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class MessageResponse(BaseModel):
    id: int
    role: str
    content: str
    created_at: datetime

    class Config:
        from_attributes = True

class ChatDetailResponse(BaseModel):
    id: int
    title: str
    created_at: datetime
    updated_at: datetime
    messages: list[MessageResponse] = Field(default_factory=list)
    documents: list[DocumentResponse] = Field(default_factory=list)

    class Config:
        from_attributes = True
