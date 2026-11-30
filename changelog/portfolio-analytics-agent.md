# Ticket: Deliver the portfolio analytics agent

**Status:** Complete  
**Date:** 2026-11-30

## Changes

- Build the canonical SQLite database automatically from the supplied schema and CSV data.
- Add a read-only SQL query tool with single-statement and mutation safeguards.
- Add an equity-only sector exposure calculator that excludes bond holdings.
- Add a Gemini tool router configured exclusively through `api/.env`.
- Add deterministic handling and a result-based evaluator for all supplied ground-truth questions.
- Add a CLI and a FastAPI service with health and question endpoints.
- Replace the Vite starter with a responsive Tailwind-utilities-only analytics interface.
- Add backend tests, environment documentation, run commands, and secret/database ignore rules.
- Support launching the API directly from `api/` as `main:app` as well as from the project root as `api.main:app`.
- Handle sheet/table/dataset inventory questions locally and normalize common Gemini tool-name aliases.
- Group the supplied schema, evaluation JSON, and original brief under `ground-truths/`; update runtime paths and add a project-focused root README.
- Add `VITE_API_URL` configuration for browser requests and the Vite development proxy, with matching CORS defaults and setup documentation.

## Acceptance checks

- `python -m api.evaluate` passes all ten ground-truth cases.
- `pytest api/tests -q` passes.
- `npm run lint` passes.
- `npm run build` passes.
- `GET /api/health` returns `{"status":"ok"}`.
