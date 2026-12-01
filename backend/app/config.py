"""
Application configuration using pydantic-settings.
All secrets are read from environment variables (.env) — never hardcoded.
"""
from dotenv import load_dotenv

load_dotenv()

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Web search (Tavily)
    TAVILY_API_KEY: str | None = None

    # Google AI Studio (Gemini embeddings)
    GOOGLE_API_KEY: str | None = None

    # Qdrant Cloud (vector store)
    QDRANT_URL: str | None = None
    QDRANT_API_KEY: str | None = None
    QDRANT_COLLECTION: str = "docs"

    # Portkey LLM gateway
    PORTKEY_API_KEY: str | None = None
    PORTKEY_VIRTUAL_KEY: str | None = None
    PORTKEY_CONFIG: str | None = None

    # LangSmith tracing
    LANGSMITH_API_KEY: str | None = None
    LANGSMITH_PROJECT: str | None = None
    LANGSMITH_ENDPOINT: str | None = None
    LANGSMITH_TRACING: str | None = None

    # Logfire monitoring
    LOGFIRE_TOKEN: str | None = None

    # Supabase Auth + Postgres
    SUPABASE_URL: str | None = None
    SUPABASE_ANON_KEY: str | None = None
    SUPABASE_SERVICE_ROLE_KEY: str | None = None
    SUPABASE_JWT_SECRET: str | None = None
    SUPABASE_JWKS_URL: str | None = None

    # CORS
    ALLOWED_ORIGINS: str = "http://localhost:5173"

    # Embeddings (Gemini)
    EMBEDDING_MODEL: str = "gemini-embedding-001"
    EMBEDDING_DIM: int = 768

    # Reranker (FlashRank)
    FLASHRANK_CACHE_DIR: str = "/tmp/flashrank"

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Document upload limits
    MAX_UPLOAD_MB: int = 5
    MAX_PAGES: int = 50
    MAX_DOCS_PER_USER: int = 5

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()