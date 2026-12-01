"""Tests for the FlashRank reranker service."""
from langchain_core.documents import Document

from app.services.reranker import rerank


def test_rerank_returns_at_most_top_n():
    """rerank() returns at most top_n documents."""
    docs = [
        Document(page_content="The capital of Japan is Tokyo.", metadata={}),
        Document(page_content="Python is a programming language.", metadata={}),
        Document(page_content="Apples are red fruit.", metadata={}),
        Document(page_content="The ocean is blue.", metadata={}),
        Document(page_content="Cars have four wheels.", metadata={}),
    ]
    result = rerank("What is the capital of Japan?", docs, top_n=4)
    assert len(result) <= 4


def test_rerank_orders_relevant_above_irrelevant():
    """A clearly relevant passage ranks above a clearly irrelevant one."""
    relevant = Document(
        page_content="The capital of Japan is Tokyo.",
        metadata={},
    )
    irrelevant = Document(
        page_content="The speed of light is 299792458 meters per second.",
        metadata={},
    )
    result = rerank(
        "What is the capital of Japan?",
        [irrelevant, relevant],
        top_n=2,
    )
    assert len(result) == 2
    assert result[0].page_content == "The capital of Japan is Tokyo."
    assert "rerank_score" in result[0].metadata
    assert "rerank_score" in result[1].metadata


def test_rerank_empty_returns_empty():
    """rerank() with empty docs returns an empty list."""
    result = rerank("any query", [], top_n=4)
    assert result == []
