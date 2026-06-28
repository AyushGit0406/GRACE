from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # MySQL
    mysql_host: str
    mysql_port: int
    mysql_database: str
    mysql_user: str
    mysql_password: str

    # Chroma
    chroma_host: str
    chroma_port: int

    # Neo4j
    neo4j_uri: str
    neo4j_username: str
    neo4j_password: str

    # Ollama
    ollama_base_url: str
    ollama_model: str
    ollama_embed_model: str

    # JWT
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

settings = Settings()