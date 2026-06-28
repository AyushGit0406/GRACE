import json
import math
from sqlalchemy.orm import Session
from app.models.document import Document


def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """Simple cosine similarity between two vectors."""
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    mag_a = math.sqrt(sum(a * a for a in vec_a))
    mag_b = math.sqrt(sum(b * b for b in vec_b))
    if mag_a == 0 or mag_b == 0:
        return 0.0
    return dot / (mag_a * mag_b)


def get_document_embedding(text: str) -> list[float]:
    """
    Get an embedding for a document using Ollama's embedding model.
    We use the first 512 characters as a document fingerprint.
    """
    import httpx
    from app.core.config import settings

    snippet = text[:512]
    try:
        response = httpx.post(
            f"{settings.ollama_base_url}/api/embeddings",
            json={"model": settings.ollama_embed_model, "prompt": snippet},
            timeout=60,
        )
        return response.json().get("embedding", [])
    except Exception as e:
        print(f"Embedding error in doc classifier: {e}")
        return []


def classify_document(
    user_id: int,
    chat_id: int,
    doc_embedding: list[float],
    db: Session,
    threshold: float = 0.75,
) -> int:
    """
    Decide which KG category this document belongs to.

    - Looks at all existing documents for this user that have a stored embedding.
    - If the new doc is similar (cosine > threshold) to an existing category, merge.
    - Otherwise, create a new category.

    Returns a category_id (integer). All documents in the same category
    share one KG namespace in Neo4j.
    """
    # Get all existing documents for this user that have embeddings stored
    existing_docs = (
        db.query(Document)
        .filter(
            Document.user_id == user_id,
            Document.chat_id == chat_id,
            Document.doc_category_id.isnot(None),
        )
        .all()
    )

    # Build a map of category_id -> representative embedding
    # We use the first document in each category as its representative
    category_embeddings: dict[int, list[float]] = {}
    for doc in existing_docs:
        cat_id = doc.doc_category_id
        if cat_id not in category_embeddings and doc.embedding_json:
            try:
                category_embeddings[cat_id] = json.loads(doc.embedding_json)
            except Exception:
                continue

    # Compare new doc's embedding against each category
    best_category = None
    best_similarity = 0.0

    for cat_id, cat_embedding in category_embeddings.items():
        if not cat_embedding or not doc_embedding:
            continue
        sim = cosine_similarity(doc_embedding, cat_embedding)
        if sim > best_similarity:
            best_similarity = sim
            best_category = cat_id

    # If similar enough to an existing category, reuse it
    if best_category is not None and best_similarity >= threshold:
        print(f"Doc classified into existing category {best_category} (sim={best_similarity:.2f})")
        return best_category

    # Otherwise, create a new category ID
    # We use the next available integer (max existing + 1)
    all_categories = {doc.doc_category_id for doc in existing_docs if doc.doc_category_id}
    new_category_id = (max(all_categories) + 1) if all_categories else 1
    print(f"New document category created: {new_category_id}")
    return new_category_id
