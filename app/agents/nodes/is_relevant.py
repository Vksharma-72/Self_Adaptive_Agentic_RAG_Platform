"""Is Relevant agent (document relevance grader).

Mirrors ``self_rag_web.ipynb`` cell 10.

Grades every retrieved document for relevance to the question. Documents that
pass are collected into ``relevant_docs``.
"""
from typing import List

from pydantic import BaseModel, Field

from langchain_core.documents import Document

from app.agents.llm import structured_llm
from app.agents.prompts import is_relevant_prompt
from app.agents.state import SelfRAGState


class RelevanceDecision(BaseModel):
    is_relevant: bool = Field(
        ...,
        description="True if the document helps answer the question, else False.",
    )


def is_relevant(state: SelfRAGState):
    relevant_docs: List[Document] = []
    for doc in state["docs"]:
        decision: RelevanceDecision = structured_llm(RelevanceDecision).invoke(
            is_relevant_prompt.format_messages(
                question=state["question"],
                document=doc.page_content,
            )
        )
        if decision.is_relevant:
            relevant_docs.append(doc)

    return {"relevant_docs": relevant_docs}
