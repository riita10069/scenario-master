"""Simulator client registry. Usage: `with get_client("esmini") as sim: sim.run_scenario(...)`."""
from __future__ import annotations

from collections.abc import Callable

from src.mcp_clients.base import SimulatorClient
from src.mcp_clients.stdio import EsminiClient

CLIENTS: dict[str, Callable[[], SimulatorClient]] = {"esmini": EsminiClient}


def get_client(name: str = "esmini") -> SimulatorClient:
    if name not in CLIENTS:
        raise KeyError(f"unknown simulator client '{name}' (registered: {sorted(CLIENTS)})")
    return CLIENTS[name]()
