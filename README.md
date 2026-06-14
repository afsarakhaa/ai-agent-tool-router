# AI Agent Tool Router

A small full-stack app that takes a natural-language query, routes it to the
right **tool** (Weather, Math, or LLM), executes that tool, and returns a
structured response. A chat-style web UI sits on top so the routing behavior is
easy to see and demo.

This simulates the core of an AI agent architecture: **intent routing + tool
execution**.

## Tech stack

| Layer    | Technology                                   |
| -------- | -------------------------------------------- |
| Backend  | Python 3.11+, FastAPI                        |
| Frontend | React, TypeScript, Tailwind CSS, Vite        |
| LLM      | OpenRouter API (`google/gemini-flash-1.5`)   |
| Weather  | OpenWeatherMap API (free tier)               |
| Math     | Python `sympy` (no raw `eval()`)             |
| Docker   | Docker + docker-compose                      |
| Tests    | pytest (backend routing logic)               |

## Project structure

```
.
├── backend/            # FastAPI app: router, tools, API layer
│   ├── main.py         # App entry point (POST /query, GET /health, CORS)
│   ├── router.py       # Intent classification (LLM + rule-based fallback)
│   ├── models.py       # Pydantic request/response models
│   ├── tools/          # weather.py, math_tool.py, llm_tool.py
│   ├── tests/          # pytest unit tests for routing
│   └── requirements.txt
├── frontend/           # Vite + React + TS chat UI
├── .env.example        # Backend environment variables
├── docker-compose.yml  # Full-stack orchestration (added in Phase 4)
└── PRD.md              # Product requirements document
```

## Prerequisites

- Python 3.11+
- Node.js 18+ and npm
- (Optional) Docker + docker-compose

## Setup & run (local)

### Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Configure environment
cp ../.env.example .env   # then fill in your API keys

uvicorn main:app --reload --port 8000
```

The API is now available at `http://localhost:8000` (interactive docs at
`http://localhost:8000/docs`).

### Frontend

```bash
cd frontend
npm install
cp .env.example .env      # VITE_API_BASE_URL defaults to http://localhost:8000
npm run dev
```

## Environment variables

Backend (`backend/.env`, see [`.env.example`](.env.example)):

| Variable              | Required | Description                                            |
| --------------------- | -------- | ------------------------------------------------------ |
| `OPENWEATHER_API_KEY` | optional | OpenWeatherMap key. Falls back to a mock if unset.     |
| `OPENROUTER_API_KEY`  | optional | OpenRouter key for the LLM tool / LLM-based routing.   |
| `OPENROUTER_MODEL`    | optional | LLM model id (default `google/gemini-flash-1.5`).      |
| `DEFAULT_CITY`        | optional | City used when a weather query names none (default `Jakarta`). |
| `CORS_ORIGINS`        | optional | Comma-separated allowed CORS origins (default `*`, allow all). |

Frontend (`frontend/.env`):

| Variable            | Description                                  |
| ------------------- | -------------------------------------------- |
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
  "result": "It's 26°C and sunny in Paris."
}
```

### `GET /health`

```json
{ "status": "ok" }
```

## Running tests

```bash
cd backend
pytest
```

## Development phases

This project is built in phases (see `PRD.md` §10):

1. **Project setup** — structure, scaffolding, env, git.
2. **Backend core** — models, tools, router, API.
3. **Frontend** — chat UI.
4. **Docker** — containerization.
5. **Testing, polish & docs**.
