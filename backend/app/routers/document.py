import os
import shutil
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from app.core.dependencies import get_db, get_current_user
from app.models.user import User
from app.models.chat import Chat
from app.models.document import Document, DocumentStatus
from app.schemas.document import DocumentResponse
from app.services.parser.pdf_parser import parse_pdf
from app.services.parser.excel_parser import parse_excel
from app.services.parser.csv_parser import parse_csv
from app.services.parser.ppt_parser import parse_ppt
from app.services.rag.chunker import chunk_text
from app.services.rag.embedder import embed_chunks

router = APIRouter(prefix="/chats/{chat_id}/documents", tags=["Documents"])

UPLOAD_DIR = "/app/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

ALLOWED_EXTENSIONS = {".pdf", ".xlsx", ".xls", ".csv", ".ppt", ".pptx"}

@router.post("", response_model=DocumentResponse)
def upload_document(
    chat_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Verify chat exists and belongs to user
    chat = db.query(Chat).filter(
        Chat.id == chat_id,
        Chat.user_id == current_user.id
    ).first()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")

    # Validate extension
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"File type {ext} not supported")

    # Save file to disk
    save_path = os.path.join(UPLOAD_DIR, f"user_{current_user.id}_{chat_id}_{file.filename}")
    with open(save_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    # Parse based on file type
    try:
        if ext == ".pdf":
            text = parse_pdf(save_path)
        elif ext in (".xlsx", ".xls"):
            text, _ = parse_excel(save_path)
        elif ext == ".csv":
            text, _ = parse_csv(save_path)
        elif ext in (".ppt", ".pptx"):
            text = parse_ppt(save_path)
        else:
            text = ""
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Parsing error: {str(e)}")

    # Create DB record
    doc = Document(
        chat_id=chat_id,
        user_id=current_user.id,
        filename=file.filename,
        file_path=save_path,
        status=DocumentStatus.processing
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    # Embed for RAG
    try:
        chunks = chunk_text(text)
        if chunks:
            embed_chunks(chunks, current_user.id, chat_id, doc.id)
        doc.status = DocumentStatus.rag_ready
        db.commit()
        db.refresh(doc)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Embedding error: {str(e)}")

    # Start KG pipeline in background
    try:
        from app.tasks.kg_pipeline_task import run_kg_pipeline
        from app.db.mysql import SessionLocal
        kg_db = SessionLocal()
        run_kg_pipeline(doc.id, text, kg_db)
    except Exception as e:
        print(f"KG pipeline failed to start: {e}")

    return doc

@router.get("", response_model=list[DocumentResponse])
def list_documents(
    chat_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return db.query(Document).filter(
        Document.chat_id == chat_id,
        Document.user_id == current_user.id
    ).all()

@router.get("/{document_id}/status")
def get_document_status(
    chat_id: int,
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    doc = db.query(Document).filter(
        Document.id == document_id,
        Document.chat_id == chat_id,
        Document.user_id == current_user.id
    ).first()

    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    return {"id": doc.id, "filename": doc.filename, "status": doc.status}