"""Persistence models (SQLModel).

Shaped around the flagship workflow — comparing a known-good board against a bad one — while staying
general. Design notes baked in for the future local->server sync:

* **UUID primary keys** everywhere, so merging a local DB into a shared server never collides on
  autoincrement ids.
* ``created_at`` timestamps on every row.
* JSON metadata blobs (``meta_json`` / ``result_json``) for forward-compatible extra fields.

A ``synced_at`` / ``origin`` column is the natural next addition when the push-to-catalog feature
lands (see docs/architecture.md).

Note: this module intentionally does *not* use ``from __future__ import annotations`` — SQLModel
needs the relationship annotations evaluated eagerly to wire up the mappers.
"""

from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4

from sqlmodel import Field, Relationship, SQLModel


def _uuid() -> str:
    return uuid4().hex


def _now() -> datetime:
    return datetime.now(timezone.utc)


class CaptureRole(str, Enum):
    REFERENCE = "reference"  # known-good baseline
    UNDER_TEST = "under_test"  # the suspect board
    ADHOC = "adhoc"


class FunctionStatus(str, Enum):
    OK = "ok"
    DEAD = "dead"
    UNKNOWN = "unknown"


class MeasurementKind(str, Enum):
    CAPACITANCE = "capacitance"
    RESISTANCE = "resistance"
    CONTINUITY = "continuity"
    VOLTAGE = "voltage"
    READING = "reading"


class Board(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    name: str
    manufacturer: str | None = None
    model: str | None = None
    board_type: str | None = None  # "ECU", "EC", "motherboard", ...
    can_address: int | None = None  # the card's CAN address, when applicable
    notes: str | None = None
    created_at: datetime = Field(default_factory=_now)

    functions: list["BoardFunction"] = Relationship(back_populates="board")
    captures: list["Capture"] = Relationship(back_populates="board")


class BoardFunction(SQLModel, table=True):
    """One of the outputs/functions a board controls (e.g. the ~8 a CAN card drives). The status
    column makes a bad card's dead outputs first-class, queryable data."""

    id: str = Field(default_factory=_uuid, primary_key=True)
    board_id: str = Field(foreign_key="board.id")
    name: str
    kind: str | None = None  # "led", "relay", "pwm", ...
    expected: str | None = None  # expected value/behaviour, free text
    status: FunctionStatus = FunctionStatus.UNKNOWN

    board: Board | None = Relationship(back_populates="functions")


class RunRecord(SQLModel, table=True):
    """Audit trail of each module execution."""

    id: str = Field(default_factory=_uuid, primary_key=True)
    module_id: str
    params_json: str | None = None
    transport_json: str | None = None
    state: str = "started"  # started|completed|error|cancelled
    started_at: datetime = Field(default_factory=_now)
    finished_at: datetime | None = None


class Capture(SQLModel, table=True):
    """A stored read — raw bytes plus provenance. ``role`` tags it as the known-good baseline or the
    board under test, which is what the comparison workflow keys off."""

    id: str = Field(default_factory=_uuid, primary_key=True)
    run_id: str | None = None
    board_id: str | None = Field(default=None, foreign_key="board.id")
    module_id: str
    role: CaptureRole = CaptureRole.ADHOC
    name: str
    encoding: str = "hex"
    data: str  # payload stored in the declared encoding
    size: int = 0
    log_text: str | None = None  # captured verbose telemetry, for provenance
    meta_json: str | None = None
    created_at: datetime = Field(default_factory=_now)

    board: Board | None = Relationship(back_populates="captures")


class Measurement(SQLModel, table=True):
    """A bench-instrument reading tied to a specific board point/function (LCR cap value, buzz-out
    continuity, scope voltage, ...)."""

    id: str = Field(default_factory=_uuid, primary_key=True)
    board_id: str | None = Field(default=None, foreign_key="board.id")
    function_id: str | None = Field(default=None, foreign_key="boardfunction.id")
    point_label: str  # "C12", "pin 3 of J4", ...
    kind: MeasurementKind = MeasurementKind.READING
    value: float
    unit: str
    instrument: str | None = None
    created_at: datetime = Field(default_factory=_now)


class Comparison(SQLModel, table=True):
    """A diff between a reference capture and a test capture; ``result_json`` holds the computed
    differences (e.g. CAN arbitration ids present on the good card but missing on the bad one)."""

    id: str = Field(default_factory=_uuid, primary_key=True)
    reference_capture_id: str = Field(foreign_key="capture.id")
    test_capture_id: str = Field(foreign_key="capture.id")
    result_json: str | None = None
    created_at: datetime = Field(default_factory=_now)
