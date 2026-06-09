"""Simulated transports.

Deterministic fake hardware so the entire hub is demoable — and CI-testable — with nothing plugged
in. Each returns plausible, repeatable data for its example module. Real drivers slot in behind the
exact same per-kind interface later (see ``transports/real/``).
"""

from __future__ import annotations

import asyncio

from hub.transports.base import (
    CANTransport,
    I2CTransport,
    SCPITransport,
    SerialTransport,
    SPITransport,
)


class SimulatedSerial(SerialTransport):
    """Pretends to be an Arduino-class board answering a simple identify handshake."""

    def __init__(self, **options):
        self._options = options
        self._inbox = b""

    async def open(self) -> None:
        self._inbox = b""

    async def close(self) -> None:
        self._inbox = b""

    async def write(self, data: bytes) -> None:
        await asyncio.sleep(0.01)
        text = data.strip().lower()
        if text in (b"?", b"id", b"*idn?"):
            self._inbox = b"SimBoard UNO-SIM fw=1.2.0 sn=AX12938\n"
        else:
            self._inbox = b"ERR unknown command\n"

    async def read(self, n: int, timeout: float = 1.0) -> bytes:
        await asyncio.sleep(0.01)
        out, self._inbox = self._inbox[:n], self._inbox[n:]
        return out


class SimulatedI2C(I2CTransport):
    """A bus with a fake OLED (0x3C), ADC (0x48) and RTC (0x68)."""

    _present = {0x3C, 0x48, 0x68}

    def __init__(self, **options):
        self._options = options

    async def open(self) -> None: ...

    async def close(self) -> None: ...

    async def probe(self, addr: int) -> bool:
        await asyncio.sleep(0.002)
        return addr in self._present

    async def read_reg(self, addr: int, reg: int, n: int) -> bytes:
        await asyncio.sleep(0.002)
        # deterministic pseudo-data keyed by addr+reg
        return bytes((addr + reg + i) & 0xFF for i in range(n))


class SimulatedSPI(SPITransport):
    """A fake SPI NOR flash: Winbond-like JEDEC id and a deterministic content ramp."""

    JEDEC_ID = b"\xef\x40\x18"  # Winbond, 16 Mbit

    def __init__(self, **options):
        self._options = options

    async def open(self) -> None: ...

    async def close(self) -> None: ...

    async def transfer(self, tx: bytes) -> bytes:
        await asyncio.sleep(0.002)
        if tx and tx[0] == 0x9F:  # READ JEDEC ID
            return b"\x00" + self.JEDEC_ID
        return bytes(len(tx))

    async def read_block(self, offset: int, length: int) -> bytes:
        await asyncio.sleep(0.005)
        return bytes((offset + i) & 0xFF for i in range(length))


class SimulatedCAN(CANTransport):
    """Replays a small set of frames keyed by arbitration id, modelling a board that controls a few
    functions. ``options['dead_functions']`` lets a caller simulate a *bad* card by suppressing
    specific frames — this is what powers the known-good vs under-test comparison demo."""

    # arbitration_id -> (function name, payload)
    _frames = {
        0x120: ("led_status", b"\x01"),
        0x121: ("switch_pos", b"\x02"),
        0x122: ("relay_a", b"\x01"),
        0x123: ("relay_b", b"\x01"),
        0x124: ("fan_pwm", b"\x7f"),
        0x125: ("temp_sense", b"\x19"),
        0x126: ("aux_out_1", b"\x01"),
        0x127: ("aux_out_2", b"\x01"),
    }

    def __init__(self, **options):
        self._options = options
        dead = set(options.get("dead_functions", []))
        self._queue = [
            (arb, payload)
            for arb, (fn, payload) in self._frames.items()
            if fn not in dead
        ]
        self._i = 0

    async def open(self) -> None:
        self._i = 0

    async def close(self) -> None: ...

    async def recv(self, timeout: float = 1.0) -> tuple[int, bytes] | None:
        await asyncio.sleep(0.005)
        if self._i >= len(self._queue):
            return None
        frame = self._queue[self._i]
        self._i += 1
        return frame


class SimulatedSCPI(SCPITransport):
    """A fake SCPI instrument (scope / LCR) answering *IDN? and basic measurements."""

    def __init__(self, **options):
        self._options = options
        self._n = 0

    async def open(self) -> None:
        self._n = 0

    async def close(self) -> None: ...

    async def query(self, cmd: str) -> str:
        await asyncio.sleep(0.01)
        c = cmd.strip().upper()
        if "*IDN?" in c:
            return "SimCorp,BenchSim,0,1.0"
        if "MEAS:VOLT" in c:
            self._n += 1
            return f"{3.30 + 0.01 * (self._n % 5):.4f}"
        if "MEAS:CAP" in c:
            return "0.0000102"  # ~10.2 uF
        return "0"

    async def write_cmd(self, cmd: str) -> None:
        await asyncio.sleep(0.005)
