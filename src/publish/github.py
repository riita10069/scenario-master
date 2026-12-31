"""Publish evidence/requests/REQ-n as a pull request via the GitHub REST Git Data API (stdlib only).

token probe -> blobs (base64, binary-safe) -> tree (base_tree = main head) -> commit -> create or
force-move ref factory/REQ-n -> create/update PR -> labels -> Issue comment. Re-publishing rebuilds the
commit on the current main, so the result depends only on the working tree. Run from the repository root.

Inside the agent sandbox (env AGENTS_SESSION_ID set) the change set is mirrored first to
/workspace/outputs/REQ-n/ with changed_files.txt. Sandbox env-var credentials are snapshotted when the
sandbox is created (Day-0 fact), so a 401 on the probe exits 5 (credential_stale) before any write and
agent/launch.py publishes the mirrored change set from the runner with a fresh App token.
"""
from __future__ import annotations

import base64
import json
import os
import shutil
import subprocess
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from src.common import yamlio
from src.common.exits import CREDENTIAL_STALE, INPUT_ERROR, OK

API = "https://api.github.com"
BASE_BRANCH = "main"
DEFAULT_REPO = "riita10069/scenario-master"
CHANGED_LIST = "changed_files.txt"
SAFETY_APPROVER = "@riita10069"  # demo stand-in for @a-sha/safety (see .github/CODEOWNERS)
# needs_human / disagreement are published as draft PRs so humans can judge with the evidence.
PUBLISHABLE = ("ok", "needs_human", "disagreement")
STATUS_JA = {"ok": "合格", "needs_human": "要人間判断（ポリシー）", "disagreement": "要人間判断（L3/L5 不一致）"}
VERDICT_JA = {"REGRESSION_SUSPECTED": "回帰の疑いあり", "NO_REGRESSION": "回帰なし", "INSUFFICIENT": "データ不足で判断保留"}


def _git(*args: str) -> list[str]:
    out = subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout
    return [line for line in out.splitlines() if line]


def base_ref() -> str:
    return os.environ.get("SF_BASE_REF", f"origin/{BASE_BRANCH}")


def changed_files(req_dir: Path, family: str) -> list[str]:
    """Repo-relative paths to commit: the request dir, library/<family>, coverage/ and the evidence index,
    each where it differs from the base ref (deleted paths included)."""
    scope = [req_dir.as_posix(), f"library/{family}", "coverage", "evidence/index.jsonl"]
    paths = set(_git("diff", "--name-only", base_ref(), "--", *scope))
    paths |= set(_git("ls-files", "--others", "--exclude-standard", "--", *scope))
    return sorted(paths)


def mirror_outputs(req_id: str, paths: list[str]) -> Path:
    """Copy the change set to <outputs>/REQ-n/ at repo-relative paths, plus the full path list."""
    dest = Path(os.environ.get("SF_OUTPUTS_DIR", "/workspace/outputs")) / req_id
    shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True)
    for path in paths:
        if Path(path).is_file():
            (dest / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, dest / path)
    (dest / CHANGED_LIST).write_text("".join(f"{p}\n" for p in paths), encoding="utf-8")
    return dest


