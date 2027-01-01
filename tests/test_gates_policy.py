"""Policy: classification, cover-metric ownership, no-narrowing, requested cells, request validation, attempts cap."""
import copy
import json

import pytest

from src import cli
from src.common import exits
from src.common.paths import ROOT, logical_path, manifest_path
from src.common.yamlio import load
from src.coverage.engine import cell_label, grid
from src.gates import policy
from src.parser.profile import load_logical

FAMILY = "highway/cut_in_lht"


@pytest.fixture(scope="module")
def sc() -> dict:
    return load_logical(ROOT / "tests" / "fixtures" / "cut_in_lht_v0.osc")[1]


def test_identical_space_is_in_range(sc):
    assert policy.classify_models(sc, copy.deepcopy(sc)) == ("in_range", [])
    assert policy.cover_policy(sc, sc) == [] and policy.narrowing(sc, sc) == []


def test_widening_is_out_of_range_but_allowed(sc):
    head = copy.deepcopy(sc)
    head["parameters"]["initial_gap"].update(min_si=10.0, src="[10m..80m]")
    cls, diff = policy.classify_models(sc, head)
    assert cls == "out_of_range" and diff == ["initial_gap: [20m..80m] -> [10m..80m]"]
    assert policy.narrowing(sc, head) == []


def test_shrinking_a_range_is_narrowing(sc):
    head = copy.deepcopy(sc)
    head["parameters"]["ego_speed"].update(min_si=90 / 3.6, src="[90kph..120kph]")
    assert len(policy.narrowing(sc, head)) == 1


def test_range_change_needs_a_new_provenance_entry(sc):
    manifest = load(manifest_path(FAMILY))
    head = copy.deepcopy(sc)
    head["parameters"]["initial_gap"].update(min_si=10.0, src="[10m..80m]")
    assert policy.unsourced_range_changes(sc, copy.deepcopy(sc), manifest, manifest) == []
    assert policy.unsourced_range_changes(sc, head, manifest, manifest) == ["initial_gap"]
    reworded = copy.deepcopy(manifest)
    reworded["provenance"][0]["note"] = "注記だけを書き換えた"  # same (kind, ref, clause): not a new basis
    assert policy.unsourced_range_changes(sc, head, manifest, reworded) == ["initial_gap"]
    sourced = copy.deepcopy(manifest)
    sourced["provenance"].append({"kind": "field", "ref": "Issue #14",
                                  "clause": "評価ログ: 初期車間 12 m の割り込みで減速開始が遅い",
                                  "parameters": ["initial_gap"]})
    assert policy.unsourced_range_changes(sc, head, manifest, sourced) == []


def test_cover_metric_belongs_to_safety_team(sc):
    head = copy.deepcopy(sc)
    gap = next(c for c in head["cover"] if c["name"] == "initial_gap")
    gap["buckets"]["items"] = [x for x in gap["buckets"]["items"] if x["value"] != 40]
    assert any("40" in v for v in policy.cover_policy(sc, head))
    head = copy.deepcopy(sc)
    primary = next(c for c in head["cover"] if "target" in c)
    head["cover"].append({**copy.deepcopy(primary), "name": "my_metric"})
    assert any("my_metric" in v for v in policy.cover_policy(sc, head))


def test_requested_cells_outside_space_and_filters(sc):
    g = grid(sc)
    req = {"requested_cells": [{"initial_gap": [20, 40], "ego_speed": [80, 120], "rel_speed": [10, 30]}]}
    cells, bad, filters, labels = policy.requested_cells(req, sc, g, cell_label)
    assert len(cells) == 2 and bad == [] and labels == {"rel_speed": "10–30 kph"}
    req = {"requested_cells": [{"initial_gap": [10, 20], "ego_speed": [80, 100]}]}
    _, bad, _, _ = policy.requested_cells(req, sc, g, cell_label)
    assert any("範囲の縮小" in b for b in bad)


def write_request(tmp_path, monkeypatch, **over) -> str:
    monkeypatch.setattr(policy, "request_dir", lambda r: tmp_path / r)
    req = {"id": "REQ-7", "issue": 7, "source_type": "ai_engineer", "family": FAMILY, "kind": "fill_coverage",
           "summary": "s", "requested_cells": [{"initial_gap": [40, 60], "ego_speed": [100, 120]}],
           "safety_case": ["S-HW-03"], "regression_check": {"baseline": "v3.3", "candidate": "v3.4"}, **over}
    (tmp_path / "REQ-7").mkdir()
    (tmp_path / "REQ-7" / "request.yaml").write_text(json.dumps(req), encoding="utf-8")
    return "REQ-7"


def test_request_validation(tmp_path, monkeypatch):
    assert policy.load_request(write_request(tmp_path, monkeypatch))["duplicates_of"] == []


@pytest.mark.parametrize("over", [{"kind": "rewrite"}, {"source_type": "x"}, {"safety_case": ["S-NOPE"]},
                                  {"requested_cells": [{"initial_gap": [60, 40]}]},
                                  {"regression_check": {"baseline": "v9", "candidate": "v3.4"}}])
def test_request_validation_errors(tmp_path, monkeypatch, over):
    with pytest.raises(policy.InputError):
        policy.load_request(write_request(tmp_path, monkeypatch, **over))


def test_attempt_cap_is_needs_human(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli, "request_dir", lambda r: tmp_path / r)
    (tmp_path / "REQ-7").mkdir()
    cap = cli.gate(cli.engine.load_gates(), "policy.max_attempts")
    hist = [{"attempt": i + 1, "exit_code": 1} for i in range(cap)]
    (tmp_path / "REQ-7" / "attempts.json").write_text(json.dumps(hist), encoding="utf-8")
    assert cli.cmd_run("REQ-7", None) == exits.NEEDS_HUMAN
    assert "試行上限" in capsys.readouterr().out
