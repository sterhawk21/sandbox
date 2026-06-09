"""Active-run tracking and WebSocket fan-out.

Each run gets a :class:`RunSession` that:

* sequences every event into an :class:`Envelope` (monotonic ``seq``),
* keeps a replay buffer so a late WebSocket connection still sees the start,
* fans out to any number of subscriber queues (**bounded** — under backpressure we drop the
  high-frequency ``progress``/``trace`` events but never ``result``/``data``/``state``), and
* collects the run's data + result + log text so the captures API can persist them on demand.

The manager owns the asyncio task per run, so cancellation (``POST /runs/{id}/cancel``) cleanly
unwinds the runner's ``finally`` and closes transports.
"""

from __future__ import annotations

import asyncio
import uuid
from typing import Any

from hub.core.events import DataEvent, Envelope, LogEvent, ResultEvent, RunStateEvent
from hub.core.registry import ModuleRegistry
from hub.core.runner import coerce_params, drive
from hub.transports.base import TransportConfig

_SUBSCRIBER_MAXSIZE = 1000
_DROPPABLE = {"progress", "trace_log"}  # event kinds safe to drop under backpressure


class RunSession:
    def __init__(self, run_id: str, module_id: str):
        self.run_id = run_id
        self.module_id = module_id
        self.seq = 0
        self.state = "started"
        self.finished = False
        self.buffer: list[Envelope] = []
        self.subscribers: set[asyncio.Queue[Envelope | None]] = set()
        self.task: asyncio.Task | None = None
        # collected for persistence
        self.data_events: list[DataEvent] = []
        self.result: ResultEvent | None = None
        self.log_lines: list[str] = []

    def _droppable(self, env: Envelope) -> bool:
        ev = env.event
        if ev.type == "progress":
            return True
        if ev.type == "log" and ev.level == "TRACE":
            return True
        return False

    async def publish(self, event) -> None:
        env = Envelope(run_id=self.run_id, seq=self.seq, event=event)
        self.seq += 1
        self.buffer.append(env)

        # collect for persistence
        if isinstance(event, DataEvent):
            self.data_events.append(event)
        elif isinstance(event, ResultEvent):
            self.result = event
        elif isinstance(event, LogEvent):
            self.log_lines.append(f"[{event.level}] {event.message}")

        droppable = self._droppable(env)
        for q in list(self.subscribers):
            try:
                q.put_nowait(env)
            except asyncio.QueueFull:
                if not droppable:
                    # block briefly for important events rather than lose them
                    try:
                        await asyncio.wait_for(q.put(env), timeout=1.0)
                    except asyncio.TimeoutError:
                        pass

    def subscribe(self) -> asyncio.Queue[Envelope | None]:
        q: asyncio.Queue[Envelope | None] = asyncio.Queue(maxsize=_SUBSCRIBER_MAXSIZE)
        # replay buffered envelopes so a late connection sees the whole run
        for env in self.buffer:
            try:
                q.put_nowait(env)
            except asyncio.QueueFull:
                break
        self.subscribers.add(q)
        # If the run already finished, the buffer is complete — terminate the stream now so a
        # late connection doesn't block forever waiting for a sentinel that already fired.
        if self.finished:
            try:
                q.put_nowait(None)
            except asyncio.QueueFull:
                pass
        return q

    def unsubscribe(self, q: asyncio.Queue) -> None:
        self.subscribers.discard(q)

    async def close_subscribers(self) -> None:
        self.finished = True
        for q in list(self.subscribers):
            try:
                q.put_nowait(None)  # sentinel: stream finished
            except asyncio.QueueFull:
                pass


class RunManager:
    def __init__(self, registry: ModuleRegistry):
        self.registry = registry
        self.sessions: dict[str, RunSession] = {}

    def start(
        self,
        module_id: str,
        raw_params: dict[str, Any],
        transport_configs: dict[str, TransportConfig],
    ) -> RunSession:
        module_cls = self.registry.get(module_id)
        module = module_cls()
        params = coerce_params(module.meta.params, raw_params)

        run_id = uuid.uuid4().hex
        session = RunSession(run_id, module_id)
        self.sessions[run_id] = session
        session.task = asyncio.create_task(self._run(session, module, params, transport_configs))
        return session

    async def _run(self, session, module, params, transport_configs) -> None:
        await session.publish(RunStateEvent(state="started"))
        try:
            async for event in drive(module, params, transport_configs):
                await session.publish(event)
            session.state = "completed"
            await session.publish(RunStateEvent(state="completed"))
        except asyncio.CancelledError:
            session.state = "cancelled"
            await session.publish(RunStateEvent(state="cancelled"))
            raise
        except Exception as exc:  # noqa: BLE001 - surface any module error as an event
            session.state = "error"
            await session.publish(RunStateEvent(state="error", detail=str(exc)))
        finally:
            await session.close_subscribers()

    def get(self, run_id: str) -> RunSession | None:
        return self.sessions.get(run_id)

    async def cancel(self, run_id: str) -> bool:
        session = self.sessions.get(run_id)
        if session and session.task and not session.task.done():
            session.task.cancel()
            return True
        return False
