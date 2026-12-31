"""L0 over every library file, both ANTLR grammars, and gates.yaml completeness."""
from pathlib import Path

from src.common.paths import ROOT, rel
from src.common.yamlio import gate, load
from src.parser.l0 import run_l0

LIBRARY_FILES = sorted((ROOT / "library").rglob("*.osc"))


def test_l0_passes_all_library_files():
    assert LIBRARY_FILES
    rows = run_l0(LIBRARY_FILES)
    assert len(rows) == 3 * len(LIBRARY_FILES)
    failed = [r for r in rows if not r["passed"]]
    assert not failed, failed
    assert {r["verdict"] for r in rows if r["check"] == "antlr:py-osc2"} == {"pass"}
    limits = [r for r in rows if r["verdict"] == "limitation"]
    assert all(r["check"] == "antlr:carla" and "namespace" in r["detail"] for r in limits)
    assert all(r["detail"].startswith("library/") for r in limits)  # repo-relative: identical in any checkout
    assert str(ROOT) not in repr(rows)


def test_l0_rejects_grammar_error(tmp_path):
    bad = tmp_path / "bad.osc"
    bad.write_text("scenario x:\n    ego: vehicle\n    ) oops\n", encoding="utf-8")
    rows = {r["check"]: r for r in run_l0([Path(bad)])}
    assert set(rows) == {"profile", "antlr:py-osc2", "antlr:carla"}
    assert all(not r["passed"] and r["verdict"] == "fail" for r in rows.values())
    assert f"{rel(bad)}:3" in rows["profile"]["detail"]


def _leaves(node, prefix=""):
    if isinstance(node, dict) and "value" in node:
        yield prefix, node
    elif isinstance(node, dict):
        for k, v in node.items():
            yield from _leaves(v, f"{prefix}.{k}" if prefix else k)


def test_gates_yaml_every_entry_has_source():
    gates = load(ROOT / "profile" / "gates.yaml")
    leaves = [(k, v) for k, v in _leaves({k: v for k, v in gates.items() if k not in ("version", "profiles")})]
    assert len(leaves) > 40
    for key, entry in leaves:
        assert set(entry) == {"value", "unit", "source", "owner"}, key
        assert entry["source"].strip() and entry["owner"] == "@a-sha/safety", key
    assert gate(gates, "l4.min_ttc_without_cut_in_s") == 4.0
    assert gate(gates, "policy.max_attempts") == 3
    assert gate(gates, "freshness.max_age_days") == 7
    assert gate(gates, "l5.detail") == "original"
