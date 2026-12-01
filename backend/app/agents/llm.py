"""
Shared LLM for the Self+Web RAG agent.

All LLM calls are routed through the Portkey gateway (base URL and headers).
The real OpenAI key is never used — a dummy value satisfies the library
requirement because Portkey authenticates via ``x-portkey-api-key`` headers.

Mirrors ``self_rag_web.ipynb``: a single ``ChatOpenAI`` instance used by every
agent node, with structured-output (Pydantic) helpers for the decision/grading
agents that must emit machine-readable JSON.
"""
from typing import Optional

from langchain_openai import ChatOpenAI
from portkey_ai import createHeaders, PORTKEY_GATEWAY_URL

from app.config import settings


def portkey_headers(
    user_id: Optional[str] = None, thread_id: Optional[str] = None
) -> dict:
    """Build Portkey request headers, optionally with user/thread metadata.

    Returns None-safe defaults when no metadata is provided.
    """
    metadata: dict = {}
    if user_id is not None:
        metadata["user_id"] = user_id
    if thread_id is not None:
        metadata["thread_id"] = thread_id
    kwargs: dict = {
        "api_key": settings.PORTKEY_API_KEY or "",
        "metadata": metadata or None,
    }
    if settings.PORTKEY_VIRTUAL_KEY:
        kwargs["virtual_key"] = settings.PORTKEY_VIRTUAL_KEY
    elif settings.PORTKEY_CONFIG:
        kwargs["config"] = settings.PORTKEY_CONFIG
    else:
        kwargs["provider"] = "openai"
    return createHeaders(**kwargs)


# Shared LLM instance — all calls route through the Portkey gateway.
# ``api_key`` is a dummy value; Portkey authenticates via x-portkey-api-key.
llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0,
    base_url=PORTKEY_GATEWAY_URL,
    default_headers=portkey_headers(),
    api_key="portkey-dummy",
    timeout=30,
    max_retries=2,
)


def structured_llm(schema):
    """Return the LLM bound to a Pydantic schema for structured (JSON) output.

    Usage::

        decision: RetrieveDecision = structured_llm(RetrieveDecision).invoke(...)

    No ``.content`` accessor is needed — structured output returns the model
    instance directly (see notebook comment "# IMPORTANT: no .content").
    """
    return llm.with_structured_output(schema)
