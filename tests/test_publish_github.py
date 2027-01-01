"""src.publish.github: change set, sandbox mirror, stale-token exit 5 without writes, dry-run flow."""
import json
import subprocess
import urllib.error
from pathlib import Path

import pytest

from src.common.exits import CREDENTIAL_STALE, INPUT_ERROR, OK
from src.publish import github

REQ = "REQ-41"
PNG = b"\x89PNG\r\n\x1a\n\x00\xff binary"


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


def _report(status: str = "ok", cls: str = "in_range") -> dict:
    return {"id": REQ, "class": cls, "status": status, "exit_code": 0, "verdict": "NO_REGRESSION",
            "counts": {"generated": 4, "excluded_by_constraint": 0, "discarded_by_gates": 1, "healthy": 3,
                       "meaningless": 1, "evaluated": 2, "valid": 2},
            "concretes": [{"id": "REQ-41-c001", "cell": "c1", "class": "cc_driver"}],
            "regression": {"baseline": "v3.3", "candidate": "v3.4", "verdict": "NO_REGRESSION", "reason": "差なし",
                           "cells": [{"cell": "c1", "n": 2, "baseline": {"fail": 0}, "candidate": {"fail": 0},
                                      "ai": {"verdict": "NO_REGRESSION", "reason": "差なし"}}]},
            "sut": {"v3.3": {"REQ-41-c001": {"result": "pass", "reason": "回避"}},
                    "v3.4": {"REQ-41-c001": {"result": "fail", "reason": "衝突"}}},
            "ai": {"confidence": "high", "needs_human": False},
            "coverage": {"before": [{"label": "c1", "hits": 0, "target": 2}],
                         "after": [{"label": "c1", "hits": 2, "target": 2}], "requested": ["c1"],
                         "weighted_before": 0.1, "weighted_after": 0.25}}


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Throwaway git repo: base commit = origin/main; working tree holds a request's change set."""
    _git(tmp_path, "init", "-q", "-b", "main")
    fam = tmp_path / "library/highway/cut_in_lht"
    (fam / "concrete").mkdir(parents=True)
    (fam / "cut_in_lht.osc").write_text("scenario cut_in_lht:\n", encoding="utf-8")
    (fam / "concrete/OLD.osc").write_text("old\n", encoding="utf-8")
    (tmp_path / "library/other").mkdir(parents=True)
    (tmp_path / "library/other/x.osc").write_text("x\n", encoding="utf-8")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "base")
    _git(tmp_path, "update-ref", "refs/remotes/origin/main", "HEAD")

    req = tmp_path / "evidence/requests" / REQ
    (req / "birdseye").mkdir(parents=True)
    (req / "request.yaml").write_text(
        f'id: {REQ}\nissue: 41\nfamily: highway/cut_in_lht\nkind: fill_coverage\nsummary: "隣車線 10–20 m"\n',
        encoding="utf-8")
    (req / "report.json").write_text(json.dumps(_report()), encoding="utf-8")
    (req / "report.md").write_text("# レポート\n", encoding="utf-8")
    (req / "rationale.md").write_text("根拠\n", encoding="utf-8")
    (req / "birdseye/REQ-41-c001.passive.png").write_bytes(PNG)
    (req / "video").mkdir()
    (req / "video/REQ-41-c001.gif").write_bytes(b"GIF89a")
    (req / "video/REQ-41-c001.mp4").write_bytes(b"mp4")
    (fam / "concrete/REQ-41-c001.osc").write_text("new\n", encoding="utf-8")
    (fam / "concrete/OLD.osc").unlink()
    (tmp_path / "library/other/x.osc").write_text("changed outside the family\n", encoding="utf-8")
    (tmp_path / "coverage").mkdir()
    (tmp_path / "coverage/SUMMARY.md").write_text("cov\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SF_BASE_REF", "origin/main")
    monkeypatch.delenv("AGENTS_SESSION_ID", raising=False)
    monkeypatch.delenv("SF_SESSION_ID", raising=False)
    return tmp_path


