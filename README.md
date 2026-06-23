# AI Agent Tool Router

A small full-stack app that takes a natural-language query, routes it to the
right **tool** (Weather, Math, or LLM), executes that tool, and returns a
structured response. A chat-style web UI sits on top so the routing behavior is
easy to see and demo.

This simulates the core of an AI agent architecture: **intent routing + tool
execution**.

## Demo

| Desktop                                     | Mobile                                    |
| ------------------------------------------- | ----------------------------------------- |
| ![Desktop UI](docs/screenshot-desktop.png)  | ![Mobile UI](docs/screenshot-mobile.png)  |

## Features

- **Flexible queries** — both intent *classification* and parameter
  *extraction* (the weather city, the math expression) are LLM-first, so
  rephrasings work without fixed templates; a deterministic keyword/regex
  layer takes over when the LLM is unavailable.
- **Weather tool** — current conditions via OpenWeatherMap (graceful labelled
  mock when no API key is set).
- **Math tool** — safe evaluation with `sympy` (never raw `eval()`).
- **LLM tool** — open-ended answers via OpenRouter.
- **Chat UI** — tool badges, loading indicator, friendly errors, Markdown +
  LaTeX math rendering (KaTeX), responsive (mobile + desktop), and conversation
  persisted to `localStorage`.
- **Consistent JSON API** with sensible error handling.
- **Live-streaming responses** — the LLM answer types in token-by-token over
  Server-Sent Events (`POST /query` with `"stream": true`); the UI shows a
  live cursor.
- **Transparent routing** — every response includes a short reason for the tool
  choice, surfaced under the badge in the UI.
- **Dockerized** full stack and **unit-tested** routing logic.

## Tech stack

| Layer    | Technology                                      |
| -------- | ----------------------------------------------- |
| Backend  | Python 3.11+, FastAPI                           |
| Frontend | React, TypeScript, Tailwind CSS, Vite           |
| LLM      | OpenRouter API (`google/gemini-2.5-flash-lite`) |
| Weather  | OpenWeatherMap API (free tier)                  |
| Math     | Python `sympy` (no raw `eval()`)                |
| Docker   | Docker + Docker Compose                         |
| Tests    | pytest (backend routing logic)                  |

## Project structure

```
.
├── backend/             # FastAPI app: router, tools, API layer
│   ├── main.py          # Entry point: POST /query, GET /health, CORS
│   ├── router.py        # Intent classification (LLM + rule-based fallback)
│   ├── models.py        # Pydantic request/response models
│   ├── tools/           # weather.py, math_tool.py, llm_tool.py
│   ├── tests/           # pytest unit tests for routing
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/            # Vite + React + TS chat UI
│   ├── src/
│   │   ├── components/  # ChatWindow, MessageBubble, ToolBadge, InputBar, …
│   │   ├── hooks/       # useChat (state + API call + persistence)
│   │   └── types/
│   ├── Dockerfile       # multi-stage build → nginx
│   └── nginx.conf
├── docker-compose.yml   # Full-stack orchestration
└── .env.example         # Backend environment variables
```

## Quick start (Docker)

The fastest way to run the whole stack:

```bash
cp .env.example backend/.env   # optional: add your API keys
docker compose up --build
```

- Frontend → http://localhost:5173
- Backend  → http://localhost:8000 (interactive docs at `/docs`)

> The app runs without any keys: the Weather tool returns a labelled mock and
> the LLM tool reports it isn't configured. Add keys to `backend/.env` to enable
> live weather and LLM answers.

## Setup & run (local)

### Prerequisites

- Python 3.11+
- Node.js 18+ and npm

### Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env        # then fill in your API keys (optional)
uvicorn main:app --reload --port 8000
```

API at `http://localhost:8000` (interactive docs at `/docs`).

### Frontend

```bash
cd frontend
npm install
cp .env.example .env           # VITE_API_BASE_URL defaults to http://localhost:8000
npm run dev
```

UI at `http://localhost:5173`.

## Environment variables

Backend (`backend/.env`, see [`.env.example`](.env.example)):

