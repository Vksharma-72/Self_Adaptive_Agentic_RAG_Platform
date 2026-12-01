"""
Minimal FastAPI backend for the Self+Web RAG agent.

No auth, no guardrails, no Logfire, no complex database.
Just serves the RAG agent via a single /query endpoint and a simple chat UI.
"""
import os
import sys

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.observability import setup_app
from app.config import settings

# --- Startup check: log missing required env vars (no values) ---
_required_env = [
    "QDRANT_URL",
    "QDRANT_API_KEY",
    "GOOGLE_API_KEY",
    "PORTKEY_API_KEY",
    "PORTKEY_VIRTUAL_KEY",
    "LANGSMITH_API_KEY",
    "LANGSMITH_PROJECT",
    "SUPABASE_URL",
    "SUPABASE_SERVICE_ROLE_KEY",
]
_missing = [k for k in _required_env if not getattr(settings, k, None) or getattr(settings, k, None) == ""]
if _missing:
    print(
        f"[startup] WARNING: The following required environment variables are missing: "
        f"{', '.join(_missing)}",
        file=sys.stderr,
    )

app = FastAPI(title="Self+Web RAG Agent")

# ---------------------------------------------------------------------------
# CORS: read allowed origins from config, never "*" in production.
# ---------------------------------------------------------------------------
allowed_origins = os.getenv("ALLOWED_ORIGINS", "").split(",")
allowed_origins = [o.strip() for o in allowed_origins if o.strip()]

if allowed_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
else:
    # Development fallback: allow local origins only
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# ---------------------------------------------------------------------------
# Observability setup (Logfire + Lang-Smith)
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