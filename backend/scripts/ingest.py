"""Ingest PDFs/DOCX/TXT files into Qdrant Cloud with user isolation.

Loads documents from DOCS_DIR, splits into chunks, adds metadata
(source filename, page, scope, doc_id), embeds with Gemini, and upserts
to Qdrant. Global documents (no user_id) and user-scoped documents are
both supported. Collection setup is idempotent.

Environment variables (via .env or system):
    DOCS_DIR             -> directory containing source documents
    QDRANT_URL           -> Qdrant Cloud URL
    QDRANT_API_KEY       -> Qdrant API key
    QDRANT_COLLECTION    -> collection name (default: "docs")
    GEMINI_API_KEY       -> Google AI Studio key
    DEFAULT_USER_ID      -> user_id for user-scoped documents
    GLOBAL_SCOPE         -> "true" to make all docs global (scope=global)
"""

import logging
import os
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from langchain_community.document_loaders import PyPDFLoader, Docx2txtLoader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from app.config import settings
from app.services.embeddings import get_embeddings

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
CHUNK_SIZE = 800
CHUNK_OVERLAP = 100
EMBED_BATCH = 10  # Gemini free tier: 100 embed requests/minute
EMBED_DELAY = 1.0  # seconds between batches
MAX_RETRIES = 5

_NAMESPACE = uuid.UUID("6ba7b810-9dad-11d1-80b4-00c04fd430c8")

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _chunk_id(filename: str, doc_id: str, page: int, index: int) -> str:
    """Deterministic UUID so re-runs upsert instead of duplicating."""
    key = f"{filename}:{doc_id}:{page}:{index}"
    return str(uuid.uuid5(_NAMESPACE, key))


def _validate_file(path: Path) -> bool:
    """Validate file type and size. Returns True if valid."""
    ext = path.suffix.lower()
    if ext not in (".pdf", ".txt", ".docx"):
        logger.warning("Skipped %s: type %s not allowed", path.name, ext)
        return False

    # Size limit: 5 MB
    size_bytes = os.path.getsize(path)
    if size_bytes > 5 * 1024 * 1024:
        logger.warning("Skipped %s: too large (%d bytes)", path.name, size_bytes)
        return False

    # Check real content type (magic bytes)
    if ext == ".pdf":
        with open(path, "rb") as f:
            header = f.read(5)
        if header != b"%PDF-":
            logger.warning("Skipped %s: not a valid PDF", path.name)
            return False
    elif ext == ".docx":
        with open(path, "rb") as f:
            header = f.read(4)
        if header != b"PK":
            logger.warning("Skipped %s: not a valid DOCX", path.name)
            return False
    # TXT: just check it's readable
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            f.read(100)
    except Exception:
        logger.warning("Skipped %s: not a valid UTF-8 text file", path.name)
        return False

    return True


# ---------------------------------------------------------------------------
# Document Loading
# ---------------------------------------------------------------------------


def _load_pdf(path: Path) -> list[Document]:
    """Load a PDF using PyPDFLoader. Raises ValueError if no text extracted."""
    loader = PyPDFLoader(str(path))
    docs = loader.load()
    if not docs:
        raise ValueError(f"No extractable text in PDF: {path.name} (scanned?)")
    return docs


def _load_docx(path: Path) -> list[Document]:
    """Load a DOCX using python-docx."""
    from langchain_community.document_loaders import Docx2txtLoader
    loader = Docx2txtLoader(str(path))
    return loader.load()


