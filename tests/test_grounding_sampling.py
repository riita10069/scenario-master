"""Deterministic seeded concretization per primary cover cell."""
import hashlib

import pytest

from src.common.paths import ROOT, logical_path
from src.common.units import to_si
from src.common.yamlio import load
from src.coverage.engine import cell_of, grid
from src.grounding.sampling import concretize, seed_of
from src.parser.profile import derive, load_logical, parse_file, violations

GATES = load(ROOT / "profile" / "gates.yaml")
FAMILY = "highway/cut_in_lht"


@pytest.fixture(scope="module")
def sc() -> dict:
    return load_logical(ROOT / "tests" / "fixtures" / "cut_in_lht_v0.osc")[1]


def _run(sc, request_id, n=3, filters=None):
    g = grid(sc)
    return concretize(sc, g, [(c, n) for c in g["cells"]], FAMILY, request_id, filters or {}, GATES)


def test_same_seed_gives_identical_files_and_other_request_differs(sc):
    a, _ = _run(sc, "REQ-41")
    b, _ = _run(sc, "REQ-41")
    c, _ = _run(sc, "REQ-42")
    assert [(x["id"], x["text"]) for x in a] == [(x["id"], x["text"]) for x in b]
    assert [x["text"] for x in a] != [x["text"] for x in c]
    assert seed_of(FAMILY, "REQ-41") == int(hashlib.sha256(
        b"highway/cut_in_lht:REQ-41:concretize").hexdigest()[:12], 16)


def test_concretes_satisfy_dsl_land_in_their_cell_and_reparse(sc, tmp_path):
    concretes, stats = _run(sc, "baseline", n=2)
    g = grid(sc)
    assert [c["id"] for c in concretes[:2]] == ["cut_in_lht-b001", "cut_in_lht-b002"]
    assert all(s["reachable"] for s in stats)
    for c in concretes:
        assert violations(sc, c["values"]) == []
        assert cell_of(g, c["values"]) == c["cell"]
        assert "# seed: " in c["text"] and "generator: src.grounding.sampling/" in c["text"]
        path = tmp_path / f"{c['id']}.osc"
        path.write_text(c["text"], encoding="utf-8")
        pins = parse_file(path)["extends"][0]["pins"]
        assert derive(sc, pins) == pytest.approx(c["values"])


def test_request_ids_and_extra_axis_filter(sc):
    lo, hi = to_si(10, "kph"), to_si(20, "kph")
    concretes, _ = _run(sc, "REQ-7", n=2, filters={"rel_speed": (lo, hi)})
    assert concretes[0]["id"] == "cut_in_lht-REQ-7-c001"
    assert all(lo - 1e-9 <= c["values"]["rel_speed"] <= hi + 1e-9 for c in concretes)


def test_cell_outside_the_space_generates_nothing(sc):
    g = grid(sc)
    cell = {"initial_gap": [10, 20], "ego_speed": g["cells"][0]["ego_speed"]}
    _, stats = concretize(sc, g, [(cell, 1)], FAMILY, "REQ-9", {}, GATES)
    assert (stats[0]["generated"], stats[0]["reachable"]) == (0, False)
