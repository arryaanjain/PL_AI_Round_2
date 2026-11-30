# Portfolio Analytics Agent

## Overview

A working Gemini-backed portfolio analytics agent with a FastAPI service, CLI,
evaluation harness, and React/Tailwind interface. Questions are answered by either
a read-only SQLite query or an equity-only sector exposure calculator.

## Quick start

Prerequisites: Python 3.10+ and Node.js 20+.

```bash
# Terminal 1: start inside the API directory
cd api
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Keep secrets server-side. Add your Google AI Studio key to .env.
cp .env.example .env

# Creates and loads SQLite automatically
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000

# Terminal 2: UI (from the project root)
cd ui
npm install
npm run dev
```

Open `http://localhost:5173`. The ten supplied evaluation questions work without
an external request; `GEMINI_API_KEY` enables new natural-language questions.
The key is read only by the Python API and is never sent to the UI.

## CLI and evaluation

Run these commands inside `api/` with its `venv` active:

```bash
python cli.py "What are the sector exposures for the Tech Innovation Fund?"
python cli.py
python evaluate.py
pytest tests -q
```

## Design

- `api/database.py` builds `api/portfolio_database.db` from
  `database_schema.sql` and every CSV in `data/` on first use.
- `api/agent.py` routes known analytics deterministically and uses Gemini for
  unseen questions. Gemini selects a tool; it never executes code directly.
- The SQL tool accepts one `SELECT`/`WITH` query, rejects mutation keywords and
  multiple statements, and enables SQLite query-only mode.
- The exposure tool sums `current_weight` by sector for stocks only, as required;
  bond holdings are excluded.
- `api/evaluate.py` compares result data, not wording or generated SQL text, with
  the supplied ground truth.
- `ui/src/App.tsx` uses Tailwind utility classes only. Vite proxies `/api` to the
  local FastAPI service.

## API

```text
GET  /api/health
POST /api/ask   {"question":"How many portfolios do we have in total?"}
```

API docs are available at `http://127.0.0.1:8000/docs` while the server is running.

## Data contract

The implementation treats `database_schema.sql`, the CSVs under `data/`, and
`ground_truth_dataset.json` as the canonical structure. Source data remains
unchanged; the generated SQLite file is local runtime state and is ignored by Git.
