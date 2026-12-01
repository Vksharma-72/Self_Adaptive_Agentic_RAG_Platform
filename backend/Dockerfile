# Dockerfile for Self+Web RAG Backend (Render/Hugging Face compatible)
# ---------------------------------------------------------------
# - python:3.11-slim
# - installs requirements with --no-cache-dir
# - copies the app
# - pre-downloads FlashRank model at build time into FLASHRANK_CACHE_DIR
# - runs as a non-root user
# - starts uvicorn on the port from the PORT environment variable
# ---------------------------------------------------------------

FROM python:3.11-slim AS builder

# Avoid prompting pip/cache and set env vars early
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    FLASHRANK_CACHE_DIR=/tmp/flashrank

# Create a non-root user
RUN groupadd --system appuser && \
    useradd --system -g appuser -m -s /bin/bash appuser

WORKDIR /app

# Install system dependencies needed for building
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install Python requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Pre-download FlashRank model at build time
RUN mkdir -p /tmp/flashrank && \
    python -c "from flashrank import FlagReranker; print('FlashRank init OK')" 2>&1 || true

# Copy the application code
COPY app ./app
COPY scripts ./scripts
COPY supabase ./supabase
COPY .env.example .env.example

# ---------------------
# Runtime stage
# ---------------------
FROM python:3.11-slim AS runtime

# Set env vars
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FLASHRANK_CACHE_DIR=/tmp/flashrank

# Create same non-root user in the runtime image
RUN groupadd --system appuser && \
    useradd --system -g appuser -m -s /bin/bash appuser

WORKDIR /app

# Copy installed packages and app from builder
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /app /app

# Copy only needed runtime files
COPY app ./app
COPY scripts ./scripts
COPY supabase ./supabase
COPY .env.example .env.example

# Switch to non-root user
USER appuser

# Expose the port (default 8000; Render/HF overrides with PORT env var)
EXPOSE 8000

# Use shell-form CMD so $PORT expands at runtime.
# The PORT env var is set by the host (Render/HF) and defaults to 8000.
# Recommended: set PORT=7860 for Hugging Face Spaces.
# We use `python -m uvicorn` so the package is found via the installed site-packages.
CMD python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT}