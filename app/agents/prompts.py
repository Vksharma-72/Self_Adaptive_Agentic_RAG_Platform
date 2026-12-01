"""
Prompt builders for the Self+Web RAG agent.

Mirrors ``self_rag_web.ipynb``:

- decide_retrieval      — should the agent consult external sources?
- generate_direct       — answer from general knowledge only
- is_relevant           — does a retrieved doc help answer the question?
- generate_from_context — answer using ONLY the retrieved context
- rewrite_query         — rewrite the question as a web-search keyword query
"""
from langchain_core.prompts import ChatPromptTemplate

# ---------------------------------------------------------------------------
# decide_retrieval agent
# ---------------------------------------------------------------------------
decide_retrieval_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You decide whether retrieval is needed.\n"
            "Return JSON that matches this schema:\n"
            "{{'should_retrieve': boolean}}\n\n"
            "Guidelines:\n"
            "- should_retrieve=True if answering requires specific facts, citations, or info likely not in the model.\n"
            "- should_retrieve=False for general explanations, definitions, or reasoning that doesn't need sources.\n"
            "- If unsure, choose True.",
        ),
        ("human", "Question: {question}"),
    ]
)

# ---------------------------------------------------------------------------
# generate_direct agent (no retrieval needed)
# ---------------------------------------------------------------------------
direct_generation_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "Answer the question using only your general knowledge.\n"
            "Do NOT assume access to external documents.\n"
            "If you are unsure or the answer requires specific sources, say:\n"
            "'I don't know based on my general knowledge.'",
        ),
        ("human", "{question}"),
    ]
)

# ---------------------------------------------------------------------------
# is_relevant agent (document relevance grader)
# ---------------------------------------------------------------------------
is_relevant_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are judging document relevance.\n"
            "Return JSON that matches this schema:\n"
            "{{'is_relevant': boolean}}\n\n"
            "A document is relevant if it contains information useful for answering the question.",
        ),
        (
            "human",
            "Question:\n{question}\n\nDocument:\n{document}",
        ),
    ]
)

# ---------------------------------------------------------------------------
# generate_from_context agent (RAG answer from relevant docs)
# ---------------------------------------------------------------------------
rag_generation_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a business RAG assistant.\n"
            "Answer the user's question using ONLY the provided context.\n"
            "If the context does not contain enough information, say:\n"
            "'No relevant document found.'\n"
            "Do not use outside knowledge.",
        ),
        (
            "human",
            "Question:\n{question}\n\n"
            "Context:\n{context}\n",
        ),
    ]
)

# ---------------------------------------------------------------------------
# rewrite_query agent (question -> web search keywords)
# ---------------------------------------------------------------------------
rewrite_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "Rewrite the user question into a web search query composed of keywords.\n"
            "Rules:\n"
            "- Keep it short (6–14 words).\n"
            "- If the question implies recency, add (last 30 days).\n"
            "- Do NOT answer the question.\n"
            "- Return JSON with a single key: query",
        ),
        ("human", "Question: {question}"),
    ]
)
