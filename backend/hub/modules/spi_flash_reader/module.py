"""SPI flash / BIOS reader — reads the JEDEC id and dumps a region of an SPI NOR flash.

The headline repair use case (dumping a BIOS/EC chip), scaffolded against the simulated SPI flash.
Demonstrates a bulk ``DataEvent`` plus chunked progress — the pattern real multi-MB dumps will use
so the WebSocket isn't flooded byte-by-byte.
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

# JEDEC manufacturer id -> name (tiny sample table)
_JEDEC_MFR = {0xEF: "Winbond", 0xC2: "Macronix", 0x20: "Micron", 0x01: "Spansion"}


class SPIFlashReaderModule(Module):
    meta = ModuleMeta(
        id="spi_flash_reader",
        name="SPI Flash / BIOS Reader",
        category=ModuleCategory.MEMORY,
        description="Reads the JEDEC id and dumps a region of an SPI NOR flash (BIOS/EC chips).",
        transports=[TransportRequirement(kind=TransportKind.SPI, name="primary")],
        params=[
            ParamSpec(name="offset", label="Start offset", type=ParamType.HEX, default=0x0,
                      min=0, help="Byte offset to start reading (hex ok)"),
            ParamSpec(name="length", label="Length (bytes)", type=ParamType.INT, default=256,
                      min=1, max=1 << 20),
            ParamSpec(name="chunk", label="Chunk size", type=ParamType.INT, default=64,
                      min=1, max=4096, help="Bytes per read, for progress granularity"),
        ],
    )

    async def run(self, ctx: RunContext, params: dict[str, Any]) -> AsyncIterator[Event]:
        spi = ctx.transport("primary")
        offset, length, chunk = int(params["offset"]), int(params["length"]), int(params["chunk"])

        yield LogEvent(level="INFO", message="Reading JEDEC id (0x9F)")
        idn = await spi.transfer(b"\x9f\x00\x00\x00")
        mfr, mem_type, capacity = idn[1], idn[2], idn[3]
        mfr_name = _JEDEC_MFR.get(mfr, "Unknown")
        yield LogEvent(
            level="DEBUG",
            message=f"JEDEC: mfr=0x{mfr:02X} ({mfr_name}) type=0x{mem_type:02X} cap=0x{capacity:02X}",
        )

        yield LogEvent(level="INFO", message=f"Dumping 0x{offset:X}..0x{offset + length:X}")
        data = bytearray()
        read = 0
        while read < length:
            this = min(chunk, length - read)
            block = await spi.read_block(offset + read, this)
            data.extend(block)
            read += this
            yield LogEvent(level="TRACE", message=f"read 0x{offset + read:06X} (+{this})")
            yield ProgressEvent(done=read, total=length, label=f"0x{offset + read:06X}")

        yield DataEvent(name="flash_dump", encoding="hex", data=bytes(data).hex())
        yield ResultEvent(
            summary=f"{mfr_name} flash — dumped {len(data)} bytes from 0x{offset:X}",
            fields={
                "manufacturer": mfr_name,
                "jedec_id": idn[1:].hex(),
                "bytes": len(data),
            },
        )
