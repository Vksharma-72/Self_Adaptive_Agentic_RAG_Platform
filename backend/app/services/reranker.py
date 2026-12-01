"""FlashRank reranker service.

Loads the FlashRank Ranker once as a module-level singleton and provides
``rerank()`` to re-order retrieved documents by cross-encoder relevance.
"""
from typing import List

from flashrank import Ranker, RerankRequest
from langchain_core.documents import Document

from app.config import settings

_ranking_model = "ms-marco-MiniLM-L-12-v2"
_ranker: Ranker | None = None


def _get_ranker() -> Ranker:
    """Return the module-level Ranker singleton (lazy init)."""
    global _ranker
    if _ranker is None:
        _ranker = Ranker(
            model_name=_ranking_model,
            cache_dir=settings.FLASHRANK_CACHE_DIR,
        )
    return _ranker


def rerank(query: str, docs: List[Document], top_n: int = 4) -> List[Document]:
    """Re-rank documents by relevance to the query.

    Returns at most ``top_n`` documents, sorted by descending score. The
    rerank score is stored in each document's metadata under ``rerank_score``.
    Returns an empty list when ``docs`` is empty.
    """
    if not docs:
        return []

    ranker = _get_ranker()
    passages = [
        {"text": doc.page_content, "id": str(i)}
        for i, doc in enumerate(docs)
    ]
    request = RerankRequest(query=query, passages=passages)
    results = ranker.rerank(request)

    reranked: List[Document] = []
    for result in results[:top_n]:
        idx = int(result["id"])
        doc = docs[idx]
        doc.metadata["rerank_score"] = float(result["score"])
        reranked.append(doc)

    return reranked
