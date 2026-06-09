"""Instrument reader — talks SCPI to a bench instrument (oscilloscope / LCR meter) and streams live
sample readings.

Demonstrates the ``ReadingEvent`` stream that powers the UI's live gauges/sparkline, and the SCPI
transport (*IDN? + measurement queries).
"""

from __future__ import annotations

from typing import Any, AsyncIterator

from hub.core.events import Event, LogEvent, ProgressEvent, ReadingEvent, ResultEvent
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

_MEAS_CMD = {
    "voltage": ("MEAS:VOLT?", "V"),
    "capacitance": ("MEAS:CAP?", "F"),
}


class InstrumentReaderModule(Module):
    meta = ModuleMeta(
        id="instrument_reader",
        name="Instrument Reader (Scope/LCR)",
        category=ModuleCategory.INSTRUMENT,
        description="Identifies a SCPI instrument and streams a series of live measurements.",
        transports=[TransportRequirement(kind=TransportKind.SCPI, name="primary")],
        params=[
            ParamSpec(name="measurement", label="Measurement", type=ParamType.ENUM,
                      choices=["voltage", "capacitance"], default="voltage"),
            ParamSpec(name="samples", label="Samples", type=ParamType.INT, default=10,
                      min=1, max=1000),
        ],
    )

    async def run(self, ctx: RunContext, params: dict[str, Any]) -> AsyncIterator[Event]:
        inst = ctx.transport("primary")
        meas = str(params["measurement"])
        samples = int(params["samples"])
        cmd, unit = _MEAS_CMD[meas]

        idn = await inst.query("*IDN?")
        yield LogEvent(level="INFO", message=f"Connected: {idn}")

        readings: list[float] = []
        for i in range(samples):
            raw = await inst.query(cmd)
            value = float(raw)
            readings.append(value)
            yield LogEvent(level="TRACE", message=f"{cmd} -> {raw}")
            yield ReadingEvent(name=meas, value=value, unit=unit)
            yield ProgressEvent(done=i + 1, total=samples)

        avg = sum(readings) / len(readings)
        yield ResultEvent(
            summary=f"{meas}: avg {avg:.4g} {unit} over {samples} samples",
            fields={
                "instrument": idn,
                "average": avg,
                "min": min(readings),
                "max": max(readings),
                "unit": unit,
            },
        )