class GitHub:
    def __init__(self, repo: str, token: str, dry_run: bool):
        self.repo, self.token, self.dry_run, self.n = repo, token, dry_run, 0

    def _request(self, method: str, url: str, body: dict | None = None) -> Any:
        req = urllib.request.Request(
            API + url,
            method=method,
            data=None if body is None else json.dumps(body).encode(),
            headers={
                "Authorization": f"Bearer {self.token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read() or b"{}")

    def _status(self, url: str) -> int:
        try:
            self._request("GET", url)
        except urllib.error.HTTPError as e:
            return e.code
        return 200

    def token_ok(self) -> bool:
        """False iff the token is missing or rejected (401). Read-only, so a stale token writes nothing."""
        if self.dry_run:
            print("GET /installation/repositories  (token probe)")
            return True
        if not self.token:
            return False
        code = self._status("/installation/repositories?per_page=1")
        if code == 403:  # a valid non-installation token (local user token): probe the repo instead
            code = self._status(f"/repos/{self.repo}")
        if code == 401:
            return False
        if code != 200:
            raise SystemExit(f"GitHub token probe failed: HTTP {code}")
        return True

    def call(self, method: str, path: str, body: dict | None = None, fake: Any = None) -> Any:
        url = f"/repos/{self.repo}{path}"
        if self.dry_run:
            self.n += 1
            shown = {k: (f"<{len(v)} base64 chars>" if k == "content" else v) for k, v in (body or {}).items()}
            if "body" in shown:
                shown["body"] = f"<{len(shown['body'])} chars>"
            print(f"{method} {url}" + (f" {json.dumps(shown, ensure_ascii=False, sort_keys=True)}" if body else ""))
            return fake if fake is not None else {"sha": f"<sha{self.n}>"}
        return self._request(method, url, body)


def labels(report: dict) -> list[str]:
    out = ["in-range"] if report["class"] == "in_range" else ["out-of-range", "needs-safety-approval"]
    return out + ([] if report["status"] == "ok" else ["needs-human"])


def _counts(report: dict) -> str:
    n = report.get("counts") or {}
    if not n:
        return "—"
    return (f"生成 {n['generated']} / 制約で事前除外 {n['excluded_by_constraint']} / シミュレーション前に棄却 "
            f"{n['discarded_pre_sim']} / シミュレーション {n['simulated']} / 棄却 {n['rejected']} / 有効 {n['valid']}")


def _fail_delta(reg: dict) -> str:
    measured = [c for c in reg.get("cells", []) if "baseline" in c]
    if not measured:
        return "—"
    return f"{sum(c['baseline']['fail'] for c in measured)} → {sum(c['candidate']['fail'] for c in measured)} 件"


def _coverage_delta(cov: dict) -> str:
    before = {c["label"]: c["hits"] for c in cov.get("before", [])}
    after = {c["label"]: c for c in cov.get("after", [])}
    req = [after[label] for label in cov.get("requested", []) if label in after]
    parts = []
    if req:
        reached = sum(c["hits"] >= c["target"] for c in req)
        parts.append(f"要求 {len(req)} セル: 有効 {sum(before.get(c['label'], 0) for c in req)} → "
                     f"{sum(c['hits'] for c in req)} 件（目標到達 {reached}/{len(req)}）")
    if "weighted_before" in cov and "weighted_after" in cov:
        parts.append(f"重み付きカバレッジ {cov['weighted_before']:.3f} → {cov['weighted_after']:.3f}")
    return "、".join(parts) or "—"


def summary_block(report: dict) -> str:
    reg = report.get("regression") or {}
    verdict = report.get("verdict")
    label_note = (f"`out-of-range` `needs-safety-approval`: 承認済み論理空間の変更を含むため、安全承認者 "
                  f"{SAFETY_APPROVER} の承認が必須" if report["class"] == "out_of_range"
                  else "`in-range`: 承認済み論理空間の範囲内（concrete の追加のみ）。通常レビュー 1 名でマージ可")
    if report["status"] != "ok":
        label_note += "／`needs-human`: ファクトリーが自動修正を止めました。人間の判断が必要です（draft PR）"
    rows = [
        ("結果", f"{STATUS_JA[report['status']]}（exit {report.get('exit_code', '—')}）"),
        ("回帰判定", f"**{verdict}**（{VERDICT_JA[verdict]}）{reg['baseline']} → {reg['candidate']}"
                    if verdict else "—（回帰比較なし）"),
        ("分類", f"`{report['class']}`"),
        ("件数", _counts(report)),
        ("FAIL（期待値違反）", _fail_delta(reg)),
        ("カバレッジ", _coverage_delta(report.get("coverage") or {})),
        ("L5（画像による AI 監査）", f"`{(report.get('l5') or {}).get('status', '—')}`"),
        ("ラベル", label_note),
    ]
    return "| 項目 | 内容 |\n|---|---|\n" + "\n".join(f"| {k} | {v} |" for k, v in rows)


def pr_body(req_id: str, report: dict, req_dir: Path, repo: str, commit_sha: str) -> str:
    rationale = _read(req_dir / "rationale.md").strip()
    report_md = _read(req_dir / "report.md").strip()
    images = "\n\n".join(
        f"![{p.stem}](https://raw.githubusercontent.com/{repo}/{commit_sha}/{p.as_posix()})"
        for p in sorted((req_dir / "birdseye").glob("*.png")))
    parts = [f"## 要約 {req_id}", summary_block(report),
             "合否は CI の `gate` が決定的に判定します（LLM は判定しません）。",
             "## エビデンス（俯瞰図）", images or "（なし）",
             "## 判断根拠（rationale.md）", rationale or "（なし）",
             "## ファクトリー報告（report.md）",
             f"<details><summary>report.md を表示</summary>\n\n{report_md}\n\n</details>",
             f"<!-- request: {req_id} -->"]
    session = os.environ.get("SF_SESSION_ID") or os.environ.get("AGENTS_SESSION_ID")
    if session:
        parts.append(f"<!-- session: {session} -->")
    return "\n\n".join(parts) + "\n"


def issue_comment(report: dict, pr_url: str) -> str:
    reg = report.get("regression") or {}
    cells = reg.get("cells", [])
    lines = []
    if cells:
        worse = sum(c["verdict"] == "REGRESSION_SUSPECTED" for c in cells)
        lines.append(f"{reg['candidate']} で悪化したか（{reg['baseline']} 比）: 依頼の {len(cells)} 条件中 {worse} 条件で"
                     "悪化の疑いあり（※ SUT はデモ用のモックで、実車の結果ではありません）。")
        lines.append("／".join(f"{c['cell']}: {VERDICT_JA[c['verdict']]}" for c in cells))
    else:
        lines.append("今回の依頼では SUT バージョン間の比較は行っていません。")
    lines.append(f"詳細と根拠: {pr_url}")
    if report["status"] != "ok":
        lines.append(f"ファクトリーの結果が `{report['status']}` のため、人間の判断が必要です（needs-human、draft PR）。")
    elif report["class"] == "out_of_range":
        lines.append("論理空間の変更を含むため、安全担当の承認待ちです。")
    else:
        lines.append("承認済みの範囲内なので、gate 通過後に通常レビューで承認・マージされる見込みです。")
    return "\n".join(lines)


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def _fail(req_id: str, message: str) -> int:
    print(json.dumps({"id": req_id, "status": "input_error", "exit_code": int(INPUT_ERROR), "error": message},
                     ensure_ascii=False))
    return INPUT_ERROR


def publish(req_id: str, dry_run: bool = False) -> int:
    req_dir = Path("evidence/requests") / req_id
    if not (req_dir / "request.yaml").is_file() or not (req_dir / "report.json").is_file():
        return _fail(req_id, f"{req_dir}: request.yaml and report.json are required (run `python -m src run` first)")
    request = yamlio.load(req_dir / "request.yaml")
    report = json.loads(_read(req_dir / "report.json"))
    if report.get("status") not in PUBLISHABLE or report.get("class") not in ("in_range", "out_of_range"):
        return _fail(req_id, f"report.json status `{report.get('status')}` is not publishable {PUBLISHABLE}")

    paths = changed_files(req_dir, request["family"])
    outputs = mirror_outputs(req_id, paths) if os.environ.get("AGENTS_SESSION_ID") else None
    repo = os.environ.get("GITHUB_REPOSITORY", DEFAULT_REPO)
    gh = GitHub(repo, os.environ.get("GITHUB_TOKEN", ""), dry_run)
    if not gh.token_ok():
        print(json.dumps({"id": req_id, "status": "credential_stale", "exit_code": int(CREDENTIAL_STALE),
                          "outputs": outputs.as_posix() if outputs else None}, ensure_ascii=False))
        return CREDENTIAL_STALE

    branch = f"factory/{req_id}"
    base_sha = gh.call("GET", f"/git/ref/heads/{BASE_BRANCH}", fake={"object": {"sha": "<main_sha>"}})["object"]["sha"]
    base_tree = gh.call("GET", f"/git/commits/{base_sha}", fake={"tree": {"sha": "<main_tree>"}})["tree"]["sha"]
    tree = []
    for path in paths:
        p = Path(path)
        sha = None
        if p.is_file():
            sha = gh.call("POST", "/git/blobs",
                          {"content": base64.b64encode(p.read_bytes()).decode(), "encoding": "base64"})["sha"]
        tree.append({"path": path, "mode": "100644", "type": "blob", "sha": sha})
    tree_sha = gh.call("POST", "/git/trees", {"base_tree": base_tree, "tree": tree})["sha"]
    summary = request["summary"]
    commit_sha = gh.call("POST", "/git/commits",
                         {"message": f"{req_id}: {summary}", "tree": tree_sha, "parents": [base_sha]})["sha"]

    existing = gh.call("GET", f"/git/matching-refs/heads/{branch}", fake=[])
    if any(r["ref"] == f"refs/heads/{branch}" for r in existing):
        gh.call("PATCH", f"/git/refs/heads/{branch}", {"sha": commit_sha, "force": True})
    else:
        gh.call("POST", "/git/refs", {"ref": f"refs/heads/{branch}", "sha": commit_sha})

    title = f"[{req_id}] {summary}"
    body = pr_body(req_id, report, req_dir, repo, commit_sha)
    owner = repo.split("/")[0]
    prs = gh.call("GET", f"/pulls?head={owner}:{branch}&state=open", fake=[])
    if prs:
        pr = gh.call("PATCH", f"/pulls/{prs[0]['number']}", {"title": title, "body": body})
    else:
        pr = gh.call("POST", "/pulls", {"title": title, "head": branch, "base": BASE_BRANCH, "body": body,
                                        "draft": report["status"] != "ok"},
                     fake={"number": 0, "html_url": f"https://github.com/{repo}/pull/<new>"})

    pr_labels = labels(report)
    gh.call("PUT", f"/issues/{pr['number']}/labels", {"labels": pr_labels})
    if request["issue"]:  # REQ-0 (library baseline) has no Issue; the PR itself carries the labels
        gh.call("POST", f"/issues/{request['issue']}/comments", {"body": issue_comment(report, pr["html_url"])})
    print(json.dumps({"id": req_id, "status": "published", "exit_code": int(OK), "pr_url": pr["html_url"],
                      "labels": pr_labels, "files": len(paths)}, ensure_ascii=False))
    return OK
