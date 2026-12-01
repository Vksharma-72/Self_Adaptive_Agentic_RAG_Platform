"""Rerank agent (LangGraph node).

Re-ranks the documents retrieved from Qdrant using FlashRank cross-encoder
and writes the top ``top_n`` back to state as ``docs``.
"""
from typing import List

from app.agents.state import SelfRAGState
from app.services.reranker import rerank

TOP_N = 4


def rerank_node(state: SelfRAGState):
    """Re-rank retrieved docs and keep the top N."""
    docs: List = state.get("docs", [])
    reranked = rerank(state["question"], docs, top_n=TOP_N)
    return {"docs": reranked}
