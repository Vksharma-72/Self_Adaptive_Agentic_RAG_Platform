"""Tavily web-search service for the Self+Web RAG agent.

Mirrors ``self_rag_web.ipynb`` cell 12:

- ``TavilySearchResults(max_results=5)``
- Converts each result into a ``langchain_core.documents.Document`` with
  ``page_content`` = "TITLE / URL / CONTENT" and metadata carrying source/url/title.
"""
from typing import List

from langchain_community.tools.tavily_search import TavilySearchResults
from langchain_core.documents import Document

MAX_RESULTS = 5

_tavily = TavilySearchResults(max_results=MAX_RESULTS)


def web_search(query: str) -> List[Document]:
    """Run a Tavily web search and return results as LangChain Documents."""
    results = _tavily.invoke({"query": query}) or []

    docs: List[Document] = []
    for r in results:
        title = r.get("title", "")
        url = r.get("url", "")
        content = r.get("content", "") or r.get("snippet", "")
        text = f"TITLE: {title}\nURL: {url}\nCONTENT:\n{content}"
        docs.append(
            Document(
                page_content=text,
                metadata={"source": "web", "url": url, "title": title},
            )
        )
    return docs
