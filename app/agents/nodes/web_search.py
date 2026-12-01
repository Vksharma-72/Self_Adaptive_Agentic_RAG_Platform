"""Web Search agent.

Mirrors ``self_rag_web.ipynb`` cell 12.

Runs Tavily web search using the rewritten query (or falls back to the raw
question) and returns the results as LangChain Documents into ``docs``.
"""
from app.agents.services.web_search_service import web_search
from app.agents.state import SelfRAGState


def web_search_node(state: SelfRAGState):
    q = state.get("web_query") or state["question"]
    docs = web_search(q)
    return {"docs": docs}
