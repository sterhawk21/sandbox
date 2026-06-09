# CLAUDE.md

Repo conventions for working in this codebase.

## What this is

A modular hardware **tool connector hub**: a local Python agent (FastAPI) that runs self-contained
"tool" modules against hardware, plus a React/TS web UI. Tools stream typed telemetry shown at two
altitudes (concise Result + verbose Telemetry). Everything currently runs on **simulated**
transports — no real hardware needed. See `README.md` and `docs/`.

## Project map

- `backend/hub/core/` — the load-bearing contracts: `events.py` (telemetry union),
  `module_base.py` (tool contract), `registry.py` (auto-discovery), `runner.py` + `run_manager.py`
  (orchestration + WS fan-out).
- `backend/hub/transports/` — `base.py` (interface), `simulated.py` (fake hardware). Real drivers go
  in `real/` and register in `registry.py`.
- `backend/hub/modules/<name>/module.py` — one tool each, auto-discovered. See
  `docs/module-authoring.md`.
- `backend/hub/data/` — SQLModel models + db. `backend/hub/api/` — REST + WS routes.
- `frontend/src/` — `types/` mirror the backend Pydantic models; `store/runStore.ts` holds the live
  event stream; `components/` are the UI panels.

## Conventions

- **Pydantic/SQLModel is the contract.** When you change an event or model, update both the backend
  model and its TS mirror in `frontend/src/types/`.
- **Modules `yield` events** and never manage transports or persistence (the hub does).
- `backend/hub/data/models.py` intentionally omits `from __future__ import annotations` — SQLModel
  needs the relationship annotations evaluated eagerly.
- `start_run` and other routes that schedule asyncio tasks must be `async def`.

## Commands

```bash
cd backend && source .venv/bin/activate && pytest      # backend tests
cd frontend && npm run build                            # frontend typecheck + build
./scripts/dev.sh                                        # run both dev servers
```

Do not commit `backend/hub.db`, `.venv/`, or `node_modules/` (see `.gitignore`).
