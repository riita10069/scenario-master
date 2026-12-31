"""Adapter plugin interface and registry. Adapters turn a ScenarioIR into one simulator's input bytes."""
from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from src.adapters.ir import ScenarioIR


class Adapter(ABC):
    name: str
    osc_version: str

    @abstractmethod
    def emit(self, ir: ScenarioIR) -> bytes:
        """Deterministic simulator input for one IR (same IR -> same bytes)."""

    @abstractmethod
    def xsd(self) -> Path:
        """Schema the output must validate against (L2)."""


def _registry() -> dict[str, Adapter]:
    from src.adapters.xosc_esmini import XoscEsmini
    return {a.name: a for a in (XoscEsmini(),)}


ADAPTERS: dict[str, Adapter] = _registry()


def get_adapter(name: str) -> Adapter:
    if name not in ADAPTERS:
        raise KeyError(f"unknown adapter '{name}' (registered: {sorted(ADAPTERS)})")
    return ADAPTERS[name]
