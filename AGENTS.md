# AGENTS.md — Self+Web RAG Platform (Production Rewrite)

## Project goal
Self+Web RAG platform: React (Vite) frontend, FastAPI backend, LangGraph agent.
The agent decides whether to answer from general knowledge, retrieve from a
vector store, or fall back to web search.

## Target stack
- Frontend: React (Vite) on Vercel
- Backend: FastAPI in Docker on Render / Hugging Face Spaces
- LLM calls: via Portkey gateway to OpenAI gpt-4o-mini
- Embeddings: Gemini `gemini-embedding-001`
- Vector store: Qdrant Cloud
- Reranker: FlashRank
- Web search: Tavily
- Safety: NeMo Guardrails (input/output)
- Users + chat history: Supabase Auth + Postgres
- LLM traces: LangSmith
- API monitoring: Logfire

## Target folder structure
backend/app/{main.py, config.py, core/, api/, agents/{graph.py,state.py,prompts.py,llm.py,nodes/}, services/, guardrails/}
backend/scripts/ingest.py
backend/DOCS/
backend/requirements.txt
backend/Dockerfile
backend/.env.example
frontend/ (Vite React)
supabase/schema.sql
.github/workflows/

## Coding rules
- Python 3.11
- Type hints on all public functions
- Async where the framework supports it
- All secrets read through `app/config.py` (pydantic-settings); never hardcode keys
- Small, focused modules
- One node per file
- Short docstrings
- No unnecessary comments

## Working rules
- Implement only the phase I ask for; do not implement features ahead of schedule
- Before using any library, check the installed version and its current docs/API
- Run the code or tests yourself and fix errors
- At the end of each phase, list files changed and how to test

## Current phase
Phase 8 — React frontend with Supabase auth and chat history (guardrails + observability from Phases 5-6, auth from Phase 7). No further features implemented yet.
