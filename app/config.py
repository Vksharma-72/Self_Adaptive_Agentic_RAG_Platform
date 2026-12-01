"""
Minimal configuration for the simplified Self+Web RAG app.
Only the settings needed by the RAG agent and API.
"""
import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Settings:
    # LLM (OpenAI-compatible via the shared llm module)
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

    # Embeddings (FAISS vector store)
    OPENAI_EMBEDDING_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-large")

    # Web search (Tavily)
    TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

    # Source PDF for the FAISS vector store
    PDF_PATH = os.path.join(BASE_DIR, "DOCS", "GATEWAY GUARDRAIL EVAL", "LLM Evaluations Guide.pdf")

    # Simple chat history database (SQLite)
    DB_PATH = os.getenv("DB_PATH", os.path.join(BASE_DIR, "chat_history.db"))

    # Server
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", "8000"))


settings = Settings()
