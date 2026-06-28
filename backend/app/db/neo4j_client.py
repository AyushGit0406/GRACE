from neo4j import GraphDatabase
from app.core.config import settings

# Single driver instance reused across the app
_driver = None


def get_driver():
    global _driver
    if _driver is None:
        _driver = GraphDatabase.driver(
            settings.neo4j_uri,
            auth=(settings.neo4j_username, settings.neo4j_password),
        )
    return _driver


def close_driver():
    global _driver
    if _driver:
        _driver.close()
        _driver = None


def run_query(query: str, parameters: dict = None):
    """Run a Cypher query and return all records."""
    driver = get_driver()
    with driver.session() as session:
        result = session.run(query, parameters or {})
        return [record.data() for record in result]


def delete_user_chat_graph(user_id: int, chat_id: int):
    """
    Delete ALL nodes and relationships belonging to a specific user+chat.
    Called when a chat is deleted.
    """
    run_query(
        """
        MATCH (n {user_id: $user_id, chat_id: $chat_id})
        DETACH DELETE n
        """,
        {"user_id": user_id, "chat_id": chat_id},
    )