"""
Self+Web RAG backend entry point.

Registers the API routers (chat, documents, health, history), configures CORS
and observability. All secrets are read exclusively through app/config.py —
never hardcoded.
"""
import os
import sys

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import routes_chat, routes_documents, routes_health, routes_history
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
# ---------------------------------------------------------------------------
import logfire  # noqa: E402  # keep the import so Portkey can patch the
# global state if needed; the actual instrumentation is a no-op when the
# token is absent (setup_app already enforced that).

# ---------------------------------------------------------------------------
# API routers
# ---------------------------------------------------------------------------
app.include_router(routes_chat.router)                 # POST /query
app.include_router(routes_documents.router)            # POST/GET /documents, DELETE /documents/{id}
app.include_router(routes_health.router)               # GET /health
app.include_router(routes_history.router)              # GET/POST/DELETE /conversations{...}


@app.get("/")
def home():
    return {"message": "Self+Web RAG Agent API is live. POST /query to ask a question."}
