"""Capture endpoints — persist a run's data and browse stored captures."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

from hub.api.deps import get_db, get_run_manager
from hub.data.models import Capture, CaptureRole

router = APIRouter(prefix="/captures", tags=["captures"])


class SaveCaptureRequest(BaseModel):
    run_id: str
    name: str
    role: CaptureRole = CaptureRole.ADHOC
    board_id: str | None = None
    data_event_index: int = 0  # which DataEvent from the run to persist


class AssociateBoardRequest(BaseModel):
    board_id: str


@router.get("", response_model=list[Capture])
def list_captures(board_id: str | None = None, db: Session = Depends(get_db)):
    stmt = select(Capture).order_by(Capture.created_at.desc())
    if board_id:
        stmt = stmt.where(Capture.board_id == board_id)
    return db.exec(stmt).all()


@router.get("/{capture_id}", response_model=Capture)
def get_capture(capture_id: str, db: Session = Depends(get_db)):
    capture = db.get(Capture, capture_id)
    if capture is None:
        raise HTTPException(status_code=404, detail="Unknown capture")
    return capture


@router.post("", response_model=Capture)
def save_capture(req: SaveCaptureRequest, db: Session = Depends(get_db), rm=Depends(get_run_manager)):
    session = rm.get(req.run_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Unknown run")
    if not session.data_events:
        raise HTTPException(status_code=422, detail="Run produced no data to capture")
    if req.data_event_index >= len(session.data_events):
        raise HTTPException(status_code=422, detail="data_event_index out of range")

    data_event = session.data_events[req.data_event_index]
    meta = {"result": session.result.model_dump() if session.result else None}
    capture = Capture(
        run_id=req.run_id,
        board_id=req.board_id,
        module_id=session.module_id,
        role=req.role,
        name=req.name,
        encoding=data_event.encoding,
        data=data_event.data,
        size=len(data_event.data),
        log_text="\n".join(session.log_lines),
        meta_json=json.dumps(meta),
    )
    db.add(capture)
    db.commit()
    db.refresh(capture)
    return capture


@router.post("/{capture_id}/board", response_model=Capture)
def associate_board(capture_id: str, req: AssociateBoardRequest, db: Session = Depends(get_db)):
    capture = db.get(Capture, capture_id)
    if capture is None:
        raise HTTPException(status_code=404, detail="Unknown capture")
    capture.board_id = req.board_id
    db.add(capture)
    db.commit()
    db.refresh(capture)
    return capture
