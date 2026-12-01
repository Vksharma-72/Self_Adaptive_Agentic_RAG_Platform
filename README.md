# Self+Web RAG Agent

A simplified RAG (Retrieval-Augmented Generation) agent built with **LangGraph**, **LangChain**, **OpenAI**, **FAISS**, and **Tavily web search**.

## Architecture

The agent follows the **Self+Web RAG** pattern from `self_rag_web.ipynb`:

```
START → decide_retrieval
  ├─ need_retrieval=False → generate_direct → END   (general knowledge)
  └─ need_retrieval=True → retrieve → is_relevant
        ├─ relevant docs found → generate_from_context → END
        └─ no relevant docs → rewrite_query → web_search → is_relevant (🔁 loop)
              → generate_from_context → END
```

### 7 LangGraph Agents

| Agent | Purpose |
|-------|---------|
| `decide_retrieval` | LLM decides if external documents are needed |
| `generate_direct` | Answers from general knowledge (no retrieval) |
| `retrieve` | FAISS vector-store retrieval from your PDF |
| `is_relevant` | Per-document relevance grading |
| `generate_from_context` | RAG answer using only relevant context |
| `rewrite_query` | Rewrites question as web-search keywords |
| `web_search` | Tavily web search fallback |

## Project Structure

```
app/
  agents/
    graph.py          # LangGraph StateGraph (7 agents)
    llm.py            # Shared ChatOpenAI (gpt-4o-mini)
    prompts.py        # All agent prompts
    state.py          # SelfRAGState TypedDict
    nodes/            # 7 agent node implementations
    services/
      vector_store.py # FAISS (k=4, text-embedding-3-large)
      web_search_service.py  # Tavily web search
  api/
    routes_chat.py    # POST /query endpoint
  config.py           # Minimal settings
  main.py             # FastAPI app
frontend/
  streamlit_app.py    # Simple chat UI
.env                  # OPENAI_API_KEY, TAVILY_API_KEY
requirements.txt      # Minimal dependencies
self_rag_web.ipynb    # Reference notebook architecture
```

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Set your API keys in .env
#    OPENAI_API_KEY=sk-...
#    TAVILY_API_KEY=tvly-dev-...

# 3. Start everything
./start.sh

# Or start separately:
# Backend:  uvicorn app.main:app --port 8000
# Frontend: streamlit run frontend/streamlit_app.py --server.port 8501
```

## API

**POST /query**

```json
{
  "q": "Your question here",
  "thread_id": "optional_user_id"
}
```

Returns the answer, sources, and agent metadata (`need_retrieval`, `web_query`, `relevant_docs_count`).

## What Was Removed

- ❌ Logfire monitoring (all imports and spans)
- ❌ NeMo Guardrails
- ❌ Portkey LLM Gateway
- ❌ Qdrant Cloud vector database (replaced with local FAISS)
- ❌ Authentication / JWT / users
- ❌ SQLAlchemy database (platform.db)
- ❌ React frontend (replaced with Streamlit)
- ❌ Document ingestion pipeline
- ❌ RAGAS evaluation suite
- ❌ Gemini embeddings (replaced with OpenAI text-embedding-3-large)

## What's Kept

- ✅ Self+Web RAG LangGraph agent (7 agents)
- ✅ FAISS vector store with PDF source
- ✅ Tavily web search fallback
- ✅ FastAPI backend
- ✅ Streamlit frontend
- ✅ OpenAI gpt-4o-mini LLM
- ✅ OpenAI text-embedding-3-large embeddings
