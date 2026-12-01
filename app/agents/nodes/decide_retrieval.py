"""Decide Retrieval agent.

Mirrors ``self_rag_web.ipynb`` cell 7.

The LLM decides whether external documents are needed to answer the question
reliably. Returns ``need_retrieval`` (bool) into the graph state.
"""
from pydantic import BaseModel, Field

from app.agents.llm import structured_llm
from app.agents.prompts import decide_retrieval_prompt
from app.agents.state import SelfRAGState


class RetrieveDecision(BaseModel):
    should_retrieve: bool = Field(
        ...,
        description="True if external documents are needed to answer reliably, else False.",
    )


def decide_retrieval(state: SelfRAGState):
    decision: RetrieveDecision = structured_llm(RetrieveDecision).invoke(
        decide_retrieval_prompt.format_messages(question=state["question"])
    )
    return {"need_retrieval": decision.should_retrieve}
