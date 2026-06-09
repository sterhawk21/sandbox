"""Serial device identify — sends an identify handshake over a serial link and reports the reply.

The most universally testable module: with a real driver this works against any Arduino/Pi that
answers an identify string over USB serial.
"""

from __future__ import annotations

from typing import Any, AsyncIterator

from hub.core.events import DataEvent, Event, LogEvent, ResultEvent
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


class SerialIdentifyModule(Module):
    meta = ModuleMeta(
        id="serial_identify",
        name="Serial Device Identify",
        category=ModuleCategory.SERIAL,
        description="Sends an identify command over serial and reports the device's response.",
        transports=[TransportRequirement(kind=TransportKind.SERIAL, name="primary")],
        params=[
            ParamSpec(
                name="command",
                label="Identify command",
                type=ParamType.STRING,
                default="?",
                help="Text sent to the device to trigger an identify reply",
            ),
            ParamSpec(
                name="read_bytes",
                label="Bytes to read",
                type=ParamType.INT,
                default=64,
                min=1,
                max=4096,
            ),
        ],
    )

    async def run(self, ctx: RunContext, params: dict[str, Any]) -> AsyncIterator[Event]:
        link = ctx.transport("primary")
        cmd = str(params["command"])
        n = int(params["read_bytes"])

        yield LogEvent(level="INFO", message=f"Sending identify command: {cmd!r}")
        yield LogEvent(level="TRACE", message=f"tx bytes: {cmd.encode().hex()}")
        await link.write(cmd.encode())

        yield LogEvent(level="DEBUG", message=f"Reading up to {n} bytes")
        reply = await link.read(n)
        yield LogEvent(level="TRACE", message=f"rx bytes: {reply.hex()}")

        text = reply.decode(errors="replace").strip()
        yield DataEvent(name="identify_reply", encoding="utf8", data=text)
        yield ResultEvent(
            summary=f"Device replied: {text}" if text else "No response from device",
            fields={"raw_hex": reply.hex(), "length": len(reply)},
        )
