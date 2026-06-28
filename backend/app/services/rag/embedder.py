import chromadb
from chromadb.config import Settings
from app.core.config import settings as app_settings

def get_chroma_client():
    return chromadb.HttpClient(
        host=app_settings.chroma_host,
        port=app_settings.chroma_port,
        settings=Settings(anonymized_telemetry=False)
    )

def embed_chunks(
    chunks: list[str],
    user_id: int,
    chat_id: int,
    document_id: int
):
    client = get_chroma_client()
    collection_name = f"user_{user_id}_chat_{chat_id}"
    collection = client.get_or_create_collection(name=collection_name)

    ids = [f"doc_{document_id}_chunk_{i}" for i in range(len(chunks))]
    metadatas = [{"document_id": document_id, "chunk_index": i} for i in range(len(chunks))]

    collection.add(
        documents=chunks,
        ids=ids,
        metadatas=metadatas
    )