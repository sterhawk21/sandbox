"""Shared API dependencies.

``get_current_user`` is the **auth seam**. Today it returns a fixed local user, so the whole app
works with no login. When multi-user / hosted access arrives, only this function's body changes
(validate a token/session) — no route signatures move, because every protected route already depends
on it.
"""

from __future__ import annotations

from fastapi import Depends, Request
from sqlmodel import Session

from hub.data.db import get_session


def get_registry(request: Request):
    return request.app.state.registry


def get_run_manager(request: Request):
    return request.app.state.run_manager


def get_db(session: Session = Depends(get_session)) -> Session:
    return session


def get_current_user() -> dict:
    # Auth stub — replace body with real validation for multi-user/hosted use.
    return {"id": "local", "name": "Local User", "role": "owner"}
