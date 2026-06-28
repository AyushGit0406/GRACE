from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum, Text
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.db.mysql import Base


class DocumentStatus(str, enum.Enum):
    processing = "processing"
    rag_ready = "rag_ready"
    kg_ready = "kg_ready"


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    chat_id = Column(Integer, ForeignKey("chats.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    status = Column(Enum(DocumentStatus), default=DocumentStatus.processing)

    # Which KG category this document belongs to (used for graph namespace)
    doc_category_id = Column(Integer, nullable=True)

    # JSON-serialized embedding vector (used by doc classifier)
    embedding_json = Column(Text, nullable=True)

    uploaded_at = Column(DateTime, default=datetime.utcnow)

    chat = relationship("Chat", back_populates="documents")