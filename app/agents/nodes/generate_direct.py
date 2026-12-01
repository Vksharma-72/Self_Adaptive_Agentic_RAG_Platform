"""Generate Direct agent.

Mirrors ``self_rag_web.ipynb`` cell 8.

Used when retrieval is NOT needed. Answers using only general knowledge, and
honestly declines when the answer requires specific sources.
"""
from app.agents.llm import llm
from app.agents.prompts import direct_generation_prompt
from app.agents.state import SelfRAGState


def generate_direct(state: SelfRAGState):
    out = llm.invoke(
        direct_generation_prompt.format_messages(question=state["question"])
    )
    return {"answer": out.content}
