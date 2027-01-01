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
# Passive run of the fixture concrete (cut_in_lht-b001 of the demo baseline) on the LHT map: the Target enters
# the Ego lane ahead of the Ego at t≈4.75 s and, with the passive Ego (constant speed, no controller), the boxes
# touch later. Conflict measures are taken before the first contact, so TTC and gap are small but positive.
LEAD_ENTRY_S, TIME_TOL_S = 4.75, 0.1


@pytest.fixture(scope="module")
def sim() -> Iterator[SimulatorClient]:
    with get_client("esmini") as client:  # one server process for the whole module
        yield client


def _xosc(ir: ScenarioIR, d: Path) -> str:
    d.mkdir(parents=True, exist_ok=True)
    (d / "in.xosc").write_bytes(get_adapter("xosc_esmini").emit(ir))
    return str(d / "in.xosc")


def test_passive_run_kpis_and_health_facts(sim: SimulatorClient, tmp_path: Path) -> None:
    ir, _ = make_ir()
    run = sim.run_scenario(_xosc(ir, tmp_path), str(tmp_path / "run"))
    assert run["ok"] and run["esmini_version"] == "v3.13.0"
    assert run["sim_time_s"] == pytest.approx(ir.stop_time_s, abs=0.05)
    k = sim.extract_kpis(run["trajectory_csv"], TESTCASE, XODR)
    assert k["collision"] is True and k["contact_time_s"] > k["lead_entry_time_s"]
    assert k["lead_entry_time_s"] == pytest.approx(LEAD_ENTRY_S, abs=TIME_TOL_S)
    assert 0.0 <= k["min_ttc_s"] < 0.5 and 0.0 <= k["min_gap_m"] < 1.0
    assert k["lane_events"]["Target"][0]["to"] == k["lane_events"]["Target"][0]["from"] + 1
    assert k["lane_events"]["Ego"] == []
    assert (k["max_decel_mps2"], k["aeb"], k["speed_jump"], k["road_end_reached"]) == (0.0, False, False, False)
    assert (k["overlap_at_start"], k["off_road"]) == (False, None)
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
    assert k["lead_entry_time_s"] is None and k["min_ttc_s"] is None and k["collision"] is False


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
