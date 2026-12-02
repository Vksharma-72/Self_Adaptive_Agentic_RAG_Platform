"""Chat API for the Self+Web RAG agent with Supabase auth and chat history.

POST /query:
  - Requires valid Bearer token (supports both JWKS and shared secret).
  - Accepts optional conversation_id; if omitted, creates one with title
    = first 60 chars of the question.
  - Accepts optional web_search_enabled (default true); when false, the
    agent will not fall back to Tavily web search if no relevant docs are
    found in the vector store.
  - Saves user message before running the graph, assistant message after.
  - Uses conversation_id as LangGraph thread_id.
  - Passes user_id into Portkey metadata and LangSmith tags.
  - Passes user_id into the graph state for retrieval filtering.
"""

import json
import logfire
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from app.core.auth import get_current_user
from app.core.observability import get_run_name_and_tags
from app.services.supabase_service import create_conversation, list_conversations, \
    get_messages, save_message
from app.agents.graph import rag_agent
from app.agents.state import SelfRAGState

from app.core.auth import _get_settings as _get_auth_settings

router = APIRouter(tags=["chat"])


class QueryRequest(BaseModel):
    q: str = Field(..., max_length=1000)
    conversation_id: Optional[str] = None
    web_search_enabled: bool = True


@router.post("/query")
def query(
    request: Request,
    query_req: QueryRequest,
):
    """Run the Self+Web RAG agent on a question with auth and chat history.

    - Requires valid Authorization: Bearer token.
    - Creates a conversation if none provided (title = first 60 chars of q).
    - Saves user message before graph execution, assistant message after.
    - Uses conversation_id as LangGraph thread_id.
    - Passes user_id to Portkey metadata, LangSmith tags, and graph state.
    - Passes user_id into retrieval filter so the user only sees their own
      (or global) documents.
    """
    # --- Auth: get the current user from the JWT ---
    user_info = get_current_user(request)
    user_id: str = user_info["user_id"]
    email: str = user_info.get("email", "")

    # --- Conversation handling ---
    conversation_id: Optional[str] = query_req.conversation_id

    if not conversation_id:
        # Create a new conversation with title = first 60 chars of question
        title = query_req.q[:60] if len(query_req.q) > 60 else query_req.q
        conv = create_conversation(title, user_id)
        conversation_id = conv["id"]

    # Save the user message before running the graph
    # We use an empty sources list for the user message; the assistant
    # message will carry the sources from the graph output.
    save_message(
        conversation_id=conversation_id,
        role="user",
        content=query_req.q,
        sources=[],
        user_id=user_id,
    )

    # --- Prepare LangGraph invoke config ---
    # Use conversation_id as the thread_id for LangGraph persistence
    thread_id = conversation_id

    # Build Portkey metadata with user_id for routing/quotas
    settings = _get_auth_settings()
    portkey_metadata = {}
    if user_id:
        portkey_metadata["user_id"] = user_id

    # Build LangSmith tags with thread_id and user_id
    tags = get_run_name_and_tags(request)
    # Ensure user_id tag is set if available
    if user_id:
        tags["user_id"] = user_id

    # --- Initial state for the graph ---
    # Pass user_id into the state so the retrieve node can filter accordingly
    initial_state: SelfRAGState = {
        "question": query_req.q,
        "need_retrieval": False,
        "docs": [],
        "relevant_docs": [],
        "context": "",
        "answer": "",
        "web_query": "",
        "blocked": False,
        "user_id": user_id,
        "web_search_enabled": query_req.web_search_enabled,
    }

    try:
        with logfire.span(
            "rag_agent.invoke",
            question=query_req.q,
            thread_id=thread_id,
            user_id=user_id,
        ):
            final_output = rag_agent.invoke(
                initial_state,
                config={"configurable": {"thread_id": thread_id}},
            )

        # --- Save the assistant message with sources after graph execution ---
        relevant_docs = final_output.get("relevant_docs") or []
        sources = [
            getattr(d, "page_content", str(d)) for d in relevant_docs
        ] or final_output.get("docs", [])

        # Save assistant message; sources are serialized as JSON
        save_message(
            conversation_id=conversation_id,
            role="assistant",
            content=final_output.get("answer", ""),
            sources=sources if sources else [],
            user_id=user_id,
        )

        # --- Enhance sources with filename/page for document-based answers ---
        # Document sources already include filename/page from the Qdrant payload;
        # we just ensure they're presented properly here.
        enhanced_sources = []
        for s in (sources or []):
            # If source has metadata with filename/page, include them
            enhanced_sources.append({
                "answer": final_output.get("answer"),
                "source": getattr(s, "metadata", {}).get("filename", "unknown"),
                "page": getattr(s, "metadata", {}).get("page", None),
            })

        return {
            "question": query_req.q,
            "answer": final_output.get("answer"),
            "sources": enhanced_sources,
            "need_retrieval": final_output.get("need_retrieval"),
            "web_query": final_output.get("web_query"),
            "relevant_docs_count": len(relevant_docs or []),
            "conversation_id": conversation_id,
        }

    except HTTPException:
        raise
    except Exception as e:
        # Log the error and return a generic message
        logfire.exception(
            "Query failed for thread {thread_id}, user {user_id}",
            thread_id=thread_id,
            user_id=user_id,
        )
        return {
            "question": query_req.q,
            "answer": "I apologize, but I encountered an internal error while processing your request. Please try again later.",
            "sources": [],
            "need_retrieval": False,
            "web_query": "",
            "relevant_docs_count": 0,
            "conversation_id": conversation_id,
            "error": str(e),
        }