import pymysql
import chromadb
from neo4j import GraphDatabase
import httpx
from app.core.config import settings

def check_mysql():
    conn = pymysql.connect(
        host=settings.mysql_host, port=settings.mysql_port,
        user=settings.mysql_user, password=settings.mysql_password,
        database=settings.mysql_database
    )
    print("✅ MySQL OK")
    conn.close()

def check_chroma():
    client = chromadb.HttpClient(
        host=settings.chroma_host,
        port=settings.chroma_port
    )
    client.heartbeat()
    print("✅ Chroma OK")

def check_neo4j():
    driver = GraphDatabase.driver(
        settings.neo4j_uri,
        auth=(settings.neo4j_username, settings.neo4j_password)
    )
    driver.verify_connectivity()
    print("✅ Neo4j OK")
    driver.close()

def check_ollama():
    r = httpx.get(f"{settings.ollama_base_url}/api/tags")
    models = [m["name"] for m in r.json().get("models", [])]
    print(f"✅ Ollama OK — models: {models}")

if __name__ == "__main__":
    check_mysql()
    check_chroma()
    check_neo4j()
    check_ollama()