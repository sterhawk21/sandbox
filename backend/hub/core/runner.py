"""Run orchestration: parameter coercion + driving a module's event stream.

The runner validates/coerces incoming params against the module's :class:`ParamSpec` list, builds
and opens the declared transports, drives the module's ``run()`` async generator, and guarantees the
transports are closed afterwards (including on cancellation). It yields the module's events; the
:mod:`hub.core.run_manager` is responsible for sequencing, buffering and fan-out.
"""

from __future__ import annotations

from typing import Any, AsyncIterator

from hub.core.events import Event
from hub.core.module_base import Module, ParamSpec, ParamType, RunContext
from hub.transports.base import Transport, TransportConfig
from hub.transports.registry import build_transport


def coerce_params(specs: list[ParamSpec], raw: dict[str, Any]) -> dict[str, Any]:
    """Validate and type-coerce raw form params against the module's schema."""
    out: dict[str, Any] = {}
    for spec in specs:
        if spec.name not in raw or raw[spec.name] is None or raw[spec.name] == "":
            if spec.required and spec.default is None:
                raise ValueError(f"Missing required parameter: {spec.name!r}")
            out[spec.name] = spec.default
            continue
        value = raw[spec.name]
        try:
            if spec.type in (ParamType.INT, ParamType.HEX):
                value = int(value, 0) if isinstance(value, str) else int(value)
            elif spec.type == ParamType.FLOAT:
                value = float(value)
            elif spec.type == ParamType.BOOL:
                value = value if isinstance(value, bool) else str(value).lower() in ("1", "true", "yes", "on")
            elif spec.type == ParamType.ENUM:
                value = str(value)
                if spec.choices and value not in spec.choices:
                    raise ValueError(f"{value!r} not in {spec.choices}")
            else:
                value = str(value)
        except (ValueError, TypeError) as exc:
            raise ValueError(f"Parameter {spec.name!r}: {exc}") from exc

        if spec.min is not None and isinstance(value, (int, float)) and value < spec.min:
            raise ValueError(f"Parameter {spec.name!r} below minimum {spec.min}")
        if spec.max is not None and isinstance(value, (int, float)) and value > spec.max:
            raise ValueError(f"Parameter {spec.name!r} above maximum {spec.max}")
        out[spec.name] = value
    return out


async def drive(
    module: Module,
    params: dict[str, Any],
    transport_configs: dict[str, TransportConfig],
) -> AsyncIterator[Event]:
    """Open transports, run the module, yield its events, always close transports."""
    transports: dict[str, Transport] = {}
    try:
        for req in module.meta.transports:
            cfg = transport_configs.get(req.name)
            if cfg is None:
                if req.optional:
                    continue
                cfg = TransportConfig(kind=req.kind.value, simulated=True)
            transports[req.name] = build_transport(cfg)

        for t in transports.values():
            await t.open()

        ctx = RunContext(transports)
        async for event in module.run(ctx, params):
            yield event
    finally:
        for t in transports.values():
            try:
                await t.close()
            except Exception:  # noqa: BLE001 - close must never mask the real outcome
                pass
