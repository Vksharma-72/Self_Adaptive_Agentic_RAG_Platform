"""Generate From Context agent.

Mirrors ``self_rag_web.ipynb`` cell 11.

Answers the question using ONLY the provided context. If no relevant context
exists, returns the honest "No relevant document found." refusal.
"""
from app.agents.llm import llm
from app.agents.prompts import rag_generation_prompt
from app.agents.state import SelfRAGState


def generate_from_context(state: SelfRAGState):
    context = "\n\n---\n\n".join(
        [d.page_content for d in state.get("relevant_docs", [])]
    ).strip()

    if not context:
        return {"answer": "No relevant document found.", "context": ""}

    out = llm.invoke(
        rag_generation_prompt.format_messages(
            question=state["question"],
            context=context,
        )
    )
    return {"answer": out.content, "context": context}
