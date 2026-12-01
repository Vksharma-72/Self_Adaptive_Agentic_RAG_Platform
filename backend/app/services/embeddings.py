"""
Embedding service using Google Gemini.
Builds GoogleGenerativeAIEmbeddings with model gemini-embedding-001.
"""
from app.config import settings
from langchain_google_genai import GoogleGenerativeAIEmbeddings


def get_embeddings() -> GoogleGenerativeAIEmbeddings:
    """Return a Gemini embedding model configured with EMBEDDING_DIM."""
    return GoogleGenerativeAIEmbeddings(
        model=settings.EMBEDDING_MODEL,
        google_api_key=settings.GOOGLE_API_KEY,
        output_dimensionality=settings.EMBEDDING_DIM,
    )
