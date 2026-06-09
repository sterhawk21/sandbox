# Telemetry protocol (v0.1)

Live run output flows backend → WebSocket → frontend as a stream of JSON **envelopes**. The contract
lives in `backend/hub/core/events.py` (source of truth) and is mirrored in
`frontend/src/types/events.ts`.

## Envelope

Every frame on `WS /api/ws/runs/{run_id}`:

```json
{ "run_id": "ab12…", "seq": 7, "ts": 1733712000.12, "event": { "type": "log", "level": "INFO", "message": "…" } }
```

* `seq` is monotonic per run — the UI can detect drops or reordering.
* The server replays the buffered envelopes when a client connects, then streams live, then sends a
  terminal `state` event and closes the socket.

## Event types (discriminated on `event.type`)

| `type` | Fields | Meaning |
|---|---|---|
| `log` | `level` (`RESULT`/`INFO`/`DEBUG`/`TRACE`), `message` | A log line at an output altitude |
| `progress` | `done`, `total`, `label?` | Progress bar update |
| `data` | `name`, `encoding` (`hex`/`utf8`/`base64`), `data` | A captured payload (persistable) |
| `reading` | `name`, `value`, `unit` | A live instrument sample |
| `result` | `summary`, `fields` | The single concise headline result |
| `state` | `state` (`started`/`completed`/`error`/`cancelled`), `detail?` | Run lifecycle |

## Routing in the UI

* `result`, `data`, `reading`, and `log@RESULT` → the **Result** panel.
* `log@INFO/DEBUG/TRACE` and `progress` → the **Telemetry** panel (filtered client-side by a min
  level; the server always sends everything).

## Versioning

This is v0.1 and unstable. When the union changes, bump this doc and keep the backend Pydantic models
and the TS mirror in lockstep — the intended long-term fix is generating the TS types from the
OpenAPI schema (`openapi-typescript`) so they cannot drift.
