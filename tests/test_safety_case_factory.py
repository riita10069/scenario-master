"""cases.yaml CI check and coverage/safety_case.md report on a throw-away repository copy."""
import json
import shutil
from pathlib import Path

import pytest

from src.common import yamlio
from src.coverage import safety_case as sc

ROOT = Path(__file__).resolve().parents[1]
CUT_IN = ["S-HW-03", "S-HW-11", "S-HW-19", "S-HW-26"]


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    for rel in (sc.CATALOGUE, sc.FACTORY_STATUS):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, tmp_path / rel)
    manifest = tmp_path / "library/highway/cut_in_lht/manifest.yaml"
    manifest.parent.mkdir(parents=True)
    yamlio.dump_file(manifest, {"safety_case": CUT_IN, "gates_profile": "a-sha-highway-v0"})
    (tmp_path / "profile").mkdir()
    yamlio.dump_file(tmp_path / sc.GATES, {"profiles": {"a-sha-highway-v0": {
        "levels": ["L0", "L1", "L2", "L3", "L4", "L5", "L6"], "description": "test"}}})
    sc.generate(tmp_path)
    return tmp_path


def _cases(repo: Path) -> dict:
    return yamlio.load(repo / sc.CASES)


def test_generated_cases_pass_check(repo: Path) -> None:
    assert sc.check(repo) == []


def test_committed_cases_yaml_is_current() -> None:
    assert sc.check(ROOT) == []


def test_manifest_links_make_rows_implemented(repo: Path) -> None:
    rows = {s["id"]: s["factory"] for s in _cases(repo)["scenarios"]}
    for sid in CUT_IN:
        assert rows[sid]["status"] == "implemented"
        assert rows[sid]["families"] == ["highway/cut_in_lht"]
    assert rows["S-HW-02"] | {"reason": ""} == {"status": "planned", "families": [], "reason": "",
                                                 "reason_key": "traffic_level", "backlog": ["B-02"], "priority": "P1"}
    assert rows["S-PD-01"]["status"] == "out_of_scope" and rows["S-PD-01"]["backlog"] == ["B-17"]
    assert rows["S-GR-01"]["status"] == "design_only"


def test_check_fails_on_duplicated_id(repo: Path) -> None:
    cases = _cases(repo)
    cases["scenarios"].append(dict(cases["scenarios"][0]))
    yamlio.dump_file(repo / sc.CASES, cases)
    problems = sc.check(repo)
    assert f"{sc.CASES}: ID {cases['scenarios'][0]['id']} appears 2 times" in problems


def test_check_fails_on_missing_id(repo: Path) -> None:
    cases = _cases(repo)
    cases["other"]["conflicts"] = [c for c in cases["other"]["conflicts"] if c["id"] != "C-17"]
    yamlio.dump_file(repo / sc.CASES, cases)
    assert f"{sc.CASES}: ID C-17 from {sc.CATALOGUE} is missing" in sc.check(repo)


def test_check_fails_when_manifest_link_is_not_regenerated(repo: Path) -> None:
    manifest = repo / "library/highway/cut_in_lht/manifest.yaml"
    yamlio.dump_file(manifest, {"safety_case": [*CUT_IN, "S-HW-02"], "gates_profile": "a-sha-highway-v0"})
    assert any("not the generated content" in p for p in sc.check(repo))


def test_manifest_with_unknown_id_is_rejected(repo: Path) -> None:
    manifest = repo / "library/highway/cut_in_lht/manifest.yaml"
    yamlio.dump_file(manifest, {"safety_case": ["S-HW-99"], "gates_profile": "a-sha-highway-v0"})
    with pytest.raises(sc.CatalogueError, match="S-HW-99"):
        sc.build(repo)


def test_factory_status_may_not_hand_set_implemented(repo: Path) -> None:
    cfg = yamlio.load(repo / sc.FACTORY_STATUS)
    cfg["rows"]["S-HW-02"] = {"status": "implemented", "reason": "traffic_level"}
    yamlio.dump_file(repo / sc.FACTORY_STATUS, cfg)
    with pytest.raises(sc.CatalogueError, match="derived from library manifests"):
        sc.build(repo)


def test_report_is_deterministic_and_lists_evidence(repo: Path) -> None:
    index = repo / sc.EVIDENCE_INDEX
    index.parent.mkdir()
    records = [{"seq": n, "request_id": f"REQ-{n}", "family": "highway/cut_in_lht", "manifest_sha256": f"{n}" * 64,
                "prev_chain_sha256": "", "chain_sha256": "", "recorded_at": f"2026-12-3{n}T00:00:00Z"} for n in (0, 1)]
    index.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
    assert sc.report(repo) == 0
    first = (repo / sc.REPORT).read_bytes()
    assert sc.report(repo) == 0
    assert (repo / sc.REPORT).read_bytes() == first
    text = first.decode("utf-8")
    row = next(line for line in text.splitlines() if line.startswith("| S-HW-03 |"))
    assert "highway/cut_in_lht" in row and "L0, L1, L2, L3, L4, L5, L6" in row
    assert "REQ-1（seq 1" in row and "covered" in row and "REQ-0" not in row
    assert "2026-12-3" not in text
    assert "| **計** | 4 | 50 | 80 | 198 | 332 |" in text


def test_report_marks_implemented_rows_partial_without_evidence(repo: Path) -> None:
    sc.report(repo)
    row = next(x for x in (repo / sc.REPORT).read_text(encoding="utf-8").splitlines() if x.startswith("| S-HW-26 |"))
    assert "| partial | — |" in row


def test_planned_rows_are_ordered_by_priority(repo: Path) -> None:
    sc.report(repo)
    text = (repo / sc.REPORT).read_text(encoding="utf-8")
    section = text.split("## 3.")[1].split("## 4.")[0]
    priorities = [line.split("|")[1].strip() for line in section.splitlines() if line.startswith("| P")]
    assert priorities == sorted(priorities) and priorities[0] == "P1" and priorities[-1] == "P3"
