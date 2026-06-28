from app.db.neo4j_client import run_query


def retrieve_graph_context(
    question: str,
    user_id: int,
    chat_id: int,
    category_ids: list[int] | None = None,
    max_hops: int = 2,
    max_results: int = 15,
) -> list[str]:
    """
    Find relevant triples from the KG for a question.

    If category_ids are provided, retrieval is restricted to those document
    groups so unrelated uploaded documents do not leak into the answer.
    """
    keywords = _extract_keywords(question)
    if not keywords:
        return []

    params = {
        "user_id": user_id,
        "chat_id": chat_id,
        "keywords": keywords[:5],
        "category_ids": category_ids or [],
    }
    category_filter = "AND n.category_id IN $category_ids" if category_ids else ""

    seed_query = f"""
    MATCH (n:Entity {{user_id: $user_id, chat_id: $chat_id}})
    WHERE any(kw IN $keywords WHERE toLower(n.name) CONTAINS toLower(kw))
    {category_filter}
    RETURN n.name AS name
    LIMIT 10
    """
    try:
        seed_results = run_query(seed_query, params)
    except Exception as e:
        print(f"Graph retriever seed error: {e}")
        return []

    if not seed_results:
        return []

    seed_names = [r["name"] for r in seed_results]
    traverse_category_filter = (
        "AND start.category_id IN $category_ids" if category_ids else ""
    )

    traverse_query = f"""
    MATCH path = (start:Entity {{user_id: $user_id, chat_id: $chat_id}})-[r:RELATION*1..{max_hops}]->(end:Entity {{user_id: $user_id, chat_id: $chat_id}})
    WHERE start.name IN $seed_names
    {traverse_category_filter}
    RETURN nodes(path) AS nodes, relationships(path) AS rels
    LIMIT {max_results}
    """
    try:
        path_results = run_query(
            traverse_query,
            {**params, "seed_names": seed_names},
        )
    except Exception as e:
        print(f"Graph retriever traversal error: {e}")
        return []

    facts = []
    for record in path_results:
        nodes = record.get("nodes", [])
        rels = record.get("rels", [])
        parts = []

        for i, rel in enumerate(rels):
            if i < len(nodes):
                parts.append(_get_property(nodes[i], "name", "?"))
            rel_type = _get_property(rel, "type", "RELATED_TO")
            rel_type = str(rel_type).replace("_", " ").lower()
            parts.append(f"--[{rel_type}]-->")

        if nodes:
            parts.append(_get_property(nodes[-1], "name", "?"))

        if parts:
            facts.append(" ".join(parts))

    return facts


def _get_property(value, key: str, default=None):
    if value is None:
        return default

    if hasattr(value, "get"):
        try:
            return value.get(key, default)
        except Exception:
            pass

    try:
        if key in value:
            return value[key]
    except Exception:
        pass

    if isinstance(value, tuple):
        for item in value:
            found = _get_property(item, key, None)
            if found is not None:
                return found

    return default


def _extract_keywords(question: str) -> list[str]:
    stopwords = {
        "what", "which", "who", "where", "when", "how", "why",
        "is", "are", "was", "were", "the", "a", "an", "and",
        "or", "but", "in", "on", "at", "to", "for", "of",
        "with", "by", "from", "about", "tell", "me", "does",
        "do", "did", "has", "have", "had", "can", "could",
        "will", "would", "should", "may", "might", "this",
        "that", "these", "those", "it", "its", "their",
    }
    words = question.lower().split()
    return [w.strip("?.,!;:()[]{}") for w in words if w not in stopwords and len(w) > 2]
