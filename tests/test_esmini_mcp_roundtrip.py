"""esmini_mcp through the stdio client with a real esmini: run, KPIs, counterfactual, bird's-eye PNG."""
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from src.adapters.base import get_adapter
from src.adapters.ir import ScenarioIR, ir_to_json
from src.mcp_clients import get_client
from src.mcp_clients.base import SimulatorClient
from src.mcp_clients.stdio import ToolError
from src.mcp_servers.esmini_mcp.kpis import load_trajectory
from src.mcp_servers.esmini_mcp.runner import esmini_bin
from test_adapters_xosc import make_ir

pytestmark = pytest.mark.skipif(not (esmini_bin() / "esmini").exists(), reason="esmini not installed (bootstrap.sh)")

TESTCASE = "library/highway/cut_in_lht/tests/acc_safety.osc"
XODR = "maps/highway_lht_2lane.xodr"
# demo-baseline (git tag) passive run of families/cut_in_lht/concrete/cut_in_lht-b001.osc via factory.esmini
# (old template on e6mini-lht.xodr, lane_offset 3.575 m): min_ttc_s=-0.92, min_gap_m=-4.83, first frame of the
# Target in the Ego lane t=4.80 s, collision=True (the passive Ego is a ghost observer and drives through).
# The new map has 3.5 m lanes (lane_change_time 3.547 s vs 3.623 s), so frame-level timing may shift by one
# 0.05 s step; tolerances are set to that.
BASELINE_B001 = {"min_ttc_s": -0.92, "min_gap_m": -4.83, "cut_in_time_s": 4.80, "collision": True}
TTC_TOL_S, GAP_TOL_M, TIME_TOL_S = 0.05, 0.1, 0.1


@pytest.fixture(scope="module")
def sim() -> Iterator[SimulatorClient]:
    with get_client("esmini") as client:  # one server process for the whole module
        yield client


def _xosc(ir: ScenarioIR, d: Path) -> str:
    d.mkdir(parents=True, exist_ok=True)
    (d / "in.xosc").write_bytes(get_adapter("xosc_esmini").emit(ir))
    return str(d / "in.xosc")


def test_passive_run_kpis_match_demo_baseline(sim: SimulatorClient, tmp_path: Path) -> None:
    ir, _ = make_ir()
    run = sim.run_scenario(_xosc(ir, tmp_path), str(tmp_path / "run"))
    assert run["ok"] and run["esmini_version"] == "v3.13.0"
    assert run["sim_time_s"] == pytest.approx(ir.stop_time_s, abs=0.05)
    k = sim.extract_kpis(run["trajectory_csv"], TESTCASE, XODR)
    assert k["min_ttc_s"] == pytest.approx(BASELINE_B001["min_ttc_s"], abs=TTC_TOL_S)
    assert k["min_gap_m"] == pytest.approx(BASELINE_B001["min_gap_m"], abs=GAP_TOL_M)
    assert k["cut_in_time_s"] == pytest.approx(BASELINE_B001["cut_in_time_s"], abs=TIME_TOL_S)
    assert k["collision"] is BASELINE_B001["collision"]
    assert (k["max_decel_mps2"], k["aeb"], k["speed_jump"], k["road_end_reached"]) == (0.0, False, False, False)
    assert k["final_lane_error_m"] == pytest.approx(0.0, abs=0.01)
    assert k["criteria"]["danger_ttc"] == 2.0
    assert {r["name"]: r["value"] for r in k["recorded"]}["min_ttc"] == k["min_ttc_s"]


def test_counterfactual_target_stays_in_start_lane(sim: SimulatorClient, tmp_path: Path) -> None:
    ir, g = make_ir()
    (tmp_path / "ir.json").write_bytes(ir_to_json(ir))
    run = sim.run_counterfactual(str(tmp_path / "ir.json"), str(tmp_path / "cf"))
    assert run["ok"] and run["intervention"] == "no_lane_change"
    rows = load_trajectory(run["trajectory_csv"])
    assert {r["lane"] for r in rows["Target"]} == {g["lanes"]["target_start"]}
    k = sim.extract_kpis(run["trajectory_csv"], TESTCASE, XODR)
    assert k["cut_in_time_s"] is None and k["min_ttc_s"] is None and k["collision"] is False


def test_sut_run_brakes_and_concurrent_calls_share_one_server(sim: SimulatorClient, tmp_path: Path) -> None:
    ir, _ = make_ir("reference")
    with ThreadPoolExecutor(max_workers=2) as ex:
        runs = list(ex.map(lambda i: sim.run_scenario(_xosc(ir, tmp_path / f"in{i}"), str(tmp_path / f"run{i}")),
                           range(2)))
    assert all(r["ok"] for r in runs)
    assert Path(runs[0]["trajectory_csv"]).read_bytes() == Path(runs[1]["trajectory_csv"]).read_bytes()
    k = sim.extract_kpis(runs[0]["trajectory_csv"], TESTCASE, XODR)
    assert k["max_decel_mps2"] > 0.0


def test_birdseye_png_renders_deterministically(sim: SimulatorClient, tmp_path: Path) -> None:
    ir, _ = make_ir()
    run = sim.run_scenario(_xosc(ir, tmp_path), str(tmp_path / "run"))
    a = sim.render_birdseye(run["trajectory_csv"], XODR, str(tmp_path / "a.png"), "b001 passive")
    b = sim.render_birdseye(run["trajectory_csv"], XODR, str(tmp_path / "b.png"), "b001 passive")
    data = Path(a["png"]).read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) > 10_000
    assert data == Path(b["png"]).read_bytes() and a["sha256"] == b["sha256"]
    assert b"Software" not in data and b"tIME" not in data


def test_paths_outside_workspace_are_rejected(sim: SimulatorClient) -> None:
    with pytest.raises(ToolError, match="outside the workspace"):
        sim.run_scenario("/etc/hosts", "/etc/out")
