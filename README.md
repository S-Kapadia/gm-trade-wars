# GM Trade Wars

A hockey trade-negotiation game. You make trade offers to AI rival GMs — each with a
distinct personality — and they accept, reject, or counter.

This repo is a scaffold: the league data, trade validation/simulation, a mock
negotiation engine, the FastAPI backend, and the React frontend are all built. The
actual LLM-powered rival GMs (LangChain/LangGraph/LangSmith) are left as empty stubs
(`backend/agents.py`, `tools.py`, `rag.py`, `graph.py`, `engine.py`, `evals.py`) for you
to implement yourself.

## Prerequisites

- Python 3.11+
- Node 18+

## Backend setup

```
cd backend
python -m venv venv
venv\Scripts\activate        # on Windows; use `source venv/bin/activate` on macOS/Linux
pip install -r requirements.txt
copy .env.example .env       # on Windows; use `cp .env.example .env` on macOS/Linux
uvicorn main:app --reload --port 8000
```

Fill in your API keys in `.env` once you start writing `agents.py` / `engine.py`.

### Run tests

```
cd backend
pytest
```

### Switching off the mock engine

`backend/main.py` has a `USE_MOCK = True` constant at the top. Flip it to `False` once
`engine.py` implements `run_offer` / `run_respond` for real — the rest of the app
doesn't need to change.

## Frontend setup

```
cd frontend
npm install
npm run dev
```

Serves at `http://localhost:5173`. The backend must be running at
`http://localhost:8000` (CORS on the backend is restricted to this frontend origin; the
backend's base URL is configured in `frontend/src/config.js`).

## API contract

The game engine (`engine_mock.py` for now, `engine.py` later) exposes two functions with
this exact contract, which `backend/main.py` wraps in FastAPI routes:

```
run_offer(rival: str, text: str) -> dict
run_respond(rival: str, choice: "accept" | "decline") -> dict
```

Both return:

```json
{
  "outcome": "invalid" | "reject" | "counter" | "traded" | "declined",
  "message": "string, the rival GM's in-character reply (\"\" if none)",
  "errors": ["validation error strings, only populated for \"invalid\""],
  "give": ["asset names you would send, only populated for \"counter\"/\"traded\""],
  "receive": ["asset names you would get, only populated for \"counter\"/\"traded\""]
}
```

Flow: `run_offer` may return `"counter"` — the frontend then shows Accept/Decline and
calls `run_respond`, which returns `"traded"`, `"declined"`, or `"invalid"`.

### HTTP routes (`backend/main.py`)

| Method | Path | Body | Returns |
|---|---|---|---|
| GET | `/league` | — | `league.load()` — the full league state |
| POST | `/offer` | `{"rival": str, "text": str}` | `run_offer(rival, text)` |
| POST | `/respond` | `{"rival": str, "choice": "accept"\|"decline"}` | `run_respond(rival, choice)` |
| POST | `/reset` | — | `league.reset()` — restores `data/teams.json` from `data/teams.seed.json` |

## Manual verification checklist

With both servers running, open `http://localhost:5173` and:

- Confirm Your Team's roster, cap bar, and picks render correctly in the sidebar.
- Switch the rival dropdown between Saskatoon / Quebec / Hartford; confirm their
  rosters render and the chat clears.
- Send a few trade offers (e.g. "I'll give Marcus Doyle for Zack Pelletier") — since
  outcomes are randomized by the mock engine, retry a few times to see each of reject,
  counter (then try both Accept and Decline), and traded.
- Confirm the "GM is thinking..." state shows while waiting, the input/Offer button
  disable while loading or while a counter is pending, and that after a trade completes
  the sidebar rosters refresh.
- Click "Reset League" and confirm the roster data reverts and the chat clears.
