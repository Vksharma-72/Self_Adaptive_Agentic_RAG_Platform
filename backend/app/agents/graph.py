"""
Self+Web RAG LangGraph with input/output guardrails and observability.

Graph flow:
    START → guard_input → (blocked? YES: END : NO → decide_retrieval)
    decide_retrieval → retrieve → rerank → is_relevant → (generate_from_context
      | rewrite_query) → guard_output → END
    web_search → is_relevant → (generate_from_context | rewrite_query) → guard_output → END

Nodes (with Logfire spans):
  1. guard_input   — checks question against safety policies
  2. decide_retrieval — should external docs be consulted?
  3. retrieve           — Qdrant vector-store retrieval (15 candidates)
  4. rerank             — FlashRank cross-encoder reranking (top 4)
  5. is_relevant        — per-document relevance grading
  6. generate_from_context — RAG answer from relevant context only
  7. rewrite_query      — question → web-search keywords
  8. web_search         — Tavily web search
  9. guard_output   — checks generated answer against safety policies
"""
from typing import Literal

from langgraph.graph import StateGraph, START, END

from app.agents.state import SelfRAGState
from app.agents.nodes.decide_retrieval import decide_retrieval
from app.agents.nodes.generate_direct import generate_direct
from app.agents.nodes.guard_input import guard_input
from app.agents.nodes.retrieve import retrieve
from app.agents.nodes.rerank import rerank_node
from app.agents.nodes.is_relevant import is_relevant
from app.agents.nodes.generate_from_context import generate_from_context
from app.agents.nodes.guard_output import guard_output
from app.agents.nodes.rewrite_query import rewrite_query_node
from app.agents.nodes.web_search import web_search_node

# ---------------------------------------------------------------------------
# 1. Initialize the State Graph
# ---------------------------------------------------------------------------
workflow = StateGraph(SelfRAGState)

# ---------------------------------------------------------------------------
# 2. Register all agents (nodes) with Logfire instrumentation
# ---------------------------------------------------------------------------
from app.core.observability import instrument_node

_guard_input = instrument_node(guard_input)
_decide_retrieval = instrument_node(decide_retrieval)
_generate_direct = instrument_node(generate_direct)
_retrieve = instrument_node(retrieve)
_rerank = instrument_node(rerank_node)
_is_relevant = instrument_node(is_relevant)
_generate_from_context = instrument_node(generate_from_context)
_rewrite_query = instrument_node(rewrite_query_node)
_web_search = instrument_node(web_search_node)
_guard_output = instrument_node(guard_output)

workflow.add_node("guard_input", _guard_input)
workflow.add_node("decide_retrieval", _decide_retrieval)
workflow.add_node("generate_direct", _generate_direct)
workflow.add_node("retrieve", _retrieve)
workflow.add_node("rerank", _rerank)
workflow.add_node("is_relevant", _is_relevant)
workflow.add_node("generate_from_context", _generate_from_context)
workflow.add_node("rewrite_query", _rewrite_query)
workflow.add_node("web_search", _web_search)
workflow.add_node("guard_output", _guard_output)

# ---------------------------------------------------------------------------
# 3. Entry point
# ---------------------------------------------------------------------------
# The graph always starts with guard_input, which checks the question
# before any processing proceeds.
workflow.set_entry_point("guard_input")

# ---------------------------------------------------------------------------
# 4. Routing functions
# ---------------------------------------------------------------------------
def route_after_decide(state: SelfRAGState) -> Literal["generate_direct", "retrieve"]:
    """After decide_retrieval: direct answer or vector retrieval."""
    if state["need_retrieval"]:
        return "retrieve"
    return "generate_direct"


def route_after_relevance(
    state: SelfRAGState,
) -> Literal["generate_from_context", "rewrite_query"]:
    """After is_relevant: generate from context or fall back to web search.

    If web_search_enabled is False and no relevant docs were found, go
    directly to generate_from_context (which will honestly report no
    relevant document found) instead of falling back to web search.
    """
    if state.get("relevant_docs") and len(state["relevant_docs"]) > 0:
        return "generate_from_context"
    if not state.get("web_search_enabled", True):
        return "generate_from_context"
    return "rewrite_query"


# ---------------------------------------------------------------------------
# 5. Edges
# ---------------------------------------------------------------------------
# Entry: always starts with guard_input
workflow.add_conditional_edges(
    "guard_input",
    lambda state: "END" if state.get("blocked", False) else "decide_retrieval",
    {"END": END, "decide_retrieval": "decide_retrieval"},
)

# decide_retrieval → generate_direct or retrieve
workflow.add_conditional_edges(
    "decide_retrieval",
    route_after_decide,
    {"generate_direct": "generate_direct", "retrieve": "retrieve"},
)

# generate_direct → guard_output → END (handled below)
workflow.add_edge("generate_direct", "guard_output")
workflow.add_edge("retrieve", "rerank")
workflow.add_edge("rerank", "is_relevant")

# relevance router
workflow.add_conditional_edges(
    "is_relevant",
    route_after_relevance,
    {"generate_from_context": "generate_from_context", "rewrite_query": "rewrite_query"},
)

# web fallback path (circles back to is_relevant to re-grade web docs)
workflow.add_edge("rewrite_query", "web_search")
workflow.add_edge("web_search", "is_relevant")

# After generate_from_context, go to guard_output
workflow.add_edge("generate_from_context", "guard_output")

# After rewrite_query, go to guard_output
workflow.add_edge("rewrite_query", "guard_output")

# After web_search, go to guard_output
workflow.add_edge("web_search", "guard_output")

# final: guard_output → END
workflow.add_edge("guard_output", END)

# ---------------------------------------------------------------------------
# 6. Compile the agent
# ---------------------------------------------------------------------------
# Stateless compile to match the notebook (no MemorySaver / checkpointer).
self_web_rag_agent = workflow.compile()

# Backwards-compatible alias used by routes_chat.py and main.py
rag_agent = self_web_rag_agent
