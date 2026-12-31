"""Hash-chained evidence ledger: append, verify, and tamper detection (content, date, manifest)."""
import json

import pytest

from src.evidence import bundle, ledger


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(ledger, "manifest_file", lambda r: tmp_path / r / "manifest.json")
    index = tmp_path / "index.jsonl"
    for req in ("REQ-1", "REQ-2"):
        (tmp_path / req).mkdir()
        (tmp_path / req / "manifest.json").write_text(json.dumps({"request": req}), encoding="utf-8")
        ledger.append(req, "highway/cut_in_lht", path=index, recorded_at="2026-12-31T00:00:00+00:00")
    return tmp_path, index


def test_chain_verifies_and_links(env):
    _, index = env
    recs = ledger.read(index)
    assert [r["seq"] for r in recs] == [1, 2] and recs[0]["prev_chain_sha256"] == ledger.GENESIS
    assert recs[1]["prev_chain_sha256"] == recs[0]["chain_sha256"]
    assert ledger.verify_chain(index) == []


def test_recorded_at_is_outside_content_but_inside_chain(env):
    _, index = env
    rec = ledger.read(index)[0]
    later = {**rec, "recorded_at": "2027-01-01T00:00:00+00:00"}
    assert ledger.content_sha256(later) == ledger.content_sha256(rec)
    assert ledger.chain_sha256(later) != rec["chain_sha256"]


@pytest.mark.parametrize("field,value", [("recorded_at", "2027-01-01T00:00:00+00:00"), ("family", "x/y")])
def test_edited_line_breaks_chain(env, field, value):
    _, index = env
    lines = index.read_text(encoding="utf-8").splitlines()
    first = json.loads(lines[0])
    first[field] = value
    index.write_text("\n".join([json.dumps(first)] + lines[1:]) + "\n", encoding="utf-8")
    assert any("改ざん" in p for p in ledger.verify_chain(index))


def test_tampered_manifest_detected(env):
    tmp, index = env
    (tmp / "REQ-2" / "manifest.json").write_text("{}", encoding="utf-8")
    assert any("REQ-2" in p for p in ledger.verify_chain(index))


def test_manifest_file_hashes_detect_edits(tmp_path, monkeypatch):
    monkeypatch.setattr(bundle, "ROOT", tmp_path)
    f = tmp_path / "a.json"
    f.write_text("1", encoding="utf-8")
    man = {"outputs": {"a.json": bundle.sha256_file(f)}}
    assert bundle.verify_files(man) == []
    f.write_text("2", encoding="utf-8")
    assert len(bundle.verify_files(man)) == 1