| Variable              | Required | Description                                                    |
| --------------------- | -------- | -------------------------------------------------------------- |
| `OPENWEATHER_API_KEY` | optional | OpenWeatherMap key. Falls back to a mock if unset.             |
| `OPENROUTER_API_KEY`  | optional | OpenRouter key for the LLM tool / LLM-based routing.           |
| `OPENROUTER_MODEL`    | optional | LLM model id (default `google/gemini-2.5-flash-lite`).         |
| `DEFAULT_CITY`        | optional | City used when a weather query names none (default `Jakarta`). |
| `CORS_ORIGINS`        | optional | Comma-separated allowed origins (default `*`).                 |

Frontend (`frontend/.env`):

| Variable            | Description                                         |
| ------------------- | --------------------------------------------------- |
| `VITE_API_BASE_URL` | Backend base URL (default `http://localhost:8000`). |

## API reference

### `POST /query`

Request:

```json
{ "query": "What's the weather today in Paris?" }
```

Response:

```json
{
  "query": "What's the weather today in Paris?",
  "tool_used": "weather",
  "reasoning": "Matched the weather keyword “weather”.",
  "result": "It's 26°C and sunny in Paris."
}
```

On failure, `tool_used` is `"unknown"` and an `error` field is included:

```json
{
  "query": "...",
  "tool_used": "unknown",
  "result": null,
  "error": "Could not process your query. Please try again."
}
```

### Streaming mode (`POST /query` with `"stream": true`)

For the live-typing UI, send `{"query": "...", "stream": true}` to the **same**
`/query` endpoint and it responds with Server-Sent Events instead of JSON: a
`meta` event (`tool_used` + `reasoning`), then one or more `delta` events with
text (the LLM tool streams token-by-token), then `done`:

```
event: meta
data: {"tool_used": "llm", "reasoning": "General question — no math or weather signals detected."}

event: delta
data: {"text": "The current president of France is "}

event: delta
data: {"text": "Emmanuel Macron."}

event: done
data: {}
```

### `GET /health`

```json
{ "status": "ok" }
```

## Sample inputs & outputs

| Query                             | `tool_used` | `result` (example)                                  |
| --------------------------------- | ----------- | --------------------------------------------------- |
| `What's the weather in Tokyo?`    | `weather`   | `It's 18°C and clear sky in Tokyo.`                 |
| `What is 42 * 7?`                 | `math`      | `42 * 7 = 294`                                      |
| `Calculate 15% of 200`            | `math`      | `15% of 200 = 30`                                   |
| `What is 2 to the power of 10?`   | `math`      | `2 ** 10 = 1024`                                    |
| `What is 5 / 0?`                  | `math`      | `Cannot divide by zero.`                            |
| `Who is the president of France?` | `llm`       | `The current president of France is Emmanuel Macron.` |

Weather and LLM results vary with live data; math is deterministic.

## Routing logic & query flexibility

Both **intent routing** and **parameter extraction** are LLM-first, so the app
responds to natural phrasing rather than fixed templates:

1. **Intent — LLM classifier:** the query is sent to the LLM with a strict
   prompt asking for exactly one of `weather`, `math`, or `llm`. A deterministic
   keyword/regex classifier takes over only if the LLM is unavailable; ambiguous
   queries default to the LLM tool.
2. **Weather — LLM-first city extraction:** the city is pulled from the query by
   the LLM (handles `how's Chicago's weather?`, `what's it like in São Paulo`,
   `weather where the Red Sox play`); a preposition/adjacent regex is the no-key
   fallback, and `DEFAULT_CITY` the last resort.
3. **Math — LLM-normalized, SymPy-computed:** common shapes are matched directly;
   any other phrasing (`seven times eight`, `half of 50`) is rewritten to a plain
   arithmetic expression by the LLM and then evaluated by SymPy — so
   understanding is flexible while the arithmetic stays deterministic and safe.
4. **Graceful escalation:** a query routed to math with nothing calculable falls
   back to the general LLM instead of dead-ending.

This keeps the app robust to phrasing while degrading gracefully without keys.
All tool execution lives in the backend (`backend/tools/`); the frontend only
calls the API and renders the response.

## Running tests

```bash
cd backend
pytest
```

## Edge-case handling

- No city in a weather query → falls back to `DEFAULT_CITY`.
- Division by zero / invalid expression → friendly math error message.
- Empty query → `422` (request validation).
- Unrecognized input → handled by the LLM tool.