def test_changed_files_scope_includes_deletions_and_excludes_other_families(repo: Path) -> None:
    paths = github.changed_files(Path("evidence/requests") / REQ, "highway/cut_in_lht")
    assert paths == sorted(paths)
    assert "library/highway/cut_in_lht/concrete/OLD.osc" in paths          # deletion
    assert "library/highway/cut_in_lht/concrete/REQ-41-c001.osc" in paths
    assert f"evidence/requests/{REQ}/birdseye/REQ-41-c001.passive.png" in paths
    assert "coverage/SUMMARY.md" in paths
    assert "library/other/x.osc" not in paths


def test_stale_token_exits_5_mirrors_outputs_and_writes_nothing(repo: Path, tmp_path_factory,
                                                                monkeypatch: pytest.MonkeyPatch) -> None:
    outputs = tmp_path_factory.mktemp("outputs")
    monkeypatch.setenv("AGENTS_SESSION_ID", "sess_test")
    monkeypatch.setenv("SF_OUTPUTS_DIR", str(outputs))
    monkeypatch.setenv("GITHUB_TOKEN", "placeholder")
    calls = []

    def urlopen(req):
        calls.append((req.get_method(), req.full_url))
        raise urllib.error.HTTPError(req.full_url, 401, "Bad credentials", {}, None)

    monkeypatch.setattr(github.urllib.request, "urlopen", urlopen)
    assert github.publish(REQ) == CREDENTIAL_STALE
    assert all(method == "GET" for method, _ in calls)
    out = outputs / REQ
    listed = (out / github.CHANGED_LIST).read_text(encoding="utf-8").split()
    assert "library/highway/cut_in_lht/concrete/OLD.osc" in listed
    assert not (out / "library/highway/cut_in_lht/concrete/OLD.osc").exists()
    assert (out / f"evidence/requests/{REQ}/birdseye/REQ-41-c001.passive.png").read_bytes() == PNG


def test_dry_run_flow_and_body(repo: Path, capsys: pytest.CaptureFixture) -> None:
    assert github.publish(REQ, dry_run=True) == OK
    out = capsys.readouterr().out
    assert out.index("token probe") < out.index("POST /repos/")
    assert '"sha": null' in out                                   # deleted concrete in the tree
    assert "PUT /repos/riita10069/scenario-master/issues/0/labels" in out
    assert json.loads(out.strip().splitlines()[-1])["labels"] == ["in-range"]
    body = github.pr_body(REQ, _report(), Path("evidence/requests") / REQ, "o/r", "abc")
    assert f"https://raw.githubusercontent.com/o/r/abc/evidence/requests/{REQ}/birdseye/REQ-41-c001.passive.png" in body
    assert "<details>" in body
    assert f"https://raw.githubusercontent.com/o/r/abc/evidence/requests/{REQ}/video/REQ-41-c001.gif" in body
    assert f"https://github.com/o/r/blob/abc/evidence/requests/{REQ}/video/REQ-41-c001.mp4" in body
    assert "v3.4: **不合格**（衝突）" in body
    assert "POST /repos/riita10069/scenario-master/issues/41/comments" in out


def test_baseline_request_without_issue_skips_issue_comment(repo: Path, capsys: pytest.CaptureFixture) -> None:
    path = Path("evidence/requests") / REQ / "request.yaml"
    path.write_text(path.read_text(encoding="utf-8").replace("issue: 41", "issue: 0"), encoding="utf-8")
    assert github.publish(REQ, dry_run=True) == OK
    out = capsys.readouterr().out
    assert "/labels" in out
    assert "/comments" not in out


@pytest.mark.parametrize("status,cls,expected", [
    ("ok", "in_range", ["in-range"]),
    ("ok", "out_of_range", ["out-of-range", "needs-safety-approval"]),
    ("ai_escalated", "in_range", ["in-range", "needs-human"]),
    ("ok", "new_family", ["new-family", "needs-safety-approval"]),
])
def test_labels(status: str, cls: str, expected: list[str]) -> None:
    assert github.labels(_report(status, cls)) == expected


def test_gate_rejected_is_not_publishable(repo: Path) -> None:
    path = Path("evidence/requests") / REQ / "report.json"
    path.write_text(json.dumps(_report(status="rejected")), encoding="utf-8")
    assert github.publish(REQ, dry_run=True) == INPUT_ERROR
