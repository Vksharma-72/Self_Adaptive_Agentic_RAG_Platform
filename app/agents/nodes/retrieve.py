"""Retrieve agent.

Mirrors ``self_rag_web.ipynb`` cell 9.

Retrieves up to ``k`` chunks from the FAISS vector store for the question.
"""
from app.agents.services.vector_store import get_retriever
from app.agents.state import SelfRAGState


def retrieve(state: SelfRAGState):
    retriever = get_retriever()
    docs = retriever.invoke(state["question"])
    return {"docs": docs}
