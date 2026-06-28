from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.dependencies import get_db, get_current_user
from app.models.user import User
from app.models.chat import Chat
from app.models.message import Message
from app.schemas.chat import ChatCreate, ChatResponse, ChatDetailResponse

router = APIRouter(prefix="/chats", tags=["Chats"])


@router.post("", response_model=ChatResponse)
def create_chat(
    body: ChatCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    chat = Chat(user_id=current_user.id, title=body.title)
    db.add(chat)
    db.commit()
    db.refresh(chat)
    return chat


@router.get("", response_model=list[ChatResponse])
def list_chats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(Chat)
        .filter(Chat.user_id == current_user.id)
        .order_by(Chat.updated_at.desc())
        .all()
    )


@router.get("/{chat_id}", response_model=ChatDetailResponse)
def get_chat(
    chat_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    chat = db.query(Chat).filter(Chat.id == chat_id, Chat.user_id == current_user.id).first()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    return chat


@router.patch("/{chat_id}/title", response_model=ChatResponse)
def update_title(
    chat_id: int,
    body: ChatCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    chat = db.query(Chat).filter(Chat.id == chat_id, Chat.user_id == current_user.id).first()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    chat.title = body.title
    db.commit()
    db.refresh(chat)
    return chat


@router.delete("/{chat_id}")
def delete_chat(
    chat_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    chat = db.query(Chat).filter(Chat.id == chat_id, Chat.user_id == current_user.id).first()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")

    # 1 — Delete the Neo4j knowledge graph for this chat
    try:
        from app.db.neo4j_client import delete_user_chat_graph
        delete_user_chat_graph(user_id=current_user.id, chat_id=chat_id)
    except Exception as e:
        print(f"Neo4j cleanup error on chat delete: {e}")

    # 2 — Delete the ChromaDB vector collection for this chat
    try:
        from app.services.rag.embedder import get_chroma_client
        chroma_client = get_chroma_client()
        collection_name = f"user_{current_user.id}_chat_{chat_id}"
        try:
            chroma_client.delete_collection(collection_name)
        except Exception:
            pass  # Collection might not exist if no docs were uploaded
    except Exception as e:
        print(f"ChromaDB cleanup error on chat delete: {e}")

    # 3 — Delete the chat from MySQL (cascades to messages + documents automatically)
    db.delete(chat)
    db.commit()

    return {"message": "Chat and all associated data deleted successfully"}