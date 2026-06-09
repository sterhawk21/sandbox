"""Board catalog endpoints — boards and the functions/outputs they control."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

from hub.api.deps import get_db
from hub.data.models import Board, BoardFunction, FunctionStatus

router = APIRouter(prefix="/boards", tags=["boards"])


class BoardCreate(BaseModel):
    name: str
    manufacturer: str | None = None
    model: str | None = None
    board_type: str | None = None
    can_address: int | None = None
    notes: str | None = None


class BoardUpdate(BaseModel):
    name: str | None = None
    manufacturer: str | None = None
    model: str | None = None
    board_type: str | None = None
    can_address: int | None = None
    notes: str | None = None


class FunctionCreate(BaseModel):
    name: str
    kind: str | None = None
    expected: str | None = None
    status: FunctionStatus = FunctionStatus.UNKNOWN


@router.get("", response_model=list[Board])
def list_boards(db: Session = Depends(get_db)):
    return db.exec(select(Board).order_by(Board.created_at.desc())).all()


@router.post("", response_model=Board)
def create_board(req: BoardCreate, db: Session = Depends(get_db)):
    board = Board(**req.model_dump())
    db.add(board)
    db.commit()
    db.refresh(board)
    return board


@router.get("/{board_id}", response_model=Board)
def get_board(board_id: str, db: Session = Depends(get_db)):
    board = db.get(Board, board_id)
    if board is None:
        raise HTTPException(status_code=404, detail="Unknown board")
    return board


@router.patch("/{board_id}", response_model=Board)
def update_board(board_id: str, req: BoardUpdate, db: Session = Depends(get_db)):
    board = db.get(Board, board_id)
    if board is None:
        raise HTTPException(status_code=404, detail="Unknown board")
    for key, value in req.model_dump(exclude_unset=True).items():
        setattr(board, key, value)
    db.add(board)
    db.commit()
    db.refresh(board)
    return board


@router.get("/{board_id}/functions", response_model=list[BoardFunction])
def list_functions(board_id: str, db: Session = Depends(get_db)):
    return db.exec(select(BoardFunction).where(BoardFunction.board_id == board_id)).all()


@router.post("/{board_id}/functions", response_model=BoardFunction)
def add_function(board_id: str, req: FunctionCreate, db: Session = Depends(get_db)):
    if db.get(Board, board_id) is None:
        raise HTTPException(status_code=404, detail="Unknown board")
    fn = BoardFunction(board_id=board_id, **req.model_dump())
    db.add(fn)
    db.commit()
    db.refresh(fn)
    return fn


@router.patch("/functions/{function_id}", response_model=BoardFunction)
def update_function_status(function_id: str, status: FunctionStatus, db: Session = Depends(get_db)):
    fn = db.get(BoardFunction, function_id)
    if fn is None:
        raise HTTPException(status_code=404, detail="Unknown function")
    fn.status = status
    db.add(fn)
    db.commit()
    db.refresh(fn)
    return fn
