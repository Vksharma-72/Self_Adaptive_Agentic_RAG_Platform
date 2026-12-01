"""Qdrant vector store for the Self+Web RAG agent.

Connects to the existing Qdrant Cloud collection and exposes a retriever
that fetches 15 candidates (a reranker will narrow them in Phase 3).

If Qdrant is unreachable, returns a retriever that yields an empty list so
the agent falls back to web search instead of crashing.
"""
import logging
from typing import List

from langchain_core.documents import Document
from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient

from app.config import settings
from app.services.embeddings import get_embeddings

logger = logging.getLogger(__name__)


class _EmptyRetriever:
    """Fallback retriever that returns no documents (Qdrant unavailable)."""

    def invoke(self, query: str) -> List[Document]:
        return []


def get_retriever(k: int = 15):
    """Return a Qdrant retriever that fetches k candidates.

    If Qdrant is unreachable at construction or query time, returns empty
    results so the agent falls back to web search instead of crashing.
    """
    try:
        client = QdrantClient(
            url=settings.QDRANT_URL,
            api_key=settings.QDRANT_API_KEY,
            check_compatibility=False,
        )
        embeddings = get_embeddings()
        store = QdrantVectorStore(
            client=client,
            collection_name=settings.QDRANT_COLLECTION,
            embedding=embeddings,
        )
        retriever = store.as_retriever(search_kwargs={"k": k})
    except Exception as exc:  # noqa: BLE001
        logger.error("Qdrant unreachable: %s", exc)
        return _EmptyRetriever()

    class _SafeRetriever:
        """Wraps the Qdrant retriever to catch query-time failures."""

        def invoke(self, query: str) -> List[Document]:
            try:
                return retriever.invoke(query)
            except Exception as exc2:  # noqa: BLE001
                logger.error("Qdrant query failed: %s", exc2)
                return []

    return _SafeRetriever()
