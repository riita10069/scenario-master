"""safety_case/CATALOGUE.md → cases.yaml extraction."""
from collections import Counter
from pathlib import Path

import pytest

from src.coverage import safety_case as sc

ROOT = Path(__file__).resolve().parents[1]
CATALOGUE_MD = (ROOT / sc.CATALOGUE).read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def cases() -> dict:
    return sc.extract(CATALOGUE_MD)


def test_row_counts_match_catalogue(cases: dict) -> None:
    topics = Counter("sub" if t["parent"] else "main" for t in cases["topics"])
    assert topics == {"main": 55, "sub": 10}
    assert len(cases["claims"]) == 13
    assert Counter(s["group"] for s in cases["scenarios"]) == {
        "S-HW": 58, "S-PD": 70, "S-VM": 21, "S-FL": 43, "S-HM": 34, "S-OD": 21, "S-GR": 65, "S-ML": 20}
    other = {k: len(v) for k, v in cases["other"].items()}
    assert other == {"odd": 43, "competencies": 29, "waymo47": 47, "argument_patterns": 19, "coverage_metrics": 10,
                     "toolchain_checks": 18, "backlog": 20, "reference_drivers": 11, "conflicts": 17,
                     "exclusions": 7, "products": 5, "ul4600": 9, "unverified": 43}


def test_cut_in_rows_are_the_b01_backlog(cases: dict) -> None:
    rows = {s["id"]: s for s in cases["scenarios"]}
    assert rows["S-HW-03"]["source_ids"]["jama"] == "No4"
    assert all("カットイン" in rows[i]["title"] for i in ("S-HW-03", "S-HW-11", "S-HW-19", "S-HW-26"))
    b01 = next(b for b in cases["other"]["backlog"] if b["id"] == "B-01")
    assert b01["targets"] == ["S-HW-03", "S-HW-11", "S-HW-19", "S-HW-26"]


def test_backlog_ranges_groups_and_cross_group_lists(cases: dict) -> None:
    backlog = {b["id"]: b["targets"] for b in cases["other"]["backlog"]}
    assert backlog["B-06"] == [*(f"S-FL-{n}" for n in (30, 31, 32, 33, 34, 41, 42, 43)),
                               *(f"S-HM-{n}" for n in range(15, 25))]
    assert backlog["B-17"] == sorted(s["id"] for s in cases["scenarios"] if s["group"] == "S-PD")
    assert backlog["B-20"][:5] == ["B-01", "B-02", "B-03", "B-04", "B-05"]
    assert len(backlog["B-20"]) == 5 + 20


def test_ditto_cells_take_the_row_above(cases: dict) -> None:
    rows = {s["id"]: s for s in cases["scenarios"]}
    assert rows["S-FL-02"]["details"]["試験手段"] == rows["S-FL-01"]["details"]["試験手段"] == "故障注入（HIL、トラック）"


def test_topic_applicability_and_estimate_marker(cases: dict) -> None:
    topics = {t["id"]: t for t in cases["topics"]}
    assert topics["T-18"]["applicability"] == {"l2plus": True, "l3": False, "e2e": True}
    assert topics["T-43"]["applicability"] is None
    assert topics["T-43a"]["parent"] == "T-43"
    assert topics["T-05"]["certainty"] == "estimate"
    assert topics["T-01"]["certainty"] == "fact"


def test_unverified_items_are_numbered_with_category(cases: dict) -> None:
    items = cases["other"]["unverified"]
    assert [u["id"] for u in items] == [f"U-{n:02d}" for n in range(1, 44)]
    assert items[0]["category"] == "JAMA / SAKURA / ISO 34502"


def test_duplicate_row_id_in_catalogue_is_rejected() -> None:
    line = next(x for x in CATALOGUE_MD.split("\n") if x.startswith("| G1 |"))
    with pytest.raises(sc.CatalogueError, match="duplicate ID G1"):
        sc.extract(CATALOGUE_MD.replace(line, f"{line}\n{line}"))


def test_unknown_id_table_is_rejected() -> None:
    bad = CATALOGUE_MD.replace("| ID | 不一致 | 処理 |", "| ID | 不一致 | 対処 |")
    with pytest.raises(sc.CatalogueError, match="unknown header"):
        sc.extract(bad)
