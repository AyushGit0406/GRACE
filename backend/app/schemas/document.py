from pydantic import BaseModel
from datetime import datetime
from app.models.document import DocumentStatus

class DocumentResponse(BaseModel):
    id: int
    filename: str
    status: DocumentStatus
    uploaded_at: datetime

    class Config:
        from_attributes = True