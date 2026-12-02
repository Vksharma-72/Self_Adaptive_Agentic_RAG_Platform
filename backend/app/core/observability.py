"""Observability setup for the Self+Web RAG backend.

Configures Logfire and LangSmith tracing. Designed to be no-op when
environment variables are not set, so local development works without a
token.
"""
import os
from typing import Any, Dict, Optional

from fastapi import FastAPI
import logfire
from langsmith import traceable


def _get_settings() -> Dict[str, Optional[str]]:
    """Read tracing settings from the app config."""
    from app.config import Settings
    s = Settings()
    return {
        "logfire_token": s.LOGFIRE_TOKEN,
        "langsmith_api_key": s.LANGSMITH_API_KEY,
        "langsmith_project": s.LANGSMITH_PROJECT or "self-rag",
        "service_name": "rag-backend",
    }


def _ensure_env_from_settings() -> None:
    """At startup, copy settings into os.environ so LangGraph/etc can see them."""
    settings = _get_settings()
    if settings["langsmith_api_key"]:
        os.environ.setdefault("LANGSMITH_API_KEY", settings["langsmith_api_key"])
    if settings["logfire_token"]:
        os.environ.setdefault("LOGFIRE_TOKEN", settings["logfire_token"])
    os.environ.setdefault("LANGSMITH_PROJECT", settings["langsmith_project"])
    os.environ.setdefault("OTEL_SERVICE_NAME", settings["service_name"])


def setup_app(app: FastAPI) -> None:
    """Configure Logfire and LangSmith for the FastAPI app.

    - Configures Logfire with the service name and token from config.
    - Instruments FastAPI and httpx.
    - Does nothing (no crash) if LOGFIRE_TOKEN is empty.
    - Ensures LangSmith env vars are available at runtime.
    """
    _ensure_env_from_settings()

    if not os.getenv("LOGFIRE_TOKEN"):
        # No token → no Logfire exports, but the app still starts.
        return

    logfire.configure(
        service_name=os.getenv("OTEL_SERVICE_NAME", "rag-backend"),
        token=os.getenv("LOGFIRE_TOKEN"),
    )
    logfire.instrument_fastapi(app)
    logfire.instrument_httpx()


def get_run_name_and_tags(request) -> Dict[str, Any]:
    """Return a run name and tags for LangSmith tracing.

    Uses request state to attach thread_id and/or user_id when available.
    """
    thread_id = getattr(getattr(request, "state", None), "thread_id", None) or ""
    user_id = getattr(getattr(request, "state", None), "user_id", None) or ""

    tags: Dict[str, Any] = {}
    if thread_id:
        tags["thread_id"] = thread_id
    if user_id:
        tags["user_id"] = user_id

    return {"run_name": f"rag-query-{thread_id or 'unknown'}", "tags": tags}


def instrument_node(node_func):
    """Decorator that wraps a LangGraph node to record Logfire spans.

    Records:
      - node name
      - duration (ms)
      - non-sensitive fields only (e.g., doc count, blocked flag, route)
    Does NOT log full user questions, answers, emails, or API keys.

    Works with both sync and async node functions. ``_node_name`` defaults to
    the wrapped function's name so LangGraph can call the wrapper with just
    ``state``.
    """

    import asyncio
    import inspect
    import time

    _node_name = getattr(node_func, "__name__", "node")
    _is_coroutine = inspect.iscoroutinefunction(node_func)

    async def wrapper(state: dict, *, _node_name: str = _node_name, **kwargs: Any) -> dict:
        start = time.time()
        try:
            if _is_coroutine:
                result = await node_func(state, **kwargs)
            else:
                result = node_func(state, **kwargs)
            duration_ms = int((time.time() - start) * 1000)
            # Record only safe fields
            logfire.info(
                f"node={_node_name} duration_ms={duration_ms} "
                f"blocked={result.get('blocked', False)} "
                f"doc_count={len(result.get('docs', []))}",
            )
            return result
        except Exception as exc:  # noqa: BLE001
            duration_ms = int((time.time() - start) * 1000)
            logfire.error(
                f"node={_node_name} duration_ms={duration_ms} error={exc}",
            )
            raise

    return wrapper