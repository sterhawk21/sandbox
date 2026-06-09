# Architecture

```
Browser (React/TS UI)  ──HTTP REST──>  FastAPI backend ("hub agent")  ──>  Module registry
        │                                      │                                  │
        └────────── WebSocket (live telemetry) ┘                          Transport layer
                                                                          (Serial/I2C/SPI/CAN/
                                                                           SCPI + Simulated)
                                               │
                                          SQLite (Boards, Captures, Measurements, Comparisons)
```

## Components

| Layer | Where | Responsibility |
|---|---|---|
| Module framework | `backend/hub/core/module_base.py`, `registry.py` | The tool contract + auto-discovery |
| Telemetry | `backend/hub/core/events.py` | Discriminated-union event stream + `Envelope` |
| Run orchestration | `backend/hub/core/runner.py`, `run_manager.py` | Param coercion, transport lifecycle, queue fan-out |
| Transports | `backend/hub/transports/` | `Transport` interface + simulated impls; real drivers later |
| Data | `backend/hub/data/` | SQLModel models + engine |
| API | `backend/hub/api/` | REST + WebSocket surface under `/api` |
| UI | `frontend/src/` | Module browser, dynamic forms, dual-level output, catalog |

## Key design decisions

**Pydantic is the single contract.** Param schemas, telemetry events, and data records are Pydantic
models. The backend emits JSON Schema (for forms) and discriminated-union JSON (for events). The
frontend mirrors these in `src/types/` — hand-written today; the intended next step is generating
them from the OpenAPI spec with `openapi-typescript` so they can't drift.

**Modules yield events; the hub owns everything else.** A module is an async generator that `yield`s
typed events. It never opens/closes transports, never touches persistence, never selects
real-vs-simulated hardware. The runner opens declared transports, drives `run()`, and closes them in
a `finally` (including on cancel). This is what keeps modules editable in isolation.

**Transports are async by contract.** Real drivers (pyserial, smbus2, spidev, python-can, pyvisa) are
blocking and must be wrapped with `asyncio.to_thread` so they don't stall the event loop. The
simulated transports are async-native. Module code is identical either way.

## Remote / multi-user roadmap

The local-agent shape is deliberately one clean API boundary away from a hosted product:

* **Auth seam.** `backend/hub/api/deps.py::get_current_user` is a stub returning a fixed local user.
  Every protected route already depends on it, so enabling real auth changes only that function's
  body — no route signatures move.
* **DB portability.** SQLModel/SQLAlchemy means SQLite → Postgres is a one-line `HUB_DB_URL` change.
  All primary keys are UUIDs and every row has `created_at`, so a local DB can later be merged into a
  shared server catalog without id collisions. The natural next columns are `origin` + `synced_at`
  for push-to-catalog.
* **Agent vs server separation.** Today the hardware agent and the UI/catalog server are the same
  process, but they stay *logically* separable: `transports/` (hardware) and `data/` (catalog) must
  not import each other, and all hardware access stays behind the REST/WS API (no local shortcut
  path). When hosting, a thin local agent keeps the transports while the server keeps the UI +
  catalog.

## Things to get right when real hardware lands

* **WebSocket flooding.** Per-byte TRACE on a multi-MB SPI dump will melt the socket. Send bulk reads
  as a single `DataEvent` (chunked with progress, as `spi_flash_reader` already does) and rate-limit
  or sample TRACE.
* **Backpressure.** Subscriber queues are bounded (`run_manager.py`); under pressure we drop the
  high-frequency `progress`/`TRACE` events but never `result`/`data`/`state`.
* **Cancellation.** Real drivers must tolerate `CancelledError` mid-transaction and not leave a bus
  half-clocked. The runner already guarantees `close()` on cancel.
* **Module trust.** Auto-importing every file under `modules/` runs arbitrary code at startup. Fine
  for local/personal use; a multi-user/hosted deployment must vet or sandbox modules before this
  becomes a supply-chain surface.
