"""The module (tool) contract.

Every tool in the hub is a self-contained, independently-editable module that lives in its own
directory under ``hub/modules/`` and is auto-discovered at startup. A module declares:

* **metadata** — id, name, category, description (what the UI lists);
* a **typed parameter schema** (:class:`ParamSpec`) the UI renders into a form automatically;
* its **transport requirements** — what kind of hardware link it needs; and
* an async **``run()``** that *yields a stream of* :class:`~hub.core.events.Event`.

Hard rule for module authors: emit telemetry by ``yield``-ing events. Do not mix ``yield`` with a
side-channel ``emit()`` callback in the same ``run()`` or events interleave out of order. See
``docs/module-authoring.md``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from enum import Enum
from typing import TYPE_CHECKING, Any, AsyncIterator

from pydantic import BaseModel, Field

from hub.core.events import Event

if TYPE_CHECKING:
    from hub.transports.base import Transport


class ParamType(str, Enum):
    STRING = "string"
    INT = "int"
    FLOAT = "float"
    BOOL = "bool"
    ENUM = "enum"
    HEX = "hex"  # rendered as a monospace hex input in the UI


class ParamSpec(BaseModel):
    """One configurable parameter. The UI renders an input from this; the backend validates against
    it before a run starts."""

    name: str
    label: str
    type: ParamType
    required: bool = True
    default: Any | None = None
    help: str | None = None
    # Validation hints honored by both the form and the backend.
    min: float | None = None
    max: float | None = None
    choices: list[str] | None = None  # for ENUM


class TransportKind(str, Enum):
    SERIAL = "serial"
    I2C = "i2c"
    SPI = "spi"
    CAN = "can"
    SCPI = "scpi"


class TransportRequirement(BaseModel):
    kind: TransportKind
    name: str = "primary"  # modules may require more than one link
    optional: bool = False


class ModuleCategory(str, Enum):
    SERIAL = "serial"
    MEMORY = "memory"
    BUS = "bus"
    INSTRUMENT = "instrument"
    AUTOMOTIVE = "automotive"


class ModuleMeta(BaseModel):
    id: str  # stable, unique, e.g. "i2c_scanner"
    name: str
    category: ModuleCategory
    description: str
    version: str = "0.1.0"
    transports: list[TransportRequirement] = Field(default_factory=list)
    params: list[ParamSpec] = Field(default_factory=list)


class RunContext:
    """Handed to ``run()``. Gives a module its resolved transports. The hub owns the transport
    lifecycle (open/close), so modules never deal with real-vs-simulated selection."""

    def __init__(self, transports: dict[str, "Transport"]):
        self._transports = transports

    def transport(self, name: str = "primary") -> "Transport":
        return self._transports[name]


class Module(ABC):
    """Base class every tool implements.

    Subclasses set the ``meta`` class attribute and implement ``run``. The registry discovers any
    ``Module`` subclass that defines ``meta``.
    """

    meta: ModuleMeta

    @abstractmethod
    def run(self, ctx: RunContext, params: dict[str, Any]) -> AsyncIterator[Event]:
        """Async generator yielding telemetry events. The RESULT is itself an emitted event; this
        method does not return a value. Must be cancellation-safe (tolerate ``CancelledError``
        mid-loop)."""
        ...
