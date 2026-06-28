import json
import threading
from sqlalchemy.orm import Session
from app.models.document import Document, DocumentStatus
from app.services.kg.triple_extractor import extract_triples
from app.services.kg.doc_classifier import classify_document, get_document_embedding
from app.services.kg.graph_builder import store_triples
from app.services.rag.chunker import chunk_text


def run_kg_pipeline(document_id: int, text: str, db: Session):
    """
    Runs the full KG pipeline in a background thread.

    Steps:
    1. Get document info from DB.
    2. Embed the document (for category classification).
    3. Classify: which KG category does this doc belong to?
    4. Update the document record with its category.
    5. Chunk the text and extract triples from each chunk.
    6. Store all triples in Neo4j.
    7. Mark document as kg_ready.
    """

    def _task():
        try:
            # Fetch the document record
            doc = db.query(Document).filter(Document.id == document_id).first()
            if not doc:
                print(f"KG pipeline: Document {document_id} not found")
                return

            user_id = doc.user_id
            chat_id = doc.chat_id

            print(f"KG pipeline started for document {document_id} (user={user_id}, chat={chat_id})")

            # Step 1 — Get document-level embedding for classification
            doc_embedding = get_document_embedding(text)

            # Step 2 — Classify: merge into existing category or create new one
            category_id = classify_document(
                user_id=user_id,
                chat_id=chat_id,
                doc_embedding=doc_embedding,
                db=db,
            )

            # Step 3 — Store the category + embedding on the document record
            doc.doc_category_id = category_id
            doc.embedding_json = json.dumps(doc_embedding)
            db.commit()

            # Step 4 — Chunk the text and extract triples from each chunk
            # We do this chunk by chunk so we don't overload the model
            chunks = chunk_text(text)
            all_triples = []

            for i, chunk in enumerate(chunks):
                print(f"KG pipeline: extracting triples from chunk {i+1}/{len(chunks)}")
                triples = extract_triples(chunk)
                all_triples.extend(triples)

            print(f"KG pipeline: extracted {len(all_triples)} total triples")

            # Step 5 — Store all triples in Neo4j
            if all_triples:
                store_triples(
                    triples=all_triples,
                    user_id=user_id,
                    chat_id=chat_id,
                    category_id=category_id,
                    document_id=document_id,
                )

            # Step 6 — Mark document as fully processed
            doc.status = DocumentStatus.kg_ready
            db.commit()

            print(f"KG pipeline complete for document {document_id} — {len(all_triples)} triples stored")

        except Exception as e:
            print(f"KG pipeline error for document {document_id}: {e}")
            # Don't crash — document stays in rag_ready, user can still query via RAG
        finally:
            db.close()

    # Run in a daemon thread so it doesn't block the upload response
    thread = threading.Thread(target=_task, daemon=True)
    thread.start()