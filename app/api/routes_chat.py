"""
Simple chat API for the Self+Web RAG agent.

Single endpoint: POST /query
Accepts a question, runs the LangGraph Self+Web RAG agent, returns the answer.
No auth, no guardrails, no database, no Logfire.
"""
from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional

from app.agents.graph import rag_agent
from app.agents.state import SelfRAGState

router = APIRouter(tags=["chat"])


class QueryRequest(BaseModel):
    q: str
    thread_id: Optional[str] = "default_user"


@router.post("/query")
def query(request: QueryRequest):
    """Run the Self+Web RAG agent on a question."""
    initial_state: SelfRAGState = {
        "question": request.q,
        "need_retrieval": False,
        "docs": [],
        "relevant_docs": [],
        "context": "",
        "answer": "",
        "web_query": "",
    }

    try:
        final_output = rag_agent.invoke(initial_state)

        relevant_docs = final_output.get("relevant_docs") or []
        sources = [
            getattr(d, "page_content", str(d)) for d in relevant_docs
        ] or final_output.get("docs", [])

        return {
            "question": request.q,
            "answer": final_output.get("answer"),
            "sources": sources,
            "need_retrieval": final_output.get("need_retrieval"),
            "web_query": final_output.get("web_query"),
            "relevant_docs_count": len(relevant_docs),
        }
    except Exception as e:
        return {
            "question": request.q,
            "answer": "I apologize, but I encountered an internal error while processing your request. Please try again later.",
            "error": str(e),
            "sources": [],
        }
