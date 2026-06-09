"""I2C bus scanner — probes every 7-bit address and reports which devices ACK.

A compact reference module: notice it calls ``bus.probe(addr)`` without caring whether the bus is
real or simulated, and it emits both the concise RESULT and verbose DEBUG/TRACE telemetry.
"""

from __future__ import annotations

from typing import Any, AsyncIterator

from hub.core.events import DataEvent, Event, LogEvent, ProgressEvent, ResultEvent
from hub.core.module_base import (
    Module,
    ModuleCategory,
    ModuleMeta,
    ParamSpec,
    ParamType,
    RunContext,
    TransportKind,
    TransportRequirement,
)


class I2CScannerModule(Module):
    meta = ModuleMeta(
        id="i2c_scanner",
        name="I2C Bus Scanner",
        category=ModuleCategory.BUS,
        description="Probes every 7-bit I2C address and reports which devices acknowledge.",
        transports=[TransportRequirement(kind=TransportKind.I2C, name="primary")],
        params=[
            ParamSpec(
                name="start_addr",
                label="Start address",
                type=ParamType.HEX,
                default=0x03,
                min=0x00,
                max=0x77,
                help="First 7-bit address to probe (hex ok, e.g. 0x03)",
            ),
            ParamSpec(
                name="end_addr",
                label="End address",
                type=ParamType.HEX,
                default=0x77,
                min=0x00,
                max=0x77,
            ),
            ParamSpec(
                name="bus_khz",
                label="Bus speed (kHz)",
                type=ParamType.ENUM,
                choices=["100", "400"],
                default="100",
            ),
        ],
    )

    async def run(self, ctx: RunContext, params: dict[str, Any]) -> AsyncIterator[Event]:
        bus = ctx.transport("primary")
        start, end = int(params["start_addr"]), int(params["end_addr"])
        total = end - start + 1
        yield LogEvent(
            level="INFO",
            message=f"Scanning 0x{start:02X}..0x{end:02X} at {params['bus_khz']} kHz",
        )

        found: list[int] = []
        for i, addr in enumerate(range(start, end + 1)):
            yield LogEvent(level="TRACE", message=f"probe 0x{addr:02X}")
            if await bus.probe(addr):
                found.append(addr)
                yield LogEvent(level="DEBUG", message=f"ACK at 0x{addr:02X}")
            yield ProgressEvent(done=i + 1, total=total, label=f"0x{addr:02X}")

        yield DataEvent(name="address_map", encoding="hex", data=bytes(found).hex())
        yield ResultEvent(
            summary=f"Found {len(found)} device(s): "
            + ", ".join(f"0x{a:02X}" for a in found),
            fields={"count": len(found), "addresses": [f"0x{a:02X}" for a in found]},
        )
