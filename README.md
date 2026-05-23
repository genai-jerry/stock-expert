# Stock Research Agent

A multi-agent system that helps you decide on stock purchases based on
real-time research. You give it an industry; three cooperating agents
research the news, gauge social buzz, pull stock data, and produce a ranked
Buy / Hold / Sell recommendation.

Built with **LangGraph + LangChain + FastAPI** on the backend and
**React + Vite + Tailwind + shadcn/ui** on the frontend.

## Architecture

```
                       ┌───────────────────────────────────────────┐
                       │            Stock Expert Agent             │
                       │  (orchestrator — plans & routes each step)│
                       └───────────────────────────────────────────┘
                              │              │              │
                  ┌───────────┘              │              └──────────┐
                  ▼                          ▼                         ▼
        ┌──────────────────┐      ┌────────────────────┐    ┌──────────────────┐
        │  Research Agent  │      │ Stock Research     │    │  Recommendation  │
        │  (news + buzz)   │      │ Agent (quotes)     │    │  (final picks)   │
        └──────────────────┘      └────────────────────┘    └──────────────────┘
                │  │                      │
                ▼  ▼                      ▼
        ┌──────────┐  ┌────────┐    ┌────────────┐
        │ Web MCP  │  │ X AI   │    │ Zerodha    │
        │ (Tavily) │  │ (Grok) │    │ (Kite)     │
        └──────────┘  └────────┘    └────────────┘
```

The orchestrator can also `interrupt()` the graph to ask the user a
clarifying question (e.g. horizon + risk appetite) and resume once an answer
arrives over WebSocket.

## Quick start

### 1. Backend

```bash
cd backend
python3.11 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env          # mock mode is the default
PYTHONPATH=. .venv/bin/python -m uvicorn app.main:app --port 8000 --reload
```

Health check: <http://localhost:8000/health>.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev                   # serves on http://localhost:5174
```

Open the URL printed by Vite. Type an industry (or pick a chip), answer the
clarification question, and watch the agents work.

## Configuration

Everything is driven by environment variables — see
[`backend/.env.example`](backend/.env.example).

| Variable               | Default                          | What it does                                  |
| ---------------------- | -------------------------------- | --------------------------------------------- |
| `USE_REAL_LLM`         | `false`                          | When `true`, calls the configured LLM.        |
| `LLM_PROVIDER`         | `openrouter`                     | `openrouter` or `openai`.                     |
| `LLM_MODEL`            | `anthropic/claude-3.5-sonnet`    | Any OpenRouter model slug.                    |
| `OPENROUTER_API_KEY`   | —                                | Required when `USE_REAL_LLM=true`.            |
| `USE_REAL_TAVILY`      | `false`                          | Real web search via Tavily.                   |
| `TAVILY_API_KEY`       | —                                |                                               |
| `USE_REAL_XAI`         | `false`                          | Real X / Grok buzz.                           |
| `XAI_API_KEY`          | —                                |                                               |
| `USE_REAL_ZERODHA`     | `false`                          | Real Indian equity quotes via Kite Connect.   |
| `KITE_API_KEY`         | —                                |                                               |
| `KITE_ACCESS_TOKEN`    | —                                |                                               |

With all `USE_REAL_*` flags off (the default), the system runs end-to-end on
deterministic mocks — perfect for demos and CI. Flip any flag to `true`
**and** supply credentials to go live with that adapter; the others stay
mocked.

## How it works

1. **Stock Expert** node inspects state and emits one of:
   `clarify | research | stock_research | recommend`.
2. **Clarify** node calls `interrupt()` — the WebSocket relays the question
   to the UI and waits for an answer (`Command(resume=...)`).
3. **Research** node calls Tavily for industry news, asks the LLM to extract
   companies, then calls xAI for per-company social buzz.
4. **Stock Research** node fetches a price snapshot + 90-day history for
   each company from Zerodha.
5. **Recommend** node synthesises a ranked Buy/Hold/Sell list with
   rationales.

The graph uses a `MemorySaver` checkpointer so interrupts and resumes work
out of the box on a single backend process.

## WebSocket protocol

`GET /ws/research`

Client → Server:

```json
{ "type": "start",  "industry": "Semiconductor" }
{ "type": "answer", "text": "1 year, moderate" }
```

Server → Client (one message per event):

```json
{ "type": "step",            "node": "expert", "message": "..." }
{ "type": "industry",        "summary": "..." }
{ "type": "companies",       "items": [...] }
{ "type": "stocks",          "items": { "NVDA": {...}, ... } }
{ "type": "clarify",         "question": "..." }
{ "type": "recommendation",  "summary": "...", "picks": [...] }
{ "type": "done" }
{ "type": "error",           "message": "..." }
```

## Layout

```
Agents/
├── backend/
│   ├── app/
│   │   ├── main.py            FastAPI app + /ws/research
│   │   ├── config.py          pydantic-settings
│   │   ├── llm.py             OpenRouter + MockChatModel
│   │   ├── graph/
│   │   │   ├── builder.py     LangGraph wiring
│   │   │   ├── state.py
│   │   │   └── nodes/         expert | clarify | research | stock_research | recommend
│   │   └── tools/             web_mcp (Tavily) | xai_mcp | zerodha_mcp
│   ├── scripts/               smoke_graph.py, smoke_ws.py
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── src/
    │   ├── App.tsx
    │   ├── components/        IndustryForm, ClarificationCard, CompanyCard, RecommendationPanel, AgentTimeline, ui/*
    │   ├── hooks/             useStockResearchWs
    │   └── lib/               types, utils
    ├── index.html
    ├── tailwind.config.js
    └── vite.config.ts         proxies /ws → :8000
```

## Smoke tests

From the `backend/` directory with the venv active:

```bash
PYTHONPATH=. .venv/bin/python scripts/smoke_graph.py   # drives the graph
PYTHONPATH=. .venv/bin/python scripts/smoke_ws.py      # drives the WS API
```

Both should finish in under two seconds in mock mode.

## Disclaimer

This is a demo. Recommendations from this system are **not** investment
advice. Use it to learn about agentic architectures, not to allocate
capital.
