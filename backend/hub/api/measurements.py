"""Measurement endpoints — bench-instrument readings tied to a board point/function."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlmodel import Session, select

from hub.api.deps import get_db
from hub.data.models import Measurement, MeasurementKind

router = APIRouter(prefix="/measurements", tags=["measurements"])


class MeasurementCreate(BaseModel):
    point_label: str
    kind: MeasurementKind = MeasurementKind.READING
    value: float
    unit: str
    board_id: str | None = None
    function_id: str | None = None
    instrument: str | None = None


@router.get("", response_model=list[Measurement])
def list_measurements(board_id: str | None = None, db: Session = Depends(get_db)):
    stmt = select(Measurement).order_by(Measurement.created_at.desc())
    if board_id:
        stmt = stmt.where(Measurement.board_id == board_id)
    return db.exec(stmt).all()


@router.post("", response_model=Measurement)
def create_measurement(req: MeasurementCreate, db: Session = Depends(get_db)):
    m = Measurement(**req.model_dump())
    db.add(m)
    db.commit()
    db.refresh(m)
    return m
