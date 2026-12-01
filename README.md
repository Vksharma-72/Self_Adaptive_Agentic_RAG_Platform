# Self+Web RAG Agent

> A lightweight, production-ready **Self+Web RAG** agent built with LangGraph, LangChain, OpenAI, FAISS, and Tavily web search.

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)
[![LangGraph](https://img.shields.io/badge/langgraph-agents-green.svg)](https://langchain-ai.github.io/langgraph/)
[![FastAPI](https://img.shields.io/badge/fastapi-api-009688.svg)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/streamlit-UI-FF4B4B.svg)](https://streamlit.io/)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)

---

## 📖 Overview

This project implements a **Self+Web RAG** (Retrieval-Augmented Generation) agent that intelligently decides whether to:

1. **Answer from general knowledge** — when no external documents are needed.
2. **Retrieve from a local FAISS vector store** — when the answer can be found in your indexed documents.
3. **Fall back to Tavily web search** — when no relevant documents exist in the vector store.

The architecture follows the pattern from `self_rag_web.ipynb`, orchestrated as a cyclic LangGraph state machine with **7 specialized agents**.

---

## 🏗️ Architecture

### Agent Flow

```mermaid
graph TD
    START([START]) --> Decide{decide_retrieval}
    
    Decide -->|need_retrieval = false| Direct[generate_direct<br/>General Knowledge]
    Direct --> END([END])
    
    Decide -->|need_retrieval = true| Retrieve[retrieve<br/>FAISS Vector Store]
    Retrieve --> Relevant{is_relevant<br/>Document Grading}
    
    Relevant -->|relevant docs found| GenContext[generate_from_context<br/>RAG Answer]
    GenContext --> END
    
    Relevant -->|no relevant docs| Rewrite[rewrite_query<br/>Web Search Keywords]
    Rewrite --> WebSearch[web_search<br/>Tavily Web Search]
    WebSearch --> Relevant
```

### 7 LangGraph Agents

| # | Agent | Role |
|---|-------|------|
| 1 | `decide_retrieval` | LLM decides whether external documents are needed |
| 2 | `generate_direct` | Answers from general knowledge (no retrieval) |
| 3 | `retrieve` | FAISS vector-store retrieval from indexed PDF |
| 4 | `is_relevant` | Per-document relevance grading |
| 5 | `generate_from_context` | RAG answer using only relevant context |
| 6 | `rewrite_query` | Rewrites question into web-search keywords |
| 7 | `web_search` | Tavily web search fallback |

---

## 📁 Project Structure

```
.
├── .github/                # GitHub configuration
├── app/
│   ├── __init__.py
│   ├── config.py           # Settings (API keys, models, paths)
│   ├── main.py             # FastAPI application entry point
│   ├── agents/
│   │   ├── graph.py          # LangGraph StateGraph (7 agents)
│   │   ├── llm.py            # Shared ChatOpenAI (gpt-4o-mini)
│   │   ├── prompts.py        # All agent prompt templates
│   │   ├── state.py          # SelfRAGState TypedDict
│   │   ├── nodes/            # Individual agent implementations
│   │   │   ├── decide_retrieval.py
│   │   │   ├── generate_direct.py
│   │   │   ├── retrieve.py
│   │   │   ├── is_relevant.py
│   │   │   ├── generate_from_context.py
│   │   │   ├── rewrite_query.py
│   │   │   └── web_search.py
│   │   └── services/
│   │       ├── vector_store.py       # FAISS (k=4, text-embedding-3-large)
│   │       └── web_search_service.py # Tavily web search
│   └── api/
│       └── routes_chat.py      # POST /query endpoint
├── frontend/
│   └── streamlit_app.py      # Simple chat UI
├── DOCS/                     # Source PDF for the FAISS vector store
├── self_rag_web.ipynb        # Reference architecture notebook
├── .env                      # Environment variables (API keys)
├── .gitignore
├── README.md
├── requirements.txt          # Minimal Python dependencies
└── start.sh                  # One-command startup script
```

---

## 🚀 Quick Start

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd <your-repo-name>
```

### 2. Create a virtual environment and install dependencies

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Configure environment variables

Create a `.env` file in the project root:

```env
OPENAI_API_KEY=sk-your-openai-api-key
TAVILY_API_KEY=tvly-dev-your-tavily-api-key
```

### 4. Run the application

```bash
./start.sh
```

This starts both:
- **Backend API**: `http://localhost:8000` (FastAPI)
- **Frontend UI**: `http://localhost:8501` (Streamlit)

Or start them separately:

```bash
# Terminal 1 — Backend
uvicorn app.main:app --host 0.0.0.0 --port 8000

# Terminal 2 — Frontend
streamlit run frontend/streamlit_app.py --server.port 8501
```

---

## 🔌 API

### POST `/query`

Send a question to the Self+Web RAG agent.

**Request:**
```json
{
  "q": "Who won the Aus vs Zim World T20 match 2026 and who was the top scorer?",
  "thread_id": "optional_user_id"
}
```

**Response:**
```json
{
  "question": "Who won the Aus vs Zim World T20 match 2026 and who was the top scorer?",
  "answer": "Zimbabwe won the Aus vs Zim World T20 match in 2026 by 23 runs. The top scorer for Zimbabwe was Brian Bennett, who scored 64 runs.",
  "sources": ["TITLE: ... URL: ... CONTENT: ..."],
  "need_retrieval": true,
  "web_query": "Aus vs Zim World T20 match 2026 winner top scorer",
  "relevant_docs_count": 5
}
```

### Other Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | API welcome message |
| `/health` | GET | Health check |
| `/docs` | GET | Interactive API documentation (Swagger UI) |

---

## 💡 Example Usage

```python
import requests

response = requests.post(
    "http://localhost:8000/query",
    json={"q": "What is the capital of Japan?"}
)

print(response.json()["answer"])
# → "The capital of Japan is Tokyo."
```

For knowledge-intensive or time-sensitive questions, the agent automatically triggers web search:

```python
response = requests.post(
    "http://localhost:8000/query",
    json={"q": "Who won the Aus vs Zim World T20 match 2026?"}
)

print(response.json()["answer"])
# → "Zimbabwe won the Aus vs Zim World T20 match in 2026 by 23 runs..."
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| **Orchestration** | LangGraph, LangChain |
| **LLM** | OpenAI gpt-4o-mini |
| **Embeddings** | OpenAI text-embedding-3-large |
| **Vector Store** | FAISS (local) |
| **Web Search** | Tavily |
| **Backend API** | FastAPI |
| **Frontend UI** | Streamlit |
| **Language** | Python 3.11+ |

---

## 🔍 Observability

This project uses two complementary observability tools:

| Tool | Purpose | Key Data |
|------|---------|----------|
| **LangSmith** | Debugging prompts and node outputs | Full LLM traces, prompt templates, token usage, node inputs/outputs, run names and tags (thread_id, user_id) |
| **Logfire** | Latency, errors, and request volume | Request timing, FastAPI/httpx instrumentation, per-node spans (duration, blocked flag, doc count), error logs, request volume metrics |

### LangSmith

Enable by setting `LANGSMITH_API_KEY` and `LANGSMITH_PROJECT` in `.env`.  
Each graph run appears as a searchable trace with:
- **Run name**: `rag-query-{thread_id}` (or `rag-query-unknown` if not set)
- **Tags**: `thread_id`, `user_id` (when available from request state)
- **Visible per-node**: prompt used, retrieval decisions, document grading results, answer generation

### Logfire

Enable by setting `LOGFIRE_TOKEN` in `.env`.  
Instrumentation is automatic via `setup_app()`:
- **FastAPI**: per-request latency, error tracking, request volume
- **httpx**: outbound HTTP call timing (Portkey, Tavily, etc.)
- **Node spans**: `node=guard_input duration_ms=XXX blocked=False doc_count=0`, etc.
- **Sensitive data filtered**: full user questions, answers, emails, and API keys are never logged

---

## 📄 License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

## Phase 11 — Document Upload and Per-User Context

Users can upload their own documents (PDF, TXT, DOCX) and ask questions about them.
Key features:

| Feature | Description |
|---------|-------------|
| **Upload** | POST `/documents` with multipart/form-data; max 5 MB, PDF/TXT/DOCX only |
| **Processing** | Background ingestion: parse, chunk, embed (Gemini), upsert to Qdrant |
| **Status** | Documents tracked with status: `processing` → `ready` / `failed`; badge in sidebar |
| **Per-user limit** | Max 5 documents per user (configurable via `MAX_DOCS_PER_USER`) |
| **Scope** | Documents can be `user`-scoped (visible only to owner) or `global` |
| **Chat integration** | Sidebar checkbox list to select which documents to use for a question |
| **Source display** | Assistant answers show `filename + page` for document sources; URL for web sources |

### Upload flow

1. User clicks **Upload** in the sidebar → drag-and-drop or file selector
2. Client-side checks for type and size before sending
3. Upload progresses; status badge shows `processing` → `ready` / `failed`
4. While any document is processing, `GET /documents` polls every 3 seconds
5. User can select documents via checkboxes (default: all)
6. Question is answered using only the selected documents' content

### Configuration

Add these to `.env`:

```env
MAX_UPLOAD_MB=5
MAX_PAGES=50
MAX_DOCS_PER_USER=5
GLOBAL_SCOPE=false
DEFAULT_USER_ID=<supabase-user-id>
```

### Running the frontend

```bash
cd frontend
npm install
npm run dev
```

The frontend Vite dev server starts at `http://localhost:5173/`.
```

---

## 🗑️ Simplifications Made

This project is a streamlined version of a larger enterprise RAG platform. The following heavy components were **removed** to keep the agent focused and lightweight:

| Removed | Reason |
|---------|--------|
| Logfire monitoring | Removed observability overhead |
| NeMo Guardrails | Removed safety rail complexity |
| Portkey LLM Gateway | Removed proxy/gateway layer |
| Qdrant Cloud | Replaced with local FAISS |
| Authentication / JWT | Removed user management |
| SQLAlchemy database | Removed persistent storage |
| React frontend | Replaced with Streamlit |
| Document ingestion pipeline | Removed bulk document processing |
| RAGAS evaluation suite | Removed evaluation framework |
| Gemini embeddings | Replaced with OpenAI embeddings |

---

## 📄 License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

---

## 🤝 Contributing

Contributions are welcome! Please open an issue or submit a pull request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 🙏 Acknowledgments

- Architecture inspired by [`self_rag_web.ipynb`](self_rag_web.ipynb)
- Built with [LangGraph](https://langchain-ai.github.io/langgraph/), [LangChain](https://python.langchain.com/), [FastAPI](https://fastapi.tiangolo.com/), and [Streamlit](https://streamlit.io/)
