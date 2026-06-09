"""Run lifecycle + live telemetry.

``POST /runs`` starts a module run and returns immediately with a ``run_id``; the client then opens
``WS /ws/runs/{run_id}`` to stream the telemetry envelopes (the buffer is replayed first, so a
slightly-late connection still sees the whole run).
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field

from hub.api.deps import get_registry, get_run_manager
from hub.transports.base import TransportConfig

router = APIRouter(tags=["runs"])


class StartRunRequest(BaseModel):
    module_id: str
    params: dict[str, Any] = Field(default_factory=dict)
    # keyed by transport requirement name ("primary"); omit to default to a simulated transport
    transports: dict[str, TransportConfig] = Field(default_factory=dict)


class StartRunResponse(BaseModel):
    run_id: str


@router.post("/runs", response_model=StartRunResponse)
async def start_run(req: StartRunRequest, registry=Depends(get_registry), rm=Depends(get_run_manager)):
    if req.module_id not in registry:
        raise HTTPException(status_code=404, detail=f"Unknown module: {req.module_id}")
    try:
        session = rm.start(req.module_id, req.params, req.transports)
    except ValueError as exc:  # bad params
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return StartRunResponse(run_id=session.run_id)


@router.get("/runs/{run_id}")
def run_status(run_id: str, rm=Depends(get_run_manager)):
    session = rm.get(run_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Unknown run")
    return {"run_id": run_id, "module_id": session.module_id, "state": session.state}


@router.post("/runs/{run_id}/cancel")
async def cancel_run(run_id: str, rm=Depends(get_run_manager)):
    if not await rm.cancel(run_id):
        raise HTTPException(status_code=409, detail="Run not active")
    return {"cancelled": True}


@router.websocket("/ws/runs/{run_id}")
async def run_socket(websocket: WebSocket, run_id: str):
    rm = websocket.app.state.run_manager
    session = rm.get(run_id)
    await websocket.accept()
    if session is None:
        await websocket.close(code=4404)
        return

    queue = session.subscribe()
    try:
        while True:
            env = await queue.get()
            if env is None:  # sentinel: stream finished
                break
            await websocket.send_text(env.model_dump_json())
    except WebSocketDisconnect:
        pass
    finally:
        session.unsubscribe(queue)
