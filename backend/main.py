"""FastAPI application entry point.

Wires the intent router and the three tools behind ``POST /query`` and exposes
``GET /health``. ``POST /query`` returns a single structured JSON object by
default, or a Server-Sent Events stream (meta -> delta... -> done) when the
request sets ``"stream": true`` — the UI uses that for its live-typing effect.
CORS is enabled so the frontend can call the API directly.
"""

import json
import os
from pathlib import Path

from dotenv import load_dotenv

# Load backend/.env regardless of the working directory the server starts in.
# Real environment variables (e.g. from docker-compose) take precedence.
load_dotenv(Path(__file__).resolve().parent / ".env")

from fastapi import FastAPI  # noqa: E402  (import after env is loaded)
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.responses import StreamingResponse  # noqa: E402

from models import QueryRequest, QueryResponse  # noqa: E402
from router import route  # noqa: E402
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


async def _resolve(query: str):
    """Decide the effective tool + reasoning, pre-computing non-LLM results.

    Returns ``(tool_used, reasoning, result)`` where ``result`` is the final
    text for math/weather, or ``None`` when the answer should come from the LLM
    — either because the query routed to ``llm``, or because it routed to
    ``math`` but nothing was calculable (graceful escalation).
    """
    routing = await route(query)

    if routing.intent == "math":
        # Deterministic patterns first, then an LLM-normalized expression (still
        # computed by SymPy) so any phrasing works; escalate only if neither
        # yields something calculable.
        result = math_tool.evaluate(query)
        if result is None:
            result = await math_tool.evaluate_llm(query)
        if result is not None:
            return "math", routing.reasoning, result
        return (
            "llm",
            "No calculable expression found — answered with the general LLM.",
            None,
        )

    if routing.intent == "weather":
        return "weather", routing.reasoning, await weather.run(query)

    return "llm", routing.reasoning, None


def _sse(event: str, data: dict) -> str:
    """Format a single Server-Sent Event."""
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


@app.get("/")
async def root():
    """Friendly landing payload pointing at the docs."""
    return {"service": "AI Agent Tool Router", "docs": "/docs", "health": "/health"}


@app.get("/health")
async def health():
    """Liveness probe used by the frontend and Docker healthcheck."""
    return {"status": "ok"}


@app.post("/query", response_model=QueryResponse, response_model_exclude_none=True)
async def handle_query(payload: QueryRequest):
    """Classify the query, run the matching tool, and return the result.

    Returns a structured JSON object by default. When the request body sets
    ``"stream": true``, responds with Server-Sent Events (meta/delta/done).
    """
    query = payload.query.strip()

    if payload.stream:
        return StreamingResponse(
            _event_stream(query),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    try:
        tool_used, reasoning, result = await _resolve(query)
        if result is None:  # LLM path (routed or escalated)
            result = await llm_tool.run(query)
        return QueryResponse(
            query=query,
            tool_used=tool_used,
            reasoning=reasoning,
            result=result,
        )
    except Exception:
        return QueryResponse(
            query=query,
            tool_used="unknown",
            result=None,
            error="Could not process your query. Please try again.",
        )


async def _event_stream(query: str):
    """SSE generator: a meta event, then text delta(s), then done.

    The LLM path streams token-by-token; math/weather send a single delta.
    """
    try:
        tool_used, reasoning, result = await _resolve(query)
        yield _sse("meta", {"tool_used": tool_used, "reasoning": reasoning})
        if result is not None:
            yield _sse("delta", {"text": result})
        else:  # LLM path (routed or escalated) -> stream tokens
            async for token in llm_tool.stream_run(query):
                yield _sse("delta", {"text": token})
        yield _sse("done", {})
    except Exception:
        yield _sse("error", {"error": "Could not process your query. Please try again."})
        yield _sse("done", {})
