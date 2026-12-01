"""
Minimal FastAPI backend for the Self+Web RAG agent.

No auth, no guardrails, no Logfire, no complex database.
Just serves the RAG agent via a single /query endpoint and a simple chat UI.
"""
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.config import settings
from app.api.routes_chat import router as chat_router


app = FastAPI(title="Self+Web RAG Agent")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router)


@app.get("/")
def home():
    return {"message": "Self+Web RAG Agent API is live. POST /query to ask a question."}


@app.get("/health")
def health():
    return {"status": "ok"}
