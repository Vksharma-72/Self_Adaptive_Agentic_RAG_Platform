from typing import TypedDict, List, Annotated, Optional
import operator

from langchain_core.documents import Document


# ---------------------------------------------------------------------------
# Legacy AgentState — kept for backward compatibility with the previous
# (pre Self+Web RAG) agent nodes. The active graph now uses SelfRAGState.
# ---------------------------------------------------------------------------
class AgentState(TypedDict):
    messages: Annotated[List[dict], operator.add]
    current_query: str
    intent: str  # "conversational" | "retrieval"
    search_query: str
    documents: List[str]
    graded_documents: List[str]
    plan: List[str]
    status: str
    final_answer: str
    retrieval_attempts: int
    answer_revision: int
    verified: bool
    regenerate: bool
    condensed_history: str
    workspace_id: Optional[str]
    collection: Optional[str]
    profile: Optional[dict]


# ---------------------------------------------------------------------------
# SelfRAGState — state carried through the new Self+Web RAG graph.
#
# Mirrors ``self_rag_web.ipynb`` exactly:
#
# - ``question``        — the user's question
# - ``need_retrieval``  — decided by the decide_retrieval agent
# - ``docs``            — raw docs retrieved (vector or web)
# - ``relevant_docs``   — docs that passed the relevance grader
# - ``context``         — joined relevant docs, fed to the RAG generator
# - ``answer``          — final answer
# - ``web_query``       — rewritten query for Tavily web search
# - ``blocked``         — True if guardrails blocked the request
# - ``user_id``         — verified user id from JWT (never from request body)
# ---------------------------------------------------------------------------
class SelfRAGState(TypedDict):
    question: str
    need_retrieval: bool
    docs: List[Document]
    relevant_docs: List[Document]
    context: str
    answer: str
    web_query: str
    blocked: bool
    user_id: str
    web_search_enabled: bool