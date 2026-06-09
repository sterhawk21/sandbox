# Writing a module

A module is a self-contained tool. Create a directory under `backend/hub/modules/`, drop a
`module.py` (and an empty `__init__.py`) in it, restart the backend, and it appears in the UI.

## The contract

Subclass `Module`, set the `meta` class attribute, and implement `run`:

```python
from typing import Any, AsyncIterator
from hub.core.events import Event, LogEvent, ProgressEvent, DataEvent, ResultEvent
from hub.core.module_base import (
    Module, ModuleMeta, ModuleCategory, ParamSpec, ParamType,
    RunContext, TransportKind, TransportRequirement,
)

class MyToolModule(Module):
    meta = ModuleMeta(
        id="my_tool",                       # stable, unique
        name="My Tool",
        category=ModuleCategory.BUS,
        description="What it does, in one line.",
        transports=[TransportRequirement(kind=TransportKind.I2C, name="primary")],
        params=[
            ParamSpec(name="addr", label="Address", type=ParamType.HEX, default=0x50),
        ],
    )

    async def run(self, ctx: RunContext, params: dict[str, Any]) -> AsyncIterator[Event]:
        bus = ctx.transport("primary")      # the hub already opened it
        yield LogEvent(level="INFO", message="starting")
        data = await bus.read_reg(int(params["addr"]), 0x00, 16)
        yield DataEvent(name="dump", encoding="hex", data=data.hex())
        yield ResultEvent(summary=f"Read {len(data)} bytes", fields={"bytes": len(data)})
```

## Rules

1. **Emit by `yield`-ing events.** Pick the generator style and stick to it — do **not** mix `yield`
   with a side-channel `emit()` callback in the same `run()`, or events interleave out of order.
2. **The RESULT is an event,** not a return value. Emit exactly one `ResultEvent` with the concise
   headline; put everything verbose in `LogEvent`s at `DEBUG`/`TRACE`.
3. **Never manage transports.** Call `ctx.transport(name)`; the hub opens and closes them.
4. **Be cancellation-safe.** Tolerate `CancelledError` mid-loop; don't leave hardware mid-transaction.
5. **Big payloads go in one `DataEvent`** (chunked with `ProgressEvent`s), never byte-by-byte over
   the telemetry log.

## Output altitudes

| Goes to the **Result** panel | Goes to the **Telemetry** panel |
|---|---|
| `ResultEvent`, `DataEvent`, `ReadingEvent`, `LogEvent(level="RESULT")` | `LogEvent` at `INFO`/`DEBUG`/`TRACE`, `ProgressEvent` |

Use `INFO` for the few lines a user normally wants, `DEBUG` for protocol-level detail, and `TRACE`
for per-step firehose (probes, raw bytes). The user filters verbosity in the UI; you always emit
everything.

## Transports available

`SerialTransport` (`write`/`read`), `I2CTransport` (`probe`/`read_reg`), `SPITransport`
(`transfer`/`read_block`), `CANTransport` (`recv`), `SCPITransport` (`query`/`write_cmd`). All run
against simulated implementations today (`hub/transports/simulated.py`). To add a real driver,
implement the same interface under `hub/transports/real/` (wrapping blocking calls in
`asyncio.to_thread`) and register it in `hub/transports/registry.py`.

## Testing a module

```python
from hub.core.runner import coerce_params, drive
from hub.transports.base import TransportConfig
from hub.modules.my_tool.module import MyToolModule

async def test_it():
    m = MyToolModule()
    params = coerce_params(m.meta.params, {})
    events = [e async for e in drive(m, params, {"primary": TransportConfig(kind="i2c")})]
    assert any(e.type == "result" for e in events)
```
