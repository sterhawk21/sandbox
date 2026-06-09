"""CAN bus reader — the flagship module.

Sniffs CAN frames and groups them by arbitration id (which, on the user's cards, maps to a board
function/output). The capture it produces is meant to be saved with a ``role`` of *reference*
(known-good card) or *under_test* (suspect card); the comparison workflow then diffs the two to show
which arbitration id / function is missing or changed on the bad card.

Against the simulated transport you can model a bad card via the transport option
``dead_functions`` (e.g. ``{"options": {"dead_functions": ["aux_out_2"]}}``).
"""

from __future__ import annotations

import json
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


class CANReaderModule(Module):
    meta = ModuleMeta(
        id="can_reader",
        name="CAN Bus Reader",
        category=ModuleCategory.AUTOMOTIVE,
        description="Sniffs CAN frames, grouped by arbitration id, for known-good vs bad comparison.",
        transports=[TransportRequirement(kind=TransportKind.CAN, name="primary")],
        params=[
            ParamSpec(name="max_frames", label="Max frames", type=ParamType.INT, default=64,
                      min=1, max=100000),
            ParamSpec(name="timeout_s", label="Per-frame timeout (s)", type=ParamType.FLOAT,
                      default=0.5, min=0.01, max=10.0),
        ],
    )

    async def run(self, ctx: RunContext, params: dict[str, Any]) -> AsyncIterator[Event]:
        bus = ctx.transport("primary")
        max_frames = int(params["max_frames"])
        timeout = float(params["timeout_s"])

        yield LogEvent(level="INFO", message=f"Sniffing up to {max_frames} CAN frames")
        by_id: dict[int, list[str]] = {}
        count = 0
        while count < max_frames:
            frame = await bus.recv(timeout=timeout)
            if frame is None:
                yield LogEvent(level="DEBUG", message="No more frames (timeout)")
                break
            arb, payload = frame
            by_id.setdefault(arb, []).append(payload.hex())
            count += 1
            yield LogEvent(level="TRACE", message=f"0x{arb:03X}  {payload.hex()}")
            yield ProgressEvent(done=count, total=max_frames, label=f"0x{arb:03X}")

        # Persistable, diff-friendly summary: arbitration ids and their observed payloads.
        summary_map = {f"0x{arb:03X}": payloads for arb, payloads in sorted(by_id.items())}
        yield DataEvent(
            name="can_frame_map",
            encoding="utf8",
            data=json.dumps(summary_map),
        )
        yield ResultEvent(
            summary=f"Captured {count} frame(s) across {len(by_id)} arbitration id(s)",
            fields={
                "frame_count": count,
                "arbitration_ids": [f"0x{arb:03X}" for arb in sorted(by_id)],
            },
        )
