"""Transport factory.

Maps a :class:`TransportConfig` to a concrete transport instance. Today only the simulated family
is wired; real drivers register here once implemented, keyed by ``(kind, simulated=False)``.
"""

from __future__ import annotations

from hub.config import settings
from hub.transports.base import Transport, TransportConfig
from hub.transports.simulated import (
    SimulatedCAN,
    SimulatedI2C,
    SimulatedSCPI,
    SimulatedSerial,
    SimulatedSPI,
)

_SIMULATED = {
    "serial": SimulatedSerial,
    "i2c": SimulatedI2C,
    "spi": SimulatedSPI,
    "can": SimulatedCAN,
    "scpi": SimulatedSCPI,
}


def build_transport(config: TransportConfig) -> Transport:
    simulated = config.simulated or settings.simulate_hardware
    if not simulated:
        raise NotImplementedError(
            f"Real '{config.kind}' transport is not implemented yet. "
            "Install the 'hardware' extra and add a driver under hub/transports/real/."
        )
    try:
        cls = _SIMULATED[config.kind]
    except KeyError as exc:
        raise ValueError(f"Unknown transport kind: {config.kind!r}") from exc
    return cls(**config.options)
