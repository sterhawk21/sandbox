"""Comparison endpoints — diff a known-good (reference) capture against a board-under-test capture.

The flagship CAN repair workflow lives here: capture the good card and the bad card, then this diff
surfaces which arbitration id / function is missing or changed on the bad one. The diff is generic:

* if both captures are JSON maps (e.g. the CAN frame map: arbitration id -> payloads), it reports
  keys only-in-reference, only-in-test, and value mismatches; otherwise
* it falls back to a byte-level summary for hex/binary captures.
"""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

from hub.api.deps import get_db
from hub.data.models import Capture, Comparison

router = APIRouter(prefix="/comparisons", tags=["comparisons"])


class ComparisonCreate(BaseModel):
    reference_capture_id: str
    test_capture_id: str


def _try_json_map(capture: Capture):
    if capture.encoding != "utf8":
        return None
    try:
        obj = json.loads(capture.data)
        return obj if isinstance(obj, dict) else None
    except (json.JSONDecodeError, ValueError):
        return None


def _diff_maps(ref: dict, test: dict) -> dict:
    ref_keys, test_keys = set(ref), set(test)
    changed = {
        k: {"reference": ref[k], "test": test[k]}
        for k in ref_keys & test_keys
        if ref[k] != test[k]
    }
    return {
        "kind": "map",
        "only_in_reference": sorted(ref_keys - test_keys),  # present on good, missing on bad
        "only_in_test": sorted(test_keys - ref_keys),
        "changed": changed,
        "identical": ref == test,
    }


def _diff_bytes(ref: Capture, test: Capture) -> dict:
    return {
        "kind": "bytes",
        "reference_size": len(ref.data),
        "test_size": len(test.data),
        "identical": ref.data == test.data,
    }


def compute_diff(ref: Capture, test: Capture) -> dict:
    ref_map, test_map = _try_json_map(ref), _try_json_map(test)
    if ref_map is not None and test_map is not None:
        return _diff_maps(ref_map, test_map)
    return _diff_bytes(ref, test)


@router.get("", response_model=list[Comparison])
def list_comparisons(db: Session = Depends(get_db)):
    return db.exec(select(Comparison).order_by(Comparison.created_at.desc())).all()


@router.post("", response_model=Comparison)
def create_comparison(req: ComparisonCreate, db: Session = Depends(get_db)):
    ref = db.get(Capture, req.reference_capture_id)
    test = db.get(Capture, req.test_capture_id)
    if ref is None or test is None:
        raise HTTPException(status_code=404, detail="Reference or test capture not found")

    result = compute_diff(ref, test)
    comparison = Comparison(
        reference_capture_id=ref.id,
        test_capture_id=test.id,
        result_json=json.dumps(result),
    )
    db.add(comparison)
    db.commit()
    db.refresh(comparison)
    return comparison
