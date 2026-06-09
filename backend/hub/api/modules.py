"""Module discovery endpoints — the UI lists modules and fetches a module's form schema from here."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from hub.api.deps import get_registry
from hub.core.module_base import ModuleMeta

router = APIRouter(prefix="/modules", tags=["modules"])


@router.get("", response_model=list[ModuleMeta])
def list_modules(registry=Depends(get_registry)) -> list[ModuleMeta]:
    return registry.list_meta()


@router.get("/{module_id}/schema", response_model=ModuleMeta)
def module_schema(module_id: str, registry=Depends(get_registry)) -> ModuleMeta:
    if module_id not in registry:
        raise HTTPException(status_code=404, detail=f"Unknown module: {module_id}")
    return registry.get(module_id).meta