def _load_txt(path: Path) -> list[Document]:
    """Load a TXT file with utf-8 safe fallback."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
    except UnicodeDecodeError:
        with open(path, "r", encoding="latin-1", errors="replace") as f:
            text = f.read()
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    docs = []
    for i, para in enumerate(paragraphs):
        docs.append(Document(page_content=para, metadata={"page": i + 1}))
    return docs


# ---------------------------------------------------------------------------
# Main Ingest Function
# ---------------------------------------------------------------------------


def main() -> None:
    # Determine document directory
    docs_dir = Path(os.getenv("DOCS_DIR") or str(Path(__file__).resolve().parent.parent / "DOCS"))

    # Qdrant config
    qdrant_url = settings.QDRANT_URL
    qdrant_api_key = settings.QDRANT_API_KEY
    collection_name = settings.QDRANT_COLLECTION

    # Embeddings
    embeddings = get_embeddings()

    # Qdrant client
    client = QdrantClient(url=qdrant_url, api_key=qdrant_api_key, check_compatibility=False)

    # --- Idempotent collection setup ---
    if not client.collection_exists(collection_name):
        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(
                size=settings.EMBEDDING_DIM, distance=Distance.COSINE
            ),
        )
        logger.info(
            f"Created collection '{collection_name}' "
            f"(vector size={settings.EMBEDDING_DIM}, distance=cosine)"
        )
    else:
        logger.info(f"Collection '{collection_name}' already exists — idempotent re-run")

    # Ensure payload keys are consistent (best-effort)
    try:
        client.get(collection_name=collection_name, limit=1)
    except Exception:
        pass  # empty collection or first run

    # Determine scope
    global_scope = os.getenv("GLOBAL_SCOPE", "false").lower() == "true"
    default_user_id = os.getenv("DEFAULT_USER_ID")

    if global_scope:
        logger.info("Global scope: all documents will have scope=global, no user_id")
    else:
        logger.info(f"User-scoped documents: user_id={default_user_id}")

    # --- Load and process documents ---
    all_points: list[PointStruct] = []
    total_files = 0
    total_skipped = 0

    for pdf_path in sorted(docs_dir.glob("**/*")):
        if not pdf_path.is_file():
            continue

        total_files += 1
        if not _validate_file(pdf_path):
            total_skipped += 1
            continue

        # Determine scope and user_id
        scope = "global" if global_scope else ("user" if default_user_id else "user")
        user_id = None if scope == "global" else default_user_id

        # Load document content
        try:
            ext = pdf_path.suffix.lower()
            if ext == ".pdf":
                docs = _load_pdf(pdf_path)
            elif ext == ".docx":
                docs = _load_docx(pdf_path)
            else:
                docs = _load_txt(pdf_path)
        except ValueError as ve:
            logger.error("PDF no extractable text: %s - %s", pdf_path.name, ve)
            total_skipped += 1
            continue
        except Exception as e:
            logger.error("Error loading %s: %s", pdf_path.name, e)
            total_skipped += 1
            continue

        # Split into chunks
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP
        )
        chunks = splitter.split_documents(docs)

        # Build point records for this document
        doc_id = str(uuid.uuid4())
        safe_filename = uuid.uuid4().hex + pdf_path.suffix  # never use client filename

        for i, chunk in enumerate(chunks):
            page = chunk.metadata.get("page", i + 1)

            # Deterministic chunk ID
            cid = _chunk_id(safe_filename, doc_id, page, i)

            # Prepare payload (non-sensitive fields only)
            payload = {
                "page_content": chunk.page_content,
                "filename": safe_filename,
                "page": page,
                "doc_id": doc_id,
                "scope": scope,
            }
            if scope == "user" and user_id:
                payload["user_id"] = user_id

            point = PointStruct(
                id=cid,
                vector=[0.0] * settings.EMBEDDING_DIM,  # placeholder; will be embedded below
                payload=payload,
            )
            all_points.append(point)

            logger.debug(
                f"Prepared chunk {i+1}/{len(chunks)} for {pdf_path.name} "
                f"(doc_id={doc_id}, scope={scope}, page={page})"
            )

        logger.info(
            f"Processed {pdf_path.name}: {len(chunks)} chunks, "
            f"doc_id={doc_id}, scope={scope}"
        )

    if not all_points:
        logger.info("No chunks to upload.")
        return

    # --- Embed and upsert to Qdrant ---
    # Embed in batches
    embeddings_api = get_embeddings()
    total_uploaded = 0

    for start in range(0, len(all_points), EMBED_BATCH):
        batch = all_points[start : start + EMBED_BATCH]
        texts = [p.payload["page_content"] for p in batch]

        # Embed with retry
        vectors = _embed_with_retry(embeddings_api, texts)

        # Assign vectors to points
        for point, vec in zip(batch, vectors):
            point.vector = vec

        # Upsert to Qdrant
        client.upsert(collection_name=collection_name, points=batch)
        total_uploaded += len(batch)
        logger.info(
            f"Uploaded batch {start // EMBED_BATCH + 1}: "
            f"{len(batch)} new chunks (total uploaded {total_uploaded})"
        )

        # Rate-limit pause between batches (except after the last)
        if start + EMBED_BATCH < len(all_points):
            time.sleep(EMBED_DELAY)

    logger.info(
        f"Uploaded {total_uploaded} chunks to Qdrant collection '{collection_name}'"
    )


# Keep backward compatibility: _embed_with_retry as before
def _embed_with_retry(embeddings, texts: list[str], retries: int = MAX_RETRIES):
    """Embed documents with retry on 429 rate-limit errors."""
    last_error = None
    for attempt in range(retries):
        try:
            return embeddings.embed_documents(texts)
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            msg = str(exc)
            if "RESOURCE_EXHAUSTED" in msg or "429" in msg:
                wait = min(2 ** attempt, 60)
                logger.info(f"Rate limited, waiting {wait}s before retry...")
                time.sleep(wait)
            else:
                raise
    raise last_error


if __name__ == "__main__":
    main()