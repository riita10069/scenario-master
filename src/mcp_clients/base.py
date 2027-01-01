"""SimulatorClient: what the gates need from a simulator, independent of the tool behind it.

Clients are context managers; one `with` block = one simulator session (e.g. one MCP server
process per gate run). Methods are synchronous and thread-safe. All results are JSON dicts.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from types import TracebackType
from typing import Any, Self


class SimulatorClient(ABC):
    def __enter__(self) -> Self:
        self.open()
        return self

    def __exit__(self, exc_type: type[BaseException] | None, exc: BaseException | None,
                 tb: TracebackType | None) -> None:
        self.close()

    @abstractmethod
    def open(self) -> None: ...

    @abstractmethod
    def close(self) -> None: ...

    @abstractmethod
    def run_scenario(self, xosc_path: str, out_dir: str, fixed_timestep: float = 0.05) -> dict[str, Any]:
        """{ok, trajectory_csv, sim_time_s, esmini_version, stdout_tail}"""

    @abstractmethod
    def run_counterfactual(self, ir_json_path: str, out_dir: str,
                           intervention: str = "no_lane_change") -> dict[str, Any]:
        """run_scenario result of the counterfactual IR (+ xosc_path, intervention)"""

    @abstractmethod
    def extract_kpis(self, trajectory_csv: str, testcase_path: str, xodr_path: str) -> dict[str, Any]:
        """KPI dict (+ criteria, recorded)"""

    @abstractmethod
    def render_birdseye(self, trajectory_csv: str, xodr_path: str, out_png: str, title: str) -> dict[str, Any]:
        """{png, sha256}"""

    @abstractmethod
    def record_video(self, xosc_path: str, out_mp4: str) -> dict[str, Any]:
        """{ok, mp4, frames, detail}: the simulator's own viewer, screen-captured (review material, not evidence)"""
