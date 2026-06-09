"""Transport abstraction.

A transport decouples *what a tool does* from *how it talks to hardware*. Modules type against the
per-kind protocols below (``I2CTransport``, ``SPITransport``, ...) and never know whether they are
driving a real bus or the simulator — the hub picks the implementation.

The interface is **async** on purpose: real drivers (pyserial / smbus2 / spidev / python-can) are
blocking and will be wrapped with ``asyncio.to_thread`` so they never stall the event loop. The
simulated transports here are async-native. Either way module code is identical.

Lifecycle (``open`` / ``close``) is owned by the hub's runner, not the module, which keeps modules
editable in isolation and centralizes device management for a future device-manager UI.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from pydantic import BaseModel, Field


class TransportConfig(BaseModel):
    kind: str
    simulated: bool = True
    options: dict = Field(default_factory=dict)  # kind-specific: port, bus_num, bitrate, resource...


class Transport(ABC):
    kind: str

    @abstractmethod
    async def open(self) -> None: ...

    @abstractmethod
    async def close(self) -> None: ...


class SerialTransport(Transport):
    kind = "serial"

    @abstractmethod
    async def write(self, data: bytes) -> None: ...

    @abstractmethod
    async def read(self, n: int, timeout: float = 1.0) -> bytes: ...


class I2CTransport(Transport):
    kind = "i2c"

    @abstractmethod
    async def probe(self, addr: int) -> bool:
        """Return True if a device ACKs at this 7-bit address."""

    @abstractmethod
    async def read_reg(self, addr: int, reg: int, n: int) -> bytes: ...


class SPITransport(Transport):
    kind = "spi"

    @abstractmethod
    async def transfer(self, tx: bytes) -> bytes: ...

    @abstractmethod
    async def read_block(self, offset: int, length: int) -> bytes: ...


class CANTransport(Transport):
    kind = "can"

    @abstractmethod
    async def recv(self, timeout: float = 1.0) -> tuple[int, bytes] | None:
        """Return ``(arbitration_id, data)`` for the next frame, or None on timeout."""


class SCPITransport(Transport):
    kind = "scpi"

    @abstractmethod
    async def query(self, cmd: str) -> str: ...

    @abstractmethod
    async def write_cmd(self, cmd: str) -> None: ...
