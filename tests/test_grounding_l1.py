"""Grounding on the LHT map, L1 space-level reachability and the pre-sim F-checks on cut_in_lht."""
from pathlib import Path

import pytest

from src.adapters.ir import vehicle_geometry
from src.common.paths import ROOT, logical_path
from src.common.yamlio import load
from src.coverage.engine import grid
from src.grounding.ground import GroundingError, ground
from src.grounding.l1 import cell_reachability, l1_concrete, l1_space
from src.grounding.mapgen import MAP_PATH
from src.parser.profile import derive, load_logical

GATES = load(ROOT / "profile" / "gates.yaml")
LOGICAL = ROOT / "tests" / "fixtures" / "cut_in_lht_v0.osc"
KPH = 1 / 3.6


def _variant(tmp_path: Path, *replacements: tuple[str, str]) -> dict:
    text = LOGICAL.read_text(encoding="utf-8")
    for old, new in replacements:
        assert old in text
        text = text.replace(old, new)
    path = tmp_path / LOGICAL.name
    path.write_text(text, encoding="utf-8")
    return load_logical(path)[1]


@pytest.fixture(scope="module")
def sc() -> dict:
    return load_logical(LOGICAL)[1]


@pytest.fixture(scope="module")
def g(sc):
    return ground(sc, MAP_PATH, GATES)


def test_ground_places_ego_in_travel_lane_and_target_toward_median(g):
    assert (g.rule, g.road_id) == ("LHT", 1)
    assert g.lanes == {"ego": 3, "target_start": 2}       # side: right = one lane toward the median
    assert g.lane_offset == pytest.approx(3.5)
    assert g.s_range == (0.0, 3000.0)
    assert g.ego_s0 == pytest.approx(GATES["l1"]["s0_m"]["value"])


def test_ground_rejects_unmet_route_requirement(tmp_path):
    sc = _variant(tmp_path, ("keep(it.length >= 1000m)", "keep(it.length >= 5000m)"))
    with pytest.raises(GroundingError, match="it.length >= 5000m"):
        ground(sc, MAP_PATH, GATES)


def _gap_cells(rows: list[dict]) -> dict[str, bool]:
    return {r["check"]: r["passed"] for r in rows if r["check"].startswith("cell_reachable:initial_gap 10–20")}


def test_low_gap_cells_unreachable_in_approved_space_and_reachable_after_extension(tmp_path, g):
    finer = ("buckets: [20, 40, 60, 80]", "buckets: [10, 20, 40, 60, 80]")
    approved = _variant(tmp_path, finer)
    cells = _gap_cells(l1_space(approved, grid(approved), g, GATES))
    assert len(cells) == 2 and not any(cells.values())
    reasons = cell_reachability(approved, grid(approved), grid(approved)["cells"][0], {})
    assert "initial_gap 10–20 m" in reasons[0] and "[20m..80m]" in reasons[0]

    extended = _variant(tmp_path, finer, ("keep(it in [20m..80m])", "keep(it in [10m..80m])"))
    cells = _gap_cells(l1_space(extended, grid(extended), g, GATES))
    assert len(cells) == 2 and all(cells.values())


def test_cell_unreachable_when_constraint_never_holds_inside(tmp_path, g):
    sc = _variant(tmp_path, ("keep(it >= 50kph)", "keep(it >= 115kph)"))
    rows = l1_space(sc, grid(sc), g, GATES)
    low = [r for r in rows if r["check"].startswith("cell_reachable:") and "ego_speed 80–100" in r["check"]]
    assert low and all(r["verdict"] == "unreachable" and "keep(cut_in_speed >= 115kph)" in r["detail"] for r in low)
    assert next(r for r in rows if r["check"] == "constraint:cut_in_speed >= 115kph")["verdict"] == "never"


def test_space_rows_approved_space(sc, g):
    rows = {r["check"]: r for r in l1_space(sc, grid(sc), g, GATES)}
    assert rows["road_length_bound"]["passed"]
    assert all(r["passed"] and r["level"] == "L1" and r["concrete_id"] is None for r in rows.values())


def _concrete(sc, cid, ego_kph, rel_kph, gap_m, vy, start_s):
    pins = {"ego_speed": ego_kph * KPH, "rel_speed": rel_kph * KPH, "initial_gap": gap_m, "lateral_speed": vy,
            "cut_in_start": start_s}
    return {"id": cid, "values": derive(sc, pins)}


def test_f1_detects_target_overtaken_before_lane_intrusion(sc, g):
    overtaken = _concrete(sc, "over", 120, 40, 20.0, 0.8, 3.0)      # closes 11.1 m/s for > 3 s with dx0 = 20 m
    cut_in = _concrete(sc, "ok", 100, 20, 40.0, 1.5, 2.0)
    rows = l1_concrete(sc, g, vehicle_geometry(), [overtaken, cut_in], set(), GATES)
    f1 = {r["concrete_id"]: r for r in rows if r["check"] == "F1:overtaken_before_intrusion"}
    assert not f1["over"]["passed"] and f1["over"]["verdict"] == "discard"
    assert "追い抜かれた" in f1["over"]["detail"]
    assert f1["ok"]["passed"] and f1["ok"]["source"].startswith("R157 Annex 3 §3.4.2.1(a)")
    assert [r["check"].split(":")[0] for r in rows if r["concrete_id"] == "ok"] == \
        ["F7", "F8", "F4", "F15", "F5", "F6", "F10", "F1", "F2"]


def test_f10_duplicate_within_batch_and_against_known(sc, g):
    a = _concrete(sc, "a", 100, 20, 40.0, 1.5, 2.0)
    b = _concrete(sc, "b", 100, 20, 40.2, 1.5, 2.0)                  # same 0.5 m grid cell as a
    rows = l1_concrete(sc, g, vehicle_geometry(), [a, b], set(), GATES)
    f10 = {r["concrete_id"]: r["passed"] for r in rows if r["check"] == "F10:duplicate"}
    assert f10 == {"a": True, "b": False}


def test_f8_and_f2_boundaries(sc, g):
    slow_target = _concrete(sc, "slow", 80, 40, 30.0, 1.5, 2.0)      # Vo0 = 40 km/h < 50 km/h
    no_risk = _concrete(sc, "far", 100, 10, 80.0, 1.8, 1.0)          # TTC at completion ≫ 4 s
    rows = l1_concrete(sc, g, vehicle_geometry(), [slow_target, no_risk], set(), GATES)
    by = {(r["concrete_id"], r["check"]): r for r in rows}
    assert not by[("slow", "F8:speed_odd_legal")]["passed"]
    assert by[("far", "F8:speed_odd_legal")]["passed"]
    assert not by[("far", "F2:no_criticality")]["passed"]
    assert "危険なし" in by[("far", "F2:no_criticality")]["detail"]
