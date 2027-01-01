"""esmini_mcp: stdio MCP server (`python -m src.mcp_servers.esmini_mcp`, cwd = repo root).

Env: ESMINI_BIN (default <repo>/.esmini/bin). Paths are repo-relative or absolute under the workspace.
Tools are synchronous functions; the SDK runs them in worker threads, so calls may overlap.
"""
from __future__ import annotations

import functools
from collections.abc import Callable
from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from src.mcp_servers.esmini_mcp import birdseye, kpis, runner

server = MCPServer("esmini_mcp")


def _reported(fn: Callable[..., dict[str, Any]]) -> Callable[..., dict[str, Any]]:
    """Surface failures (bad path, profile error, missing schema/esmini) to the caller instead of a bare crash."""
    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> dict[str, Any]:
        try:
            return fn(*args, **kwargs)
        except Exception as e:
            raise ToolError(f"{type(e).__name__}: {e}") from e
    return wrapper


@server.tool()
@_reported
def run_scenario(xosc_path: str, out_dir: str, fixed_timestep: float = runner.DEFAULT_TIMESTEP_S) -> dict[str, Any]:
    """Run one OpenSCENARIO file headless in esmini with a fixed timestep.

    Returns {ok, trajectory_csv, sim_time_s, esmini_version, stdout_tail}.
    """
    return runner.run_scenario(xosc_path, out_dir, fixed_timestep)


@server.tool()
@_reported
def run_counterfactual(ir_json_path: str, out_dir: str, intervention: str = "no_lane_change") -> dict[str, Any]:
    """Build the counterfactual of a scenario IR (e.g. without the Target lane change), emit it and run it."""
    return runner.run_counterfactual(ir_json_path, out_dir, intervention)


@server.tool()
@_reported
def extract_kpis(trajectory_csv: str, testcase_path: str, xodr_path: str) -> dict[str, Any]:
    """Family-independent KPIs of a run: min_ttc_s, min_gap_m, min_thw_s, max_decel_mps2, aeb, collision,
    impact_speed_mps, lead_entry_time_s, lane_events, duration_s, health facts (overlap_at_start, off_road,
    road_end_reached, speed_jump, artefact), the testcase criteria and the recorded() values."""
    return kpis.extract_kpis(runner.resolve_path(trajectory_csv), runner.resolve_path(testcase_path),
                             runner.resolve_path(xodr_path))


@server.tool()
@_reported
def render_birdseye_png(trajectory_csv: str, xodr_path: str, out_png: str, title: str) -> dict[str, Any]:
    """Deterministic bird's-eye PNG (road from odrplot, footprints at key frames). Returns {png, sha256}."""
    return birdseye.render_birdseye_png(trajectory_csv, xodr_path, out_png, title)


@server.tool()
@_reported
def sample_trajectory(trajectory_csv: str, times_s: list[float]) -> dict[str, Any]:
    """Numbers behind the picture: lane, s, lateral offset and speed of every actor at the frames nearest to
    `times_s`, plus the Ego-Target bumper gap (positive when the Target is ahead) and whether they share a lane."""
    csv_path = runner.resolve_path(trajectory_csv)
    return {"samples": kpis.sample(kpis.load_trajectory(csv_path), kpis.geometry(csv_path.parent / kpis.SCENARIO_FILE),
                                   times_s)}


@server.tool()
@_reported
def record_video(xosc_path: str, out_mp4: str) -> dict[str, Any]:
    """Replay a scenario in esmini's 3D viewer (top camera, info text) and save the screen capture as MP4.
    For human review only (pixels depend on the GPU). Returns {ok, mp4, frames, detail}."""
    return runner.record_video(xosc_path, out_mp4)


def main() -> None:
    server.run("stdio")
