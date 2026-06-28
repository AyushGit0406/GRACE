import chromadb
from chromadb.config import Settings
from app.core.config import settings as app_settings

# Chroma uses L2 distance — lower = more similar
# Threshold of 1.2 filters out clearly irrelevant chunks
RELEVANCE_THRESHOLD = 1.2

def get_chroma_client():
    return chromadb.HttpClient(
        host=app_settings.chroma_host,
        port=app_settings.chroma_port,
        settings=Settings(anonymized_telemetry=False)
    )

def retrieve_chunks(
    query: str,
    user_id: int,
    chat_id: int,
    n_results: int = 5
) -> list[dict]:
    client = get_chroma_client()
    collection_name = f"user_{user_id}_chat_{chat_id}"

    try:
        collection = client.get_collection(name=collection_name)
    except Exception:
        return []

    # Get more results than needed so we can filter
    results = collection.query(
        query_texts=[query],
        n_results=min(n_results * 2, 10)
    )

    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0] if results.get("distances") else []

    chunks = []
    for i, doc in enumerate(documents):
        distance = distances[i] if i < len(distances) else 999
        metadata = metadatas[i] if i < len(metadatas) else {}

        # Filter irrelevant chunks
        if distance > RELEVANCE_THRESHOLD:
            continue

        chunks.append({
            "content": doc,
            "document_id": metadata.get("document_id"),
            "chunk_index": metadata.get("chunk_index"),
            "distance": distance,
        })

    # Return top n_results by relevance
    chunks.sort(key=lambda x: x["distance"])
    return chunks[:n_results]





# import chromadb
# from chromadb.config import Settings
# from app.core.config import settings as app_settings

# def get_chroma_client():
#     return chromadb.HttpClient(
#         host=app_settings.chroma_host,
#         port=app_settings.chroma_port,
#         settings=Settings(anonymized_telemetry=False)
#     )

# def retrieve_chunks(
#     query: str,
#     user_id: int,
#     chat_id: int,
#     n_results: int = 5
# ) -> list[dict]:
#     client = get_chroma_client()
#     collection_name = f"user_{user_id}_chat_{chat_id}"

#     try:
#         collection = client.get_collection(name=collection_name)
#     except Exception:
#         return []

#     results = collection.query(
#         query_texts=[query],
#         n_results=n_results
#     )

#     documents = results.get("documents", [[]])[0]
#     metadatas = results.get("metadatas", [[]])[0]
#     distances = results.get("distances", [[]])[0] if results.get("distances") else []

#     chunks = []
#     for index, document in enumerate(documents):
#         metadata = metadatas[index] if index < len(metadatas) else {}
#         chunks.append({
#             "content": document,
#             "document_id": metadata.get("document_id"),
#             "chunk_index": metadata.get("chunk_index"),
#             "distance": distances[index] if index < len(distances) else None,
#         })

#     return chunks
