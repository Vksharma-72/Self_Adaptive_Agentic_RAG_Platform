"""FAISS vector store for the Self+Web RAG agent.

Mirrors ``self_rag_web.ipynb`` cells 2-4:

1. Load the source PDF with ``PyPDFLoader``
2. Split into chunks with ``RecursiveCharacterTextSplitter`` (600/150)
3. Embed with ``OpenAIEmbeddings("text-embedding-3-large")``
4. Build a ``FAISS`` index and expose a retriever (k=4)

The retriever is built lazily and cached so importing this module never fails
if the source PDF is temporarily missing.
"""
import os
from functools import lru_cache

from langchain_community.document_loaders import PyPDFLoader
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

# Same path as the notebook
PDF_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))),
    "DOCS",
    "GATEWAY GUARDRAIL EVAL",
    "LLM Evaluations Guide.pdf",
)

CHUNK_SIZE = 600
CHUNK_OVERLAP = 150
EMBEDDING_MODEL = "text-embedding-3-large"
RETRIEVER_K = 4


@lru_cache(maxsize=1)
def get_retriever():
    """Build (once) and return the FAISS retriever."""
    if not os.path.exists(PDF_PATH):
        raise FileNotFoundError(f"Source PDF not found: {PDF_PATH}")

    docs = PyPDFLoader(PDF_PATH).load()

    chunks = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP
    ).split_documents(docs)

    embeddings = OpenAIEmbeddings(model=EMBEDDING_MODEL)
    vector_store = FAISS.from_documents(chunks, embeddings)
    retriever = vector_store.as_retriever(search_kwargs={"k": RETRIEVER_K})
    return retriever
