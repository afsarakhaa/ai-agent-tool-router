"""FastAPI application entry point.

Wires the intent router and the three tools behind ``POST /query`` and exposes
``GET /health``. CORS is enabled so the frontend can call the API directly.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load backend/.env regardless of the working directory the server starts in.
# Real environment variables (e.g. from docker-compose) take precedence.
load_dotenv(Path(__file__).resolve().parent / ".env")

from fastapi import FastAPI  # noqa: E402  (import after env is loaded)
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402

from models import QueryRequest, QueryResponse  # noqa: E402
from router import classify  # noqa: E402
from tools import llm_tool, math_tool, weather  # noqa: E402

app = FastAPI(
    title="AI Agent Tool Router",
    description="Routes a natural-language query to a weather, math, or LLM tool.",
    version="1.0.0",
)

# CORS — configurable via CORS_ORIGINS (comma-separated); defaults to allow all.
_origins = os.getenv("CORS_ORIGINS", "*").strip()
_allow_origins = ["*"] if _origins == "*" else [o.strip() for o in _origins.split(",")]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_allow_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Friendly landing payload pointing at the docs."""
    return {"service": "AI Agent Tool Router", "docs": "/docs", "health": "/health"}


@app.get("/health")
async def health():
    """Liveness probe used by the frontend and Docker healthcheck."""
    return {"status": "ok"}


@app.post("/query", response_model=QueryResponse, response_model_exclude_none=True)
async def handle_query(payload: QueryRequest) -> QueryResponse:
    """Classify the query, run the matching tool, return a structured result."""
    query = payload.query.strip()
    try:
        intent = await classify(query)
        if intent == "math":
            result = math_tool.run(query)
        elif intent == "weather":
            result = await weather.run(query)
        else:
            intent = "llm"
            result = await llm_tool.run(query)
        return QueryResponse(query=query, tool_used=intent, result=result)
    except Exception:
        return QueryResponse(
            query=query,
            tool_used="unknown",
            result=None,
            error="Could not process your query. Please try again.",
        )
