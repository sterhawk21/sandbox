"""Telemetry event contract.

Modules emit a *stream* of these typed events instead of returning a single value. The events are
a discriminated union on the ``type`` field, so both the backend and the (hand-mirrored) frontend
can exhaustively narrow on it. Everything that travels over the WebSocket is wrapped in an
:class:`Envelope` carrying a monotonic ``seq`` so the UI can detect drops or reordering.

Two output altitudes share one stream:

* ``RESULT`` log + :class:`ResultEvent` + :class:`DataEvent` + :class:`ReadingEvent` -> the concise
  "what you came for" view.
* ``INFO`` / ``DEBUG`` / ``TRACE`` logs + :class:`ProgressEvent` -> the deep debug telemetry view.

The server always streams *everything*; verbosity filtering happens client-side so changing the
level never requires re-running a tool.
"""

from __future__ import annotations

import time
from typing import Annotated, Any, Literal, Union

from pydantic import BaseModel, Field

LogLevel = Literal["RESULT", "INFO", "DEBUG", "TRACE"]


class LogEvent(BaseModel):
    type: Literal["log"] = "log"
    level: LogLevel
    message: str


class ProgressEvent(BaseModel):
    type: Literal["progress"] = "progress"
    done: int
    total: int
    label: str | None = None


class DataEvent(BaseModel):
    """A raw captured payload — shown in the result view and offered for "Save as capture"."""

    type: Literal["data"] = "data"
    name: str
    encoding: Literal["hex", "utf8", "base64"] = "hex"
    data: str


class ReadingEvent(BaseModel):
    """A live instrument sample (scope / LCR / voltage)."""

    type: Literal["reading"] = "reading"
    name: str
    value: float
    unit: str


class ResultEvent(BaseModel):
    """The single concise headline result for a run."""

    type: Literal["result"] = "result"
    summary: str
    fields: dict[str, Any] = Field(default_factory=dict)


class RunStateEvent(BaseModel):
    type: Literal["state"] = "state"
    state: Literal["started", "completed", "error", "cancelled"]
    detail: str | None = None


Event = Annotated[
    Union[LogEvent, ProgressEvent, DataEvent, ReadingEvent, ResultEvent, RunStateEvent],
    Field(discriminator="type"),
]


class Envelope(BaseModel):
    """What actually goes over the wire: a sequenced, timestamped event for one run."""

    run_id: str
    seq: int
    ts: float = Field(default_factory=time.time)
    event: Event
