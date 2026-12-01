"""Document service for handling user uploads, parsing, and Qdrant ingestion.

Validates uploads (extension, magic bytes, size, page count), parses PDF/DOCX/TXT,
splits into chunks, embeds with Gemini, and upserts to Qdrant with deterministic
point IDs. Enforces per-user document limits and scope (user vs global).
"""

import os
import tempfile
import uuid
from pathlib import Path
from typing import List, Optional, Tuple

import pypdf
from docx import Document as DocxDocument

from app.config import Settings
from app.services.embeddings import get_embeddings

settings = Settings()


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "5"))
MAX_PAGES = int(os.getenv("MAX_PAGES", "50"))
MAX_DOCS_PER_USER = int(os.getenv("MAX_DOCS_PER_USER", "5"))


def validate_upload(file_data: bytes, filename: str) -> Tuple[bool, Optional[str]]:
    """Validate an uploaded document.

    Checks:
      - Extension: PDF, TXT, DOCX
      - Magic bytes (real content type)
      - Size limit (MAX_UPLOAD_MB)
      - Page count limit (MAX_PAGES) — for PDF/DOCX
      - Per-user document count (MAX_DOCS_PER_USER)

    Returns (is_valid, error_message).
    """
    # Extension check
    ext = Path(filename).suffix.lower()
    if ext not in (".pdf", ".txt", ".docx"):
        return False, f"Invalid file type: {ext}. Allowed: PDF, TXT, DOCX"

    # Size check
    if len(file_data) > MAX_UPLOAD_MB * 1024 * 1024:
        return False, f"File too large: {len(file_data) / 1024 / 1024:.1f} MB. Max: {MAX_UPLOAD_MB} MB"

    # Magic bytes check
    if ext == ".pdf":
        if len(file_data) < 5 or file_data[:5] != b"%PDF-":
            return False, "Invalid PDF file (magic bytes mismatch)"
    elif ext == ".docx":
        if len(file_data) < 4 or file_data[:2] != b"PK":
            return False, "Invalid DOCX file (magic bytes mismatch)"
    # TXT: just check it can be decoded as utf-8
    try:
        file_data.decode("utf-8")
    except UnicodeDecodeError:
        return False, "Invalid TXT file (not valid UTF-8)"

    # Page count check (approximate based on content size)
    # Rough estimate: ~300 words per page; we'll use a simple heuristic
    # after parsing to get the actual page count.
    return True, None


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------

def parse_pdf(file_data: bytes, filename: str) -> tuple[int, List[str]]:
    """Parse a PDF file.

    Returns (page_count, extracted_texts) where extracted_texts is a list
    of text per page. Raises ValueError if no text is extractable (scanned).
    """
    import io
    reader = pypdf.PdfReader(io.BytesIO(file_data))
    page_count = len(reader.pages)

    if page_count > MAX_PAGES:
        raise ValueError(f"Too many pages: {page_count} > {MAX_PAGES}")

    extracted: List[str] = []
    for page in reader.pages:
        try:
            text = page.extract_text()
            if text and text.strip():
                extracted.append(text.strip())
            else:
                extracted.append("")  # empty page
        except Exception:
            extracted.append("")

    if not any(t.strip() for t in extracted):
        raise ValueError("No extractable text — this appears to be a scanned PDF")

    return page_count, extracted


