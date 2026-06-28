from app.db.neo4j_client import run_query


def store_triples(
    triples: list[dict],
    user_id: int,
    chat_id: int,
    category_id: int,
    document_id: int,
):
    """
    Store a list of {subject, relation, object} triples into Neo4j.

    Every node is tagged with user_id, chat_id, and category_id.
    This ensures complete isolation between users and between unrelated document groups.

    Node structure:
        (:Entity {name: "...", user_id: ..., chat_id: ..., category_id: ...})

    Relationship structure:
        -[:RELATION {type: "...", document_id: ..., user_id: ..., chat_id: ...}]->
    """
    if not triples:
        return

    for triple in triples:
        subject = triple["subject"]
        relation = triple["relation"].upper().replace(" ", "_")  # Neo4j convention
        obj = triple["object"]

        # MERGE ensures we don't create duplicate nodes for the same entity
        # within the same user+chat+category scope
        query = """
        MERGE (s:Entity {
            name: $subject,
            user_id: $user_id,
            chat_id: $chat_id,
            category_id: $category_id
        })
        MERGE (o:Entity {
            name: $object,
            user_id: $user_id,
            chat_id: $chat_id,
            category_id: $category_id
        })
        MERGE (s)-[r:RELATION {
            type: $relation,
            user_id: $user_id,
            chat_id: $chat_id,
            document_id: $document_id
        }]->(o)
        """
        try:
            run_query(query, {
                "subject": subject,
                "relation": relation,
                "object": obj,
                "user_id": user_id,
                "chat_id": chat_id,
                "category_id": category_id,
                "document_id": document_id,
            })
        except Exception as e:
            print(f"Graph store error for triple ({subject}, {relation}, {obj}): {e}")