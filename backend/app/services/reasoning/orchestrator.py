from sqlalchemy.orm import Session
from app.models.document import Document, DocumentStatus
from app.services.rag.retriever import retrieve_chunks
from app.services.kg.graph_retriever import retrieve_graph_context
from app.services.tabular.tabular_agent import answer_tabular_question

# Simple keywords that suggest the user is asking about their documents
DOCUMENT_INTENT_KEYWORDS = {
    "document", "file", "pdf", "csv", "excel", "sheet", "table",
    "uploaded", "report", "data", "summary", "what does", "according",
    "mention", "says", "show", "find in", "search"
}

def get_context_for_question(
    question: str,
    user_id: int,
    chat_id: int,
    db: Session,
) -> tuple[list[dict], list[str], list[str]]:

    chat_documents = (
        db.query(Document)
        .filter(Document.chat_id == chat_id, Document.user_id == user_id)
        .all()
    )

    # If no documents uploaded at all, skip all retrieval
    if not chat_documents:
        return [], [], []

    # Always retrieve RAG chunks (retriever filters by relevance threshold)
    rag_chunks = retrieve_chunks(question, user_id, chat_id)

    # Attach filename to each chunk
    documents_by_id = {doc.id: doc for doc in chat_documents}
    for chunk in rag_chunks:
        doc = documents_by_id.get(chunk.get("document_id"))
        if doc:
            chunk["filename"] = doc.filename

    # KG facts — only if any document is kg_ready
    ready_categories = {
        doc.doc_category_id
        for doc in chat_documents
        if doc.status == DocumentStatus.kg_ready and doc.doc_category_id is not None
    }

    kg_facts = []
    if ready_categories and rag_chunks:
        retrieved_categories = {
            documents_by_id[chunk["document_id"]].doc_category_id
            for chunk in rag_chunks
            if chunk.get("document_id") in documents_by_id
            and documents_by_id[chunk["document_id"]].doc_category_id is not None
        }
        category_ids = sorted(retrieved_categories & ready_categories) or sorted(ready_categories)
        kg_facts = retrieve_graph_context(question, user_id, chat_id, category_ids=category_ids)

    # Tabular agent — runs pandas computations for CSV/Excel questions
    tabular_facts = answer_tabular_question(question, chat_documents)

    return rag_chunks, kg_facts, tabular_facts












# from sqlalchemy.orm import Session
# from app.models.document import Document, DocumentStatus
# from app.services.rag.retriever import retrieve_chunks
# from app.services.kg.graph_retriever import retrieve_graph_context
# from app.services.tabular.tabular_agent import answer_tabular_question


# def get_context_for_question(
#     question: str,
#     user_id: int,
#     chat_id: int,
#     db: Session,
# ) -> tuple[list[dict], list[str], list[str]]:
#     """
#     Returns (rag_chunks, kg_facts, tabular_facts) for a given question.

#     Logic:
#     - Always retrieve RAG chunks (available as soon as doc is uploaded).
#     - If ANY document in this chat is kg_ready, also query the knowledge graph.
#     - This gives hybrid answering once KG is built, RAG-only while it's still processing.
#     """
#     # Always get RAG chunks
#     rag_chunks = retrieve_chunks(question, user_id, chat_id)

#     chat_documents = (
#         db.query(Document)
#         .filter(Document.chat_id == chat_id, Document.user_id == user_id)
#         .all()
#     )
#     documents_by_id = {doc.id: doc for doc in chat_documents}

#     for chunk in rag_chunks:
#         document = documents_by_id.get(chunk.get("document_id"))
#         if document:
#             chunk["filename"] = document.filename

#     # Check if KG is ready for any document in this chat
#     ready_categories = {
#         document.doc_category_id
#         for document in chat_documents
#         if document.status == DocumentStatus.kg_ready and document.doc_category_id is not None
#     }

#     retrieved_categories = {
#         documents_by_id[chunk["document_id"]].doc_category_id
#         for chunk in rag_chunks
#         if chunk.get("document_id") in documents_by_id
#         and documents_by_id[chunk["document_id"]].doc_category_id is not None
#     }
#     category_ids = sorted(retrieved_categories & ready_categories)

#     kg_facts = []
#     if ready_categories:
#         kg_facts = retrieve_graph_context(
#             question,
#             user_id,
#             chat_id,
#             category_ids=category_ids or sorted(ready_categories),
#         )

#     tabular_facts = answer_tabular_question(question, chat_documents)

#     return rag_chunks, kg_facts, tabular_facts
