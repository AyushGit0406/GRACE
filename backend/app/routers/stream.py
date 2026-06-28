from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
import json

from app.core.dependencies import get_db, get_current_user
from app.models.user import User
from app.models.chat import Chat
from app.models.message import Message
from app.services.reasoning.context_manager import build_context
from app.services.reasoning.orchestrator import get_context_for_question
from app.services.model.ollama_client import stream, build_prompt

router = APIRouter(prefix="/chats", tags=["Stream"])


class QueryRequest(BaseModel):
    question: str


@router.post("/{chat_id}/stream")
def stream_response(
    chat_id: int,
    body: QueryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    chat = db.query(Chat).filter(Chat.id == chat_id, Chat.user_id == current_user.id).first()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")

    messages = (
        db.query(Message)
        .filter(Message.chat_id == chat_id)
        .order_by(Message.created_at.asc())
        .all()
    )
    context = build_context(messages)

    # Now returns 3 values — rag, kg, tabular
    rag_chunks, kg_facts, tabular_facts = get_context_for_question(
        question=body.question,
        user_id=current_user.id,
        chat_id=chat_id,
        db=db,
    )

    prompt = build_prompt(context, rag_chunks, kg_facts, tabular_facts, body.question)

    # Save user message
    user_msg = Message(chat_id=chat_id, role="user", content=body.question)
    db.add(user_msg)
    db.commit()

    def event_generator():
        full_response = []
        try:
            yield f"data: {json.dumps({'type': 'thinking'})}\n\n"

            for token in stream(prompt):
                full_response.append(token)
                yield f"data: {json.dumps({'type': 'token', 'content': token})}\n\n"

            assistant_content = "".join(full_response)
            assistant_msg = Message(chat_id=chat_id, role="assistant", content=assistant_content)
            db.add(assistant_msg)
            db.commit()

            yield f"data: {json.dumps({'type': 'done'})}\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'content': str(e)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )







# from fastapi import APIRouter, Depends, HTTPException
# from fastapi.responses import StreamingResponse
# from sqlalchemy.orm import Session
# from pydantic import BaseModel
# import json

# from app.core.dependencies import get_db, get_current_user
# from app.models.user import User
# from app.models.chat import Chat
# from app.models.message import Message
# from app.services.reasoning.context_manager import build_context
# from app.services.reasoning.orchestrator import get_context_for_question
# from app.services.model.ollama_client import stream, build_prompt

# router = APIRouter(prefix="/chats", tags=["Stream"])


# class QueryRequest(BaseModel):
#     question: str


# @router.post("/{chat_id}/stream")
# def stream_response(
#     chat_id: int,
#     body: QueryRequest,
#     db: Session = Depends(get_db),
#     current_user: User = Depends(get_current_user),
# ):
#     # Verify chat belongs to user
#     chat = db.query(Chat).filter(Chat.id == chat_id, Chat.user_id == current_user.id).first()
#     if not chat:
#         raise HTTPException(status_code=404, detail="Chat not found")

#     # Get conversation history (last 8 messages for context)
#     messages = (
#         db.query(Message)
#         .filter(Message.chat_id == chat_id)
#         .order_by(Message.created_at.asc())
#         .all()
#     )
#     context = build_context(messages)

#     # Get RAG chunks + KG facts (hybrid if KG ready, RAG-only if still processing)
#     rag_chunks, kg_facts, tabular_facts = get_context_for_question(
#         question=body.question,
#         user_id=current_user.id,
#         chat_id=chat_id,
#         db=db,
#     )

#     # Build the full prompt
#     prompt = build_prompt(context, rag_chunks, kg_facts, tabular_facts, body.question)

#     # Save the user message to DB before streaming
#     user_msg = Message(chat_id=chat_id, role="user", content=body.question)
#     db.add(user_msg)
#     db.commit()

#     def event_generator():
#         full_response = []
#         try:
#             # Tell the frontend "model is thinking"
#             yield f"data: {json.dumps({'type': 'thinking'})}\n\n"

#             # Stream tokens
#             for token in stream(prompt):
#                 full_response.append(token)
#                 yield f"data: {json.dumps({'type': 'token', 'content': token})}\n\n"

#             # Save complete assistant response to DB
#             assistant_content = "".join(full_response)
#             assistant_msg = Message(chat_id=chat_id, role="assistant", content=assistant_content)
#             db.add(assistant_msg)
#             db.commit()

#             # Tell frontend streaming is done
#             yield f"data: {json.dumps({'type': 'done'})}\n\n"

#         except Exception as e:
#             yield f"data: {json.dumps({'type': 'error', 'content': str(e)})}\n\n"

#     return StreamingResponse(
#         event_generator(),
#         media_type="text/event-stream",
#         headers={
#             "Cache-Control": "no-cache",
#             "X-Accel-Buffering": "no",
#         },
#     )
