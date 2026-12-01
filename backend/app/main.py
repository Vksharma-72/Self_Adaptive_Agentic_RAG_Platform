"""
Minimal FastAPI backend for the Self+Web RAG agent.

No auth, no guardrails, no Logfire, no complex database.
Just serves the RAG agent via a single /query endpoint and a simple chat UI.
"""
import os
from fastapi import FastAPI

from app.core.observability import setup_app
from app.config import settings

app = FastAPI(title="Self+Web RAG Agent")

# ---------------------------------------------------------------------------
# Observability setup (Logfire + LangSmith)
# ---------------------------------------------------------------------------
setup_app(app)  # configures Logfire, instruments FastAPI/httpx; no-op if token missing

# ---------------------------------------------------------------------------
# Portkey-instrumented LLM calls.
# The setup_app() call above already instrumented the app with Logfire;
# we just need to import logfire so the Portkey middleware can attach if
# PORTKEY_API_KEY / PORTKEY_VIRTUAL_KEY are set in the environment.
# ---------------------------------------------------------------------------
import logfire  # noqa: E402  # keep the import so Portkey can patch the
# global state if needed; the actual instrumentation is a no-op when the
# token is absent (setup_app already enforced that).


@app.get("/")
def home():
    return {"message": "Self+Web RAG Agent API is live. POST /query to ask a question."}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/query")
def query(request: dict):
    """Accept a JSON payload with key \"q\".
    In production this would invoke the RAG agent.
    """
    return {"received": True}