"""Rewrite Query agent.

Mirrors ``self_rag_web.ipynb`` cell 12.

Rewrites the user question into a short keyword-based web-search query.
Returns ``web_query`` into the graph state.
"""
from pydantic import BaseModel, Field

from app.agents.llm import llm
from app.agents.prompts import rewrite_prompt
from app.agents.state import SelfRAGState


class WebQuery(BaseModel):
    query: str = Field(..., description="Web search query (keywords only).")


# Prompt piped into structured-output LLM, exactly as in the notebook:
# rewrite_chain = rewrite_prompt | llm.with_structured_output(WebQuery)
_rewrite_chain = rewrite_prompt | llm.with_structured_output(WebQuery)


def rewrite_query_node(state: SelfRAGState):
    out: WebQuery = _rewrite_chain.invoke({"question": state["question"]})
    return {"web_query": out.query}
