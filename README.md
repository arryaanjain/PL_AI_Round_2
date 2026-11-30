# Portfolio Analytics Agent

A small full-stack AI agent for querying portfolio data in plain English. It
combines deterministic analytics, Gemini-powered text-to-SQL routing, a safe
SQLite query layer, and a React/Tailwind interface.

## What it does

- Answers natural-language questions about portfolios, holdings, securities,
  transactions, performance, and risk.
- Calculates equity sector exposure while excluding bond holdings.
- Uses deterministic queries for the supplied evaluation cases and Gemini for
  new questions.
- Restricts generated SQL to a single read-only `SELECT` or `WITH` statement.
- Exposes the agent through a CLI and a FastAPI JSON API.
- Includes an evaluator against the supplied ground-truth questions.

## Project structure

```text
.
├── api/               Python agent, SQLite loader, CLI, API, and tests
├── changelog/         Implementation ticket and acceptance record
├── data/              Canonical portfolio CSV data
├── ground-truths/     Schema, evaluation JSON, and archived README
└── ui/                React, TypeScript, Vite, and Tailwind interface
```

The runtime database is generated at `api/portfolio_database.db` on first use
and is intentionally ignored by Git.

## Prerequisites

- Python 3.10+
- Node.js 20+
- A Gemini API key from Google AI Studio for questions outside the built-in
  deterministic coverage

## Run locally

### 1. Start the API

Use the virtual environment inside `api/`; no root-level environment is needed.

```bash
cd api
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Set `GEMINI_API_KEY` in `api/.env`, then start FastAPI:

```bash
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

The API is available at `http://127.0.0.1:8000`, with interactive documentation
at `http://127.0.0.1:8000/docs`.

### 2. Start the UI

In a second terminal, from the project root:

```bash
cd ui
npm install
cp .env.example .env
npm run dev
```

The default `VITE_API_URL=http://127.0.0.1:8000` points the browser at the local
FastAPI service. Open `http://localhost:5173`. The Gemini key remains on the
server and must never be added to a `VITE_*` variable.

If `VITE_API_URL` is empty, the UI uses same-origin `/api` requests. During local
Vite development those requests are proxied to `http://127.0.0.1:8000` by
default. This is useful when you prefer not to make cross-origin browser calls.

## API

```text
GET  /api/health
POST /api/ask
```

Example:

```bash
curl -X POST http://127.0.0.1:8000/api/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"What are the sector exposures for the Tech Innovation Fund?"}'
```

## CLI

With `api/venv` active and the current directory set to `api/`:

```bash
python cli.py "How many portfolios do we have in total?"
python cli.py
```

The second command opens interactive mode.

## Test and evaluate

Run from `api/` with its virtual environment active:

```bash
python -m pytest tests -q
python evaluate.py
```

The evaluator reads [ground_truth_dataset.json](./ground-truths/ground_truth_dataset.json)
and compares result data rather than exact SQL wording. The source database
contract is [database_schema.sql](./ground-truths/database_schema.sql).

Frontend verification:

```bash
cd ui
npm run lint
npm run build
```

## Configuration

### API environment

Copy [api/.env.example](./api/.env.example) to `api/.env` and configure:

| Variable | Purpose | Default |
| --- | --- | --- |
| `GEMINI_API_KEY` | Server-side Google Gemini credential | Required for new questions |
| `GEMINI_MODEL` | Gemini model used for tool routing | `gemini-2.5-flash` |
| `CORS_ORIGINS` | Comma-separated allowed browser origins | `http://localhost:5173,http://127.0.0.1:5173` |

Never place the Gemini key in the UI or commit `api/.env`.

### UI environment

Copy [ui/.env.example](./ui/.env.example) to `ui/.env` and configure:

| Variable | Purpose | Default |
| --- | --- | --- |
| `VITE_API_URL` | Public FastAPI base URL, without `/api` or a trailing slash | `http://127.0.0.1:8000` |

Vite embeds `VITE_API_URL` into the browser bundle at build time. Set it to the
deployed API origin before running `npm run build`. An empty value uses
same-origin requests instead. All `VITE_*` values are public, so never store
credentials in them.

## Ground-truth materials

The supplied exercise artifacts are preserved under [ground-truths/](./ground-truths/):

- [database_schema.sql](./ground-truths/database_schema.sql) — canonical SQLite schema
- [ground_truth_dataset.json](./ground-truths/ground_truth_dataset.json) — evaluator questions and expected queries/tools
- [README.md](./ground-truths/README.md) — previous README retained for reference
