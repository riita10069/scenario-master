"""Gate checks with thresholds from profile/gates.yaml: L3 intent, L4 counterfactual, R157 classes, SUT verdict,
regression and L6 library rows (boundary behaviour)."""
from types import SimpleNamespace

from src.common.paths import ROOT
from src.common.yamlio import load
from src.gates import l3_intent
from src.gates.classes import classify, r157_conditions
from src.gates.l4_counterfactual import l4_row
from src.gates.l6_library import coverage_rows, duplicate_rows, manifest_rows
from src.gates.policy import case_ids
from src.gates.regression import regress, verdict_of
from src.gates.sut_eval import verdict

GATES = load(ROOT / "profile" / "gates.yaml")
GEO = {"Ego": {"front": 3.9, "rear": 1.1, "width": 2.0, "length": 5.0},
       "Target": {"front": 3.9, "rear": 1.1, "width": 2.0, "length": 5.0}}
NET = SimpleNamespace(roads={1: SimpleNamespace(has_successor=False, length=3000.0, driving_lanes=frozenset({2, 3}))})


def traj(lanes: list[int], s0: float, v: float, lat: list[float]) -> list[dict]:
    return [{"t": i * 1.0, "road": 1, "lane": ln, "s": s0 + v * i, "lat": la, "v": v}
            for i, (ln, la) in enumerate(zip(lanes, lat))]


def cut_in_rows() -> dict:
    n = 10
    return {"Ego": traj([3] * n, 50.0, 30.0, [-5.25] * n),
            "Target": traj([2, 2, 2, 3, 3, 3, 3, 3, 3, 3], 80.0, 25.0, [-1.75, -1.75, -2.5, -4.5] + [-5.25] * 6)}


def kpis(**over) -> dict:
    return {"cut_in_time_s": 3.0, "min_ttc_s": 1.5, "artefact": None, "collision": False, **over}


def test_l3_accepts_a_cut_in_and_maps_booleans():
    rows = l3_intent.l3_rows("c1", cut_in_rows(), kpis(), NET, GATES)
    assert all(r["passed"] for r in rows), rows
    b = l3_intent.booleans(cut_in_rows(), kpis(), NET, GEO)
    assert b == {"cut_in_visible": True, "target_starts_adjacent_lane": True, "target_ends_in_ego_lane": True,
                 "target_ahead_of_ego_at_lane_entry": True, "actors_on_drivable_road": True, "overlap_at_start": False}


def test_l3_discards_overtaken_and_uncritical_runs():
    by = {r["check"]: r for r in l3_intent.l3_rows("c1", cut_in_rows(), kpis(cut_in_time_s=None, min_ttc_s=None),
                                                   NET, GATES)}
    assert not by["F1:cut_in_ahead"]["passed"] and not by["F2:passive_conflict"]["passed"]
    assert not by["F6:observation_after_cut_in"]["passed"]
    thr = GATES["l3"]["ttc_critical_s"]["value"]
    at = {r["check"]: r for r in l3_intent.l3_rows("c1", cut_in_rows(), kpis(min_ttc_s=thr), NET, GATES)}
    assert not at["F2:passive_conflict"]["passed"]  # strictly below the criticality threshold


def test_l3_final_lane_tolerance_and_shoulder():
    rows = cut_in_rows()
    tol = GATES["l3"]["end_lat_tol_m"]["value"]
    rows["Target"][-1]["lat"] = -5.25 + tol + 0.01
    by = {r["check"]: r for r in l3_intent.l3_rows("c1", rows, kpis(), NET, GATES)}
    assert not by["F9:final_lane"]["passed"]
    rows = cut_in_rows()
    rows["Ego"][4]["lane"] = 4
    by = {r["check"]: r for r in l3_intent.l3_rows("c1", rows, kpis(), NET, GATES)}
    assert not by["F7:road_continuity"]["passed"]
    assert not l3_intent.booleans(rows, kpis(), NET, GEO)["actors_on_drivable_road"]


def test_l4_counterfactual_verdict():
    thr = GATES["l4"]["min_ttc_without_cut_in_s"]["value"]
    assert l4_row("c", kpis(cut_in_time_s=None, min_ttc_s=None), GATES)["passed"]
    assert l4_row("c", kpis(min_ttc_s=thr), GATES)["passed"]
    assert not l4_row("c", kpis(min_ttc_s=thr - 0.01), GATES)["passed"]
    assert not l4_row("c", kpis(cut_in_time_s=None, min_ttc_s=None, collision=True), GATES)["passed"]


