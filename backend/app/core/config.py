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
    llm_model: str = "qwen/qwen3.8-27b"
    groq_api_key: str = ""
    google_api_key: str = ""
    ollama_base_url: str = "http://ollama:11434"

    # Outils externes
    lichess_explorer_url: str = "https://explorer.lichess.ovh"
    lichess_api_url: str = "https://lichess.org/api"
    lichess_api_token: str = ""  # jeton personnel (sans scope) : obligatoire pour l'explorer depuis 2026
    lichess_timeout: float = 5.0  # secondes
    lichess_min_games: int = 10  # en dessous, un coup n'est pas considéré comme "théorique"
    lichess_max_moves: int = 8  # nombre de coups théoriques demandés
    cache_ttl_seconds: int = 86400  # durée de vie du cache MongoDB des appels externes (24 h)
    stockfish_path: str = "/usr/games/stockfish"
    stockfish_depth: int = 15
    youtube_api_key: str = ""

    # Embeddings (RAG) — voir docs/BENCHMARK_EMBEDDINGS.md
    embedding_model: str = "intfloat/multilingual-e5-small"
    embedding_query_prefix: str = "query: "  # préfixes attendus par les modèles e5 ("" pour Qwen3)
    embedding_passage_prefix: str = "passage: "
    rag_max_passages: int = 2  # passages Wikichess transmis au LLM
    rag_min_score: float = 0.80  # similarité minimale pour retenir un passage trouvé par vecteur

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
