"""
Shared LLM for the Self+Web RAG agent.

Mirrors ``self_rag_web.ipynb``: a single ``ChatOpenAI`` instance used by every
agent node, with structured-output (Pydantic) helpers for the decision/grading
agents that must emit machine-readable JSON.
"""
import os
from dotenv import load_dotenv

load_dotenv()

from langchain_openai import ChatOpenAI  # noqa: E402

# gpt-4o-mini, temperature=0 — identical to the notebook
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)


def structured_llm(schema):
    """Return the LLM bound to a Pydantic schema for structured (JSON) output.

    Usage::

        decision: RetrieveDecision = structured_llm(RetrieveDecision).invoke(...)

    No ``.content`` accessor is needed — structured output returns the model
    instance directly (see notebook comment "# IMPORTANT: no .content").
    """
    return llm.with_structured_output(schema)