def test_r157_classes_at_the_visibility_boundary():
    visible = GATES["r157"]["visible_s"]["value"]
    values = {"rel_speed": 5.0}
    kin = {"t_int": visible, "t_vis": 0.0, "ttc_int": 10.0}
    cond = r157_conditions(values, kin, GATES)
    assert all(x["ok"] for x in cond.values())
    assert classify(cond, {"collision": True}) == "preventable_r157"
    cond = r157_conditions(values, {**kin, "t_int": visible - 0.01}, GATES)
    assert classify(cond, {"collision": False}) == "cc_driver"
    assert classify(cond, {"collision": True}) == "unpreventable"


def test_sut_verdict_per_class():
    tol = GATES["sut"]["impact_tol_mps"]["value"]
    ref = {"impact_speed_mps": 4.0}
    hit = {"collision": True, "impact_speed_mps": 4.0 + tol}
    assert verdict("cc_driver", hit, ref, GATES) == "FAIL"
    assert verdict("unpreventable", hit, ref, GATES) == "PASS"
    assert verdict("unpreventable", {**hit, "impact_speed_mps": 4.0 + tol + 0.01}, ref, GATES) == "FAIL"
    assert verdict("preventable_r157", {"collision": False, "impact_speed_mps": None}, ref, GATES) == "PASS"


def m(**over) -> dict:
    return {"verdict": "PASS", "collision": False, "aeb": False, "min_gap_m": 10.0, "min_ttc_s": 3.0, "min_thw_s": 1.0,
            "max_decel_mps2": 3.0, "artefact": None, **over}


def test_regression_verdicts():
    assert verdict_of({"fail": 0}, {"fail": 1}, GATES)[0] == "REGRESSION_SUSPECTED"
    base = {"fail": 0, "min_gap_m": 10.0, "min_ttc_s": 3.0, "min_thw_s": 1.0}
    worse_critical = {"fail": 0, "min_gap_m": 7.9, "min_ttc_s": 1.9, "min_thw_s": 0.4}
    assert verdict_of(base, worse_critical, GATES)[0] == "REGRESSION_SUSPECTED"
    worse_safe = {"fail": 0, "min_gap_m": 7.9, "min_ttc_s": 2.5, "min_thw_s": 0.9}
    assert verdict_of(base, worse_safe, GATES)[0] == "NO_REGRESSION"
    cell = {"initial_gap": [10, 20]}
    concretes = [{"id": "a", "cell": cell}]
    res = regress([(cell, "L")], concretes, {"a": "cc_driver"}, {"b": {"a": m()}, "c": {"a": m()}}, "b", "c", GATES)
    assert res["verdict"] == "INSUFFICIENT"  # below regression.min_concretes


def test_l6_manifest_duplicates_and_coverage_drop():
    manifest = load(ROOT / "library" / "highway" / "cut_in_lht" / "manifest.yaml")
    assert all(r["passed"] for r in manifest_rows("highway/cut_in_lht", manifest, GATES, case_ids()))
    bad = manifest_rows("highway/cut_in_lht", {**manifest, "tags": ["no.such.tag"]}, GATES, case_ids())
    assert not next(r for r in bad if r["check"] == "taxonomy:tags")["passed"]
    sc = {"parameters": {"x": {"min_si": 0.0, "max_si": 100.0}}, "derived": {}}
    lib = [{"id": "a", "values": {"x": 10.0}}, {"id": "b", "values": {"x": 11.0}}, {"id": "c", "values": {"x": 10.0}}]
    rows = duplicate_rows(sc, lib, {"b", "c"}, {"a": (20,), "b": (22,), "c": (20,)}, GATES)
    assert any(r["check"] == "duplicate" and not r["passed"] and r["concrete_id"] == "c" for r in rows)
    assert any(r["check"] == "near_duplicate" and r["verdict"] == "warning" for r in rows)
    before = [{"label": "L", "hits": 3, "target": 3, "in_space": True}]
    after = [{"label": "L", "hits": 2, "target": 3, "in_space": True}]
    assert not coverage_rows(before, after, logical_changed=False)[0]["passed"]
    assert coverage_rows(before, after, logical_changed=True)[0]["verdict"] == "warning"