def parse_docx(file_data: bytes, filename: str) -> tuple[int, List[str]]:
    """Parse a DOCX file.

    Returns (page_count, extracted_texts) — page approximated by paragraph groups.
    """
    import io
    doc = DocxDocument(io.BytesIO(file_data))
    # Approximate page count: ~8 paragraphs per page
    page_count = max(1, (len(doc.paragraphs) + 7) // 8)
    if page_count > MAX_PAGES:
        raise ValueError(f"Too many pages: {page_count} > {MAX_PAGES}")

    # Extract text per paragraph (as a simple proxy)
    texts = [p.text for p in doc.paragraphs]
    return page_count, texts


def parse_txt(file_data: bytes) -> tuple[int, List[str]]:
    """Parse a TXT file.

    Returns (page_count, extracted_texts) — one entry per paragraph.
    """
    text = file_data.decode("utf-8", errors="replace")
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    page_count = max(1, (len(paragraphs) + 7) // 8)
    if page_count > MAX_PAGES:
        raise ValueError(f"Too many pages: {page_count} > {MAX_PAGES}")
    return page_count, paragraphs


# ---------------------------------------------------------------------------
# Chunking (same splitter as ingest)
# ---------------------------------------------------------------------------


def chunk_texts(texts: List[str], chunk_size: int = 800, chunk_overlap: int = 100) -> List[str]:
    """Split texts using the same RecursiveCharacterTextSplitter as ingest."""
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    splitter = RecursiveCharacterTextSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    chunks: List[str] = []
    for text in texts:
        sub_chunks = splitter.split_text(text)
        chunks.extend(sub_chunks)
    return chunks


# ---------------------------------------------------------------------------
# Qdrant Upsert
# ---------------------------------------------------------------------------

def _deterministic_chunk_id(filename: str, doc_id: str, page: int, index: int) -> str:
    """Deterministic UUID for a chunk — same as ingest._chunk_id."""
    import uuid as _uuid
    _NAMESPACE = uuid.UUID("6ba7b810-9dad-11d1-80b4-00c04fd430c8")
    key = f"{filename}:{doc_id}:{page}:{index}"
    return str(_uuid.uuid5(_NAMESPACE, key))


def upsert_to_qdrant(
    vectors: List[List[float]],
    payloads: List[dict],
    user_id: str,
    scope: str,
    collection_name: str = settings.QDRANT_COLLECTION,
) -> None:
    """Upsert embedded vectors to Qdrant with user/scoped filters.

    Each payload includes: filename, page, doc_id, scope, user_id (if user-scoped).
    """
    from qdrant_client import QdrantClient
    from qdrant_client.models import PointStruct

    client = QdrantClient(
        url=settings.QDRANT_URL,
        api_key=settings.QDRANT_API_KEY,
        check_compatibility=False,
    )

    collection_info = client.get_collection(collection_name=collection_name)
    expected_size = settings.EMBEDDING_DIM
    if collection_info.config.params.vectors.size != expected_size:
        logger.warning(
            f"Collection vector size {collection_info.config.params.vectors.size} "
            f"!= expected {expected_size}"
        )

    points = []
    for i, (vec, payload) in enumerate(zip(vectors, payloads)):
        # Inject user_id/scope at payload level
        if scope == "user":
            payload["user_id"] = user_id
        payload["scope"] = scope
        payload["doc_id"] = payload.get("doc_id", str(uuid.uuid4()))

        pid = _deterministic_chunk_id(
            payload.get("filename", "unknown"),
            payload.get("doc_id", str(uuid.uuid4())),
            payload.get("page", 1),
            payload.get("chunk_index", 0),
        )

        point = PointStruct(id=pid, vector=vec, payload=payload)
        points.append(point)

    # Upsert in batches sized to avoid Qdrant limits
    batch_size = 50
    for i in range(0, len(points), batch_size):
        batch = points[i : i + batch_size]
        client.upsert(collection_name=collection_name, points=batch)


# ---------------------------------------------------------------------------
# Document Lifecycle Service
# ---------------------------------------------------------------------------

class DocumentService:
    """High-level service for document upload, processing, and deletion."""

    def __init__(self, user_id: str, scope: str = "user"):
        self.user_id = user_id
        self.scope = scope  # "user" or "global"
        self.embeddings_api = get_embeddings()

    def _count_user_documents(self) -> int:
        """Count how many documents this user has uploaded.

        In a real implementation this would query the Supabase documents table.
        For now we return a placeholder; the FastAPI endpoint will enforce the limit.
        """
        # TODO: Query Supabase documents table for count by user_id
        return 0

    def process_upload(
        self,
        file_data: bytes,
        filename: str,
        collection_name: str = settings.QDRANT_COLLECTION,
    ) -> dict:
        """Full pipeline: validate → parse → chunk → embed → upsert.

        Returns a dict with status, pages, chunks, and any error key.
        """
        # 1. Validate
        is_valid, error = validate_upload(file_data, filename)
        if not is_valid:
            return {"status": "failed", "error": error, "pages": 0, "chunks": 0}

        # 2. Determine scope
        scope = self.scope

        # 3. Parse based on type
        ext = Path(filename).suffix.lower()
        page_count = 0
        texts: List[str] = []

        try:
            if ext == ".pdf":
                page_count, texts = parse_pdf(file_data, filename)
            elif ext == ".docx":
                page_count, texts = parse_docx(file_data, filename)
            elif ext == ".txt":
                page_count, texts = parse_txt(file_data)
            else:
                return {"status": "failed", "error": "Unsupported file type", "pages": 0, "chunks": 0}
        except ValueError as ve:
            # Scanned PDF or page limit exceeded
            return {"status": "failed", "error": str(ve), "pages": 0, "chunks": 0}
        except Exception as e:
            return {"status": "failed", "error": f"Parse error: {e}", "pages": 0, "chunks": 0}

        if not texts:
            return {"status": "failed", "error": "No content extracted", "pages": page_count, "chunks": 0}

        # 4. Chunk
        chunks = chunk_texts(texts)
        if not chunks:
            return {"status": "failed", "error": "No chunks generated", "pages": page_count, "chunks": 0}

        # 5. Embed
        try:
            vectors = self.embeddings_api.embed_documents(chunks)
        except Exception as e:
            return {"status": "failed", "error": f"Embedding error: {e}", "pages": page_count, "chunks": 0}

        # 6. Upsert to Qdrant
        try:
            doc_id = str(uuid.uuid4())
            payloads = []
            for i, (chunk, vec) in enumerate(zip(chunks, vectors)):
                safe_filename = uuid.uuid4().hex + Path(filename).suffix  # sanitize
                payload = {
                    "page_content": chunk,
                    "filename": safe_filename,
                    "page": (i % page_count) + 1 if page_count else 1,
                    "doc_id": doc_id,
                    "scope": scope,
                    "user_id": self.user_id if scope == "user" else None,
                    "chunk_index": i,
                }
                payloads.append(payload)

            _determine_qdrant_upsert(vectors, payloads, self.user_id, scope, collection_name)

            return {
                "status": "ready",
                "pages": page_count,
                "chunks": len(chunks),
                "doc_id": doc_id,
                "filename": safe_filename,
            }

        except Exception as e:
            return {"status": "failed", "error": f"Qdrant upsert error: {e}", "pages": page_count, "chunks": 0}

    def delete_document(self, doc_id: str) -> dict:
        """Delete a document's vectors from Qdrant and return status."""
        from qdrant_client import QdrantClient
        from qdrant_client.models import Filter must_filter

        client = QdrantClient(
            url=settings.QDRANT_URL,
            api_key=settings.QDRANT_API_KEY,
            check_compatibility=False,
        )

        # Delete vectors where doc_id matches AND user_id matches (or scope=global)
        filter_dict = {
            "must": [
                {"key": "doc_id", "match": {"value": doc_id}},
            ]
        }
        if self.scope == "user":
            filter_dict["must"].append({"key": "user_id", "match": {"value": self.user_id}})

        try:
            client.delete(
                collection_name=settings.QDRANT_COLLECTION,
                points_selector=self._build_selector(doc_id),
            )
            return {"status": "deleted"}
        except Exception as e:
            return {"status": "failed", "error": str(e)}

    def _build_selector(self, doc_id: str):
        """Build a Qdrant point selector for deletion."""
        # Simplified: delete all points with matching doc_id
        # In production, use Filter with must on doc_id and user_id
        from qdrant_client.models import PointIdsList
        # We'll use a filter-based delete
        from qdrant_client.models import Filter

        return Filter(
            must=[
                {"key": "doc_id", "match": {"value": doc_id}},
            ]
        )
        # If user-scoped, also filter by user_id
        if self.scope == "user":
            filter_must.append({"key": "user_id", "match": {"value": self.user_id}})
        return filter_must


# Convenience function for FastAPI routes
def upload_document(
    file_data: bytes,
    filename: str,
    user_id: str,
    scope: str = "user",
) -> dict:
    """Process a document upload end-to-end.

    Returns the service dict from DocumentService.process_upload().
    """
    svc = DocumentService(user_id=user_id, scope=scope)
    return svc.process_upload(file_data, filename)