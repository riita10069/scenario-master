"""Generic gates (L3 simulator health, L4 library) and the completeness contract of the AI's judgement files."""
import copy
from pathlib import Path

import pytest

from src.common.paths import ROOT, logical_path, manifest_path
from src.common.yamlio import load
from src.gates import judgement
from src.gates.engine import class_names, health_rows
from src.gates.library import coverage_rows, duplicate_rows, manifest_rows
from src.gates.policy import case_ids
from src.parser.profile import load_logical

GATES = load(ROOT / "profile" / "gates.yaml")
CLASSES = class_names(GATES)
FAMILY = "highway/cut_in_lht"
SC = load_logical(logical_path(FAMILY))[1]


def _kpis(**over) -> dict:
    return {"overlap_at_start": False, "off_road": None, "road_end_reached": False, "artefact": None, **over}


@pytest.mark.parametrize("over, failed", [
    ({}, set()),
    ({"overlap_at_start": True}, {"overlap_at_start"}),
    ({"off_road": "Target t=3.00s lane 1"}, {"off_road"}),
    ({"road_end_reached": True, "artefact": "Ego t=1.00s |Δv/Δt|=40 m/s²"}, {"road_end", "artefact"}),
])
def test_l3_health_discards_only_simulator_or_physics_faults(over, failed):
    rows = health_rows("c1", {"ok": True, "kpis": _kpis(**over)})
    assert {r["check"] for r in rows if not r["passed"]} == failed
    assert all(r["verdict"] == ("discard" if r["check"] in failed else "pass") for r in rows)


def test_l3_health_failed_run():
    rows = health_rows("c1", {"ok": False, "detail": "segfault"})
    assert [(r["check"], r["passed"]) for r in rows] == [("simulator_run", False)]


def test_l4_manifest_duplicates_and_coverage_drop():
    manifest = load(manifest_path(FAMILY))
    assert all(r["passed"] for r in manifest_rows(FAMILY, manifest, GATES, case_ids(), SC))
    bad = manifest_rows(FAMILY, {**manifest, "tags": ["no.such.tag"]}, GATES, case_ids(), SC)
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


def _parameter_row(manifest: dict) -> dict:
    return next(r for r in manifest_rows(FAMILY, manifest, GATES, case_ids(), SC)
                if r["check"] == "manifest:parameter_provenance")


def test_l4_every_independent_parameter_is_named_by_a_provenance_entry():
    manifest = load(manifest_path(FAMILY))
    assert _parameter_row(manifest)["passed"]
    unsourced = copy.deepcopy(manifest)
    for p in unsourced["provenance"]:
        p["parameters"] = [n for n in p.get("parameters", []) if n != "cut_in_start"]
    row = _parameter_row(unsourced)
    assert not row["passed"] and "cut_in_start" in row["detail"]
    stale = copy.deepcopy(manifest)
    stale["provenance"][0]["parameters"].append("initial_gapp")
    row = _parameter_row(stale)
    assert not row["passed"] and "initial_gapp" in row["detail"]


@pytest.fixture
def req_dir(tmp_path: Path) -> Path:
    (tmp_path / "birdseye").mkdir()
    (tmp_path / "birdseye" / "a.passive.png").write_bytes(b"png")
    return tmp_path


def _judged(**over) -> dict:
    return {"meaningful": True, "reason": "右隣から自車の前に入り受動の自車が衝突", "looked_at": ["birdseye/a.passive.png"],
            "expectation": CLASSES[0], "expectation_reason": "基準ドライバーが回避", **over}


def test_validity_complete_and_meaningful_map(req_dir):
    doc = {"concretes": {"a": _judged(), "b": {"meaningful": False, "reason": "追い越してしまい割り込みが成立しない",
                                               "looked_at": ["birdseye/a.passive.png"]}}}
    assert judgement.check_validity(doc, ["a", "b"], CLASSES, req_dir) == []
    assert judgement.meaningful(doc) == {"a": CLASSES[0]}


@pytest.mark.parametrize("concretes, fragment", [
    ({"a": _judged()}, "b: 判定がありません"),                                  # every healthy concrete is judged
    ({"a": _judged(), "b": _judged(), "z": _judged()}, "z: facts.json の健全な"),
    ({"a": _judged(reason=" "), "b": _judged()}, "a: reason"),
    ({"a": _judged(looked_at=["birdseye/missing.png"]), "b": _judged()}, "missing.png がありません"),
    ({"a": _judged(looked_at=["../../etc/passwd"]), "b": _judged()}, "passwd がありません"),
    ({"a": _judged(expectation="made_up"), "b": _judged()}, "a: expectation は"),
    ({"a": _judged(meaningful="yes"), "b": _judged()}, "a: meaningful は true / false"),
])
def test_validity_problems(req_dir, concretes, fragment):
    problems = judgement.check_validity({"concretes": concretes}, ["a", "b"], CLASSES, req_dir)
    assert any(fragment in p for p in problems), problems


def _verdict(**over) -> dict:
    return {"results": {"a": {"v3.3": {"result": "pass", "reason": "回避"}, "v3.4": {"result": "fail", "reason": "衝突"}}},
            "regression": {"verdict": "REGRESSION_SUSPECTED", "reason": "v3.4 のみ衝突",
                           "cells": {"L": {"verdict": "REGRESSION_SUSPECTED", "reason": "同上"}}},
            "confidence": "high", "needs_human": False, "looked_at": ["birdseye/a.passive.png"], **over}


def test_verdict_complete(req_dir):
    assert judgement.check_verdict(_verdict(), ["a"], ["v3.3", "v3.4"], ["L"], req_dir) == []


@pytest.mark.parametrize("over, fragment", [
    ({"results": {"a": {"v3.3": {"result": "pass", "reason": "回避"}}}}, "results.a.v3.4"),
    ({"regression": {"verdict": "WORSE", "reason": "x"}}, "regression:"),
    ({"regression": {"verdict": "NO_REGRESSION", "reason": "x", "cells": {}}}, "regression.cells[L]"),
    ({"confidence": "sure"}, "confidence は"),
    ({"needs_human": "no"}, "needs_human は"),
])
def test_verdict_problems(req_dir, over, fragment):
    problems = judgement.check_verdict(_verdict(**over), ["a"], ["v3.3", "v3.4"], ["L"], req_dir)
    assert any(fragment in p for p in problems), problems
