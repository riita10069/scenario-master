"""Headless esmini runs (ported from demo-baseline factory/esmini.py simulate()).

run_scenario copies the xosc to <out_dir>/scenario.xosc (evidence + KPI geometry), runs
`esmini --headless --fixed_timestep --record` with the repo as asset path (LogicFile paths are
repo-relative), and converts the recording with `dat2csv --extended` to <out_dir>/sim.csv.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path
from typing import Any

from src.adapters.base import get_adapter
from src.adapters.ir import counterfactual, ir_from_json, ir_to_json
from src.common.paths import ROOT, rel
from src.mcp_servers.esmini_mcp.kpis import SCENARIO_FILE, load_trajectory

DEFAULT_TIMESTEP_S = 0.05      # old factory DT; fixed step = deterministic trajectories
STDOUT_TAIL_LINES = 20
ADAPTER = "xosc_esmini"


def esmini_bin() -> Path:
    return Path(os.environ.get("ESMINI_BIN") or ROOT / ".esmini" / "bin").resolve()


@lru_cache(maxsize=None)
def _version(bin_dir: Path) -> str:
    try:
        out = subprocess.run([str(bin_dir / "esmini"), "--version"], capture_output=True, text=True).stdout
    except OSError:
        return "unavailable"
    tag = [ln.split(":", 1)[1].strip() for ln in out.splitlines() if "GIT TAG" in ln]
    return tag[0] if tag else "unknown"


def esmini_version() -> str:
    return _version(esmini_bin())


def workspace_roots() -> tuple[Path, ...]:
    """Tool paths must stay under the workspace (repo parent, e.g. /workspace) or the temp dir."""
    return ROOT.parent.resolve(), Path(tempfile.gettempdir()).resolve()


def resolve_path(p: Path | str) -> Path:
    path = Path(p)
    path = (path if path.is_absolute() else ROOT / path).resolve()
    if not any(path.is_relative_to(r) for r in workspace_roots()):
        raise ValueError(f"{p}: outside the workspace {[str(r) for r in workspace_roots()]}")
    return path


def _tail(text: str) -> str:
    return "\n".join(text.splitlines()[-STDOUT_TAIL_LINES:])


def run_scenario(xosc_path: Path | str, out_dir: Path | str,
                 fixed_timestep: float = DEFAULT_TIMESTEP_S) -> dict[str, Any]:
    """{ok, trajectory_csv, sim_time_s, esmini_version, stdout_tail}; trajectory_csv is None on failure."""
    src, out = resolve_path(xosc_path), resolve_path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    xosc = out / SCENARIO_FILE
    if src != xosc:
        shutil.copyfile(src, xosc)
    bin_dir = esmini_bin()
    result: dict[str, Any] = {"ok": False, "trajectory_csv": None, "sim_time_s": None,
                              "esmini_version": esmini_version(), "stdout_tail": ""}
    for stale in ("sim.dat", "sim.csv"):
        (out / stale).unlink(missing_ok=True)
    try:
        sim = subprocess.run([str(bin_dir / "esmini"), "--headless", "--osc", str(xosc), "--fixed_timestep",
                              repr(float(fixed_timestep)), "--record", str(out / "sim.dat"), "--logfile_path",
                              str(out / "log.txt"), "--path", str(ROOT), "--disable_stdout"],
                             cwd=ROOT, capture_output=True, text=True)
    except OSError as e:
        result["stdout_tail"] = f"esmini not runnable at {bin_dir}: {e}"
        return result
    log = (out / "log.txt").read_text(errors="replace") if (out / "log.txt").exists() else ""
    result["stdout_tail"] = _tail(sim.stdout + sim.stderr + log)
    if sim.returncode != 0 or not (out / "sim.dat").exists():
        return result
    conv = subprocess.run([str(bin_dir / "dat2csv"), "sim.dat", "--extended"], cwd=out, capture_output=True, text=True)
    csv_path = out / "sim.csv"
    if conv.returncode != 0 or not csv_path.exists():
        result["stdout_tail"] = _tail(result["stdout_tail"] + "\n" + conv.stdout + conv.stderr)
        return result
    rows = load_trajectory(csv_path)
    result.update(ok=True, trajectory_csv=rel(csv_path), sim_time_s=max(r[-1]["t"] for r in rows.values()))
    return result


def run_counterfactual(ir_json_path: Path | str, out_dir: Path | str, intervention: str = "no_lane_change",
                       fixed_timestep: float = DEFAULT_TIMESTEP_S) -> dict[str, Any]:
    """Counterfactual IR -> xosc_esmini -> run. Writes <out_dir>/ir.json and scenario.xosc; adds xosc_path."""
    out = resolve_path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    ir = counterfactual(ir_from_json(resolve_path(ir_json_path).read_bytes()), intervention)
    (out / "ir.json").write_bytes(ir_to_json(ir))
    xosc = out / SCENARIO_FILE
    xosc.write_bytes(get_adapter(ADAPTER).emit(ir))
    return {**run_scenario(xosc, out, fixed_timestep), "xosc_path": rel(xosc), "intervention": intervention}
