# Tool Connector Hub

A personal, modular **hardware tool connector hub** — connect to hardware, run self-contained
"tool" modules against it, and see *deeply* informative output so you can debug the tool itself, not
just read its final answer.

It is built hobby/repair-first (Arduino/Pi, SPI flash / BIOS chips, EC chips, I2C, CAN bus, bench
instruments like scopes and LCR meters) but architected to grow into a server-hosted, multi-user
tool — eventually a paid SaaS — without a rewrite.

## Why it's shaped this way

* **Modular.** Every tool is a self-contained module in its own directory under
  `backend/hub/modules/`, auto-discovered at startup. Add a directory, restart, it appears in the UI
  — no registration boilerplate. See [docs/module-authoring.md](docs/module-authoring.md).
* **Two output altitudes.** Modules stream typed telemetry. The UI shows a concise **Result** panel
  *and* a verbose **Telemetry** panel (RESULT / INFO / DEBUG / TRACE) with client-side verbosity
  filtering — so you get more than you need, for debugging.
* **Hardware-agnostic tools.** A module calls `bus.probe(addr)` or `spi.read_block(...)` without
  knowing whether it's driving real hardware or the **simulator**. Everything here runs and demos
  with *nothing plugged in*; real drivers slot in behind the same interface later.
* **Web UI + local agent.** A local backend daemon owns the hardware; the browser UI talks to it
  over REST + WebSocket. That clean boundary is what lets the same UI later be served remotely.

## Flagship workflow: CAN bus card repair

The first real target is repairing CAN bus cards where one or two of ~8 outputs go dead. With no
schematics, you compare a **known-good** card against a **bad** one. The data model supports this
directly: boards carry a CAN address and a list of **functions/outputs** (each with a status),
captures are tagged `reference` vs `under_test`, **measurements** (LCR / continuity / voltage) attach
to specific board points, and a **Comparison** diffs two captures to surface which arbitration id /
function is missing or changed on the bad card.

## Quickstart

Two processes: the Python hub agent (backend) and the Vite dev server (frontend).

```bash
# 1. Backend (hub agent) — http://127.0.0.1:8000
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
uvicorn hub.main:app --reload

# 2. Frontend — http://localhost:5173 (proxies /api to the backend)
cd frontend
npm install
npm run dev
```

`./scripts/dev.sh` runs both together.

### Demo (no hardware required)

1. Open <http://localhost:5173>.
2. Pick **I2C Bus Scanner** from the sidebar → the form renders from the module's schema → keep
   transport **Simulated** → **Run**.
3. The **Result** panel shows `Found 3 devices: 0x3C, 0x48, 0x68`; the **Telemetry** panel streams
   TRACE probes and DEBUG ACKs. Change the verbosity dropdown — no re-run needed.
4. **CAN comparison:** run **CAN Bus Reader** once normally and **Save** it as a `reference` capture.
   Run it again — under transport options set `{"dead_functions": ["aux_out_2"]}` to simulate a bad
   card (this is set via the API; the UI defaults to a healthy card) — and Save it as `under_test`.
   In the **Catalog** tab, pick the two captures and **Compare** to see `0x127` flagged as dead.

## Tests

```bash
cd backend && source .venv/bin/activate && pytest        # backend
cd frontend && npm run build                              # frontend typecheck + build
```

## Layout

```
backend/   FastAPI hub agent: module framework, transports, telemetry, data layer  (Python)
frontend/  React + TypeScript + Vite + Tailwind UI                                  (TypeScript)
docs/      architecture, module-authoring guide, telemetry protocol
```

## Status

This is **groundwork**: the full framework + UI shell + five example modules running on simulated
transports. No real chip drivers yet — they are the next layer, and the interfaces are built to
receive them. See [docs/architecture.md](docs/architecture.md) for the roadmap and the
remote/multi-user seams.
