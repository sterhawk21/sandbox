"""Module auto-discovery.

Scans the ``hub.modules`` package at startup, imports each subpackage's ``module`` submodule, and
registers any :class:`Module` subclass that declares ``meta``. Drop a new directory under
``hub/modules/``, restart, and it appears in the UI — no registration boilerplate.
"""

from __future__ import annotations

import importlib
import inspect
import pkgutil

from hub.core.module_base import Module


class ModuleRegistry:
    def __init__(self) -> None:
        self._modules: dict[str, type[Module]] = {}

    def discover(self, package: str = "hub.modules") -> None:
        pkg = importlib.import_module(package)
        for info in pkgutil.iter_modules(pkg.__path__):
            if info.name.startswith("_"):
                continue
            mod = importlib.import_module(f"{package}.{info.name}.module")
            for _, obj in inspect.getmembers(mod, inspect.isclass):
                if (
                    issubclass(obj, Module)
                    and obj is not Module
                    and "meta" in getattr(obj, "__dict__", {})
                ):
                    mid = obj.meta.id
                    if mid in self._modules:
                        raise RuntimeError(f"Duplicate module id: {mid!r}")
                    self._modules[mid] = obj

    def list_meta(self):
        return [cls.meta for cls in self._modules.values()]

    def get(self, module_id: str) -> type[Module]:
        return self._modules[module_id]

    def __contains__(self, module_id: str) -> bool:
        return module_id in self._modules

    def __len__(self) -> int:
        return len(self._modules)
