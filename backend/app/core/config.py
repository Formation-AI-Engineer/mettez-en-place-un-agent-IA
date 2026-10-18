"""Configuration centralisée, lue depuis les variables d'environnement (ou un fichier .env)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Application
    app_name: str = "Chess Opening Agent"
    app_env: str = "dev"
    api_prefix: str = "/api/v1"
    log_level: str = "info"
    cors_origins: str = "http://localhost:4200"

    # MongoDB
    mongo_uri: str = "mongodb://chess:chess@mongo:27017"
    mongo_db: str = "chess_agent"

    # Milvus
    milvus_uri: str = "http://milvus:19530"
    milvus_collection: str = "wikichess_openings"

    # LLM
    llm_provider: str = "groq"
    llm_model: str = "llama-3.3-70b-versatile"
    groq_api_key: str = ""
    google_api_key: str = ""
    ollama_base_url: str = "http://ollama:11434"

    # Outils externes
    lichess_explorer_url: str = "https://explorer.lichess.ovh"
    lichess_api_url: str = "https://lichess.org/api"
    stockfish_path: str = "/usr/games/stockfish"
    stockfish_depth: int = 15
    youtube_api_key: str = ""

    # Embeddings
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
