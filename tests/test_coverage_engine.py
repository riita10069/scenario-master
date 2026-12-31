"""Coverage engine: cell binning, weighted coverage, freshness and holes."""
from datetime import date

from src.common.paths import ROOT
from src.common.yamlio import load
from src.coverage import engine, freshness
from src.coverage.holes import holes
from src.gates.engine import generator_of
from src.grounding.sampling import BASELINE, concrete_id

GATES = load(ROOT / "profile" / "gates.yaml")
G = {"dims": [{"name": "x", "unit": "m", "edges": [0, 10, 20]}]}
EXPOSURE = {"default_weight": 0.5, "cells": [{"x": [0, 10], "weight": 2.0}]}
WEIGHTS = {"preventable_r157": 1.0, "cc_driver": 2.0, "unpreventable": 3.0}


def cell(lo: float, hi: float, hits: list[str], in_space: bool = True) -> dict:
    return {"cell": {"x": [lo, hi]}, "label": f"x {lo}–{hi}", "hits": len(hits), "concretes": hits, "target": 2,
            "in_space": in_space}


def test_cell_of_half_open_buckets_last_closed():
    assert engine.cell_of(G, {"x": 10.0}) == {"x": [10, 20]}
    assert engine.cell_of(G, {"x": 20.0}) == {"x": [10, 20]}
    assert engine.cell_of(G, {"x": 20.5}) is None


def test_weighted_coverage_uses_exposure_and_class_mix():
    cells = [cell(0, 10, ["a", "b"]), cell(10, 20, []), cell(20, 30, ["z"], in_space=False)]
    s = engine.weighted(cells, EXPOSURE, {"a": "preventable_r157", "b": "unpreventable"}, WEIGHTS)
    assert cells[0]["weight"] == 2.0 * 2.0          # exposure 2.0 x mean(1, 3)
    assert cells[1]["weight"] == 0.5 * 3.0          # default exposure x max class weight (unknown cell)
    assert s["weighted"] == round(4.0 / (4.0 + 1.5), 4) and s["cells"] == 2 and s["cells_full"] == 1


def test_holes_sorted_by_weighted_deficit():
    cells = [cell(0, 10, ["a"]), cell(10, 20, [])]
    cells[0]["weight"], cells[1]["weight"] = 3.0, 1.0
    assert [h["label"] for h in holes(cells)] == ["x 0–10", "x 10–20"]  # 3x1 > 1x2


def test_freshness_stale_after_max_age():
    reg = {"latest": "v2", "builds": [{"id": "v1", "released": "2026-11-01"}, {"id": "v2", "released": "2026-12-01"}]}
    evals = [{"request_id": "R1", "recorded_at": "2026-11-05T00:00:00+00:00", "candidate": "v1", "concretes": {"a": "x"}},
             {"request_id": "R2", "recorded_at": "2026-12-03T00:00:00+00:00", "candidate": "v2", "concretes": {"b": "x"}}]
    cells = [cell(0, 10, ["a"]), cell(10, 20, ["b"]), cell(20, 30, [])]
    max_age = GATES["freshness"]["max_age_days"]["value"]
    fresh = freshness.cell_freshness(cells, evals, reg, date(2026, 12, 1 + max_age), GATES)
    assert [f["stale"] for f in fresh] == [False, False, False]
    fresh = freshness.cell_freshness(cells, evals, reg, date(2026, 12, 2 + max_age), GATES)
    assert [f["stale"] for f in fresh] == [True, False, False]
    assert fresh[1]["days_to_verdict"] == 2 and fresh[0]["days_to_verdict"] is None
    assert freshness.as_of_from(evals, reg) == date(2026, 12, 3)


def test_generator_key_round_trip():
    assert generator_of("highway/cut_in_lht", concrete_id("highway/cut_in_lht", BASELINE, 7)) == BASELINE
    assert generator_of("highway/cut_in_lht", concrete_id("highway/cut_in_lht", "REQ-12", 3)) == "REQ-12"
