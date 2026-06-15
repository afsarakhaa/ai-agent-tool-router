"""Pydantic request/response models for the API."""

from typing import Literal, Optional

from pydantic import BaseModel, Field

# The tools the router can dispatch to. "unknown" is reserved for the error case.
ToolName = Literal["weather", "math", "llm", "unknown"]


class QueryRequest(BaseModel):
    """Body of a POST /query request."""

    query: str = Field(
        ...,
        min_length=1,
        description="The user's natural-language query.",
        examples=["What's the weather today in Paris?"],
    )
    stream: bool = Field(
        False,
        description="If true, POST /query responds with Server-Sent Events "
        "(meta/delta/done) instead of a single JSON object.",
    )


class QueryResponse(BaseModel):
    """Structured response returned by POST /query.

    On success, ``result`` holds the tool output and ``error`` is omitted.
    On failure, ``tool_used`` is ``"unknown"`` and ``error`` carries a
    friendly message. ``reasoning`` is a short explanation of why the router
    chose ``tool_used`` (omitted on the error path).
    """

    query: str
    tool_used: ToolName
    reasoning: Optional[str] = None
    result: Optional[str] = None
    error: Optional[str] = None
