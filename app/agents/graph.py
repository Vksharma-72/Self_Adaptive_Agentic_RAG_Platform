"""
Self+Web RAG LangGraph.

Complete architecture mirroring ``self_rag_web.ipynb`` with multiple LangGraph
agents:

    START → decide_retrieval
    decide_retrieval → generate_direct   (need_retrieval=False)  → END
    decide_retrieval → retrieve          (need_retrieval=True)
    retrieve → is_relevant
    is_relevant → generate_from_context  (relevant docs found)  → END
    is_relevant → rewrite_query          (no relevant docs)
    rewrite_query → web_search → is_relevant   (🔁 loop back to re-grade web docs)
    generate_from_context → END

Nodes (agents):
  1. decide_retrieval   — should external docs be consulted?
  2. generate_direct    — answer from general knowledge (no retrieval)
  3. retrieve           — FAISS vector-store retrieval
  4. is_relevant        — per-document relevance grading
  5. generate_from_context — RAG answer from relevant context only
  6. rewrite_query      — question → web-search keywords
  7. web_search         — Tavily web search

Exports:
  self_web_rag_agent   — compiled StateGraph (no checkpointer; stateless per the notebook)
  SelfRAGState         — graph state TypedDict
"""
from typing import Literal

from langgraph.graph import StateGraph, START, END

from app.agents.state import SelfRAGState
from app.agents.nodes.decide_retrieval import decide_retrieval
from app.agents.nodes.generate_direct import generate_direct
from app.agents.nodes.retrieve import retrieve
from app.agents.nodes.is_relevant import is_relevant
from app.agents.nodes.generate_from_context import generate_from_context
from app.agents.nodes.rewrite_query import rewrite_query_node
from app.agents.nodes.web_search import web_search_node

# ---------------------------------------------------------------------------
# 1. Initialize the State Graph
# ---------------------------------------------------------------------------
workflow = StateGraph(SelfRAGState)

# ---------------------------------------------------------------------------
# 2. Register all agents (nodes)
# ---------------------------------------------------------------------------
workflow.add_node("decide_retrieval", decide_retrieval)
workflow.add_node("generate_direct", generate_direct)
workflow.add_node("retrieve", retrieve)
workflow.add_node("is_relevant", is_relevant)
workflow.add_node("generate_from_context", generate_from_context)
workflow.add_node("rewrite_query", rewrite_query_node)
workflow.add_node("web_search", web_search_node)

# ---------------------------------------------------------------------------
# 3. Entry point
# ---------------------------------------------------------------------------
workflow.set_entry_point("decide_retrieval")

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
    """After is_relevant: generate from context or fall back to web search."""
    if state.get("relevant_docs") and len(state["relevant_docs"]) > 0:
        return "generate_from_context"
    return "rewrite_query"


# ---------------------------------------------------------------------------
# 5. Edges
# ---------------------------------------------------------------------------
workflow.add_conditional_edges(
    "decide_retrieval",
    route_after_decide,
    {
        "generate_direct": "generate_direct",
        "retrieve": "retrieve",
    },
)

workflow.add_edge("generate_direct", END)

# vector retrieval → relevance grading
workflow.add_edge("retrieve", "is_relevant")

# relevance router
workflow.add_conditional_edges(
    "is_relevant",
    route_after_relevance,
    {
        "generate_from_context": "generate_from_context",
        "rewrite_query": "rewrite_query",
    },
)

# web fallback path (circles back to is_relevant to re-grade web docs)
workflow.add_edge("rewrite_query", "web_search")
workflow.add_edge("web_search", "is_relevant")  # 🔁 loop back

# final
workflow.add_edge("generate_from_context", END)

# ---------------------------------------------------------------------------
# 6. Compile the agent
# ---------------------------------------------------------------------------
# Stateless compile to match the notebook (no MemorySaver / checkpointer).
self_web_rag_agent = workflow.compile()

# Backwards-compatible alias used by routes_chat.py and main.py
rag_agent = self_web_rag_agent
