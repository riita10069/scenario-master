"""Publish requests/REQ-n as a PR via the GitHub REST Git Data API (stdlib only).

blobs (base64) -> tree (base_tree = main head) -> commit -> create/update ref -> create/update PR
-> labels -> issue comment. Re-publishing force-moves the branch to a fresh commit on main and
updates the PR, so the result depends only on the working tree.
"""
import base64
import json
import os
import re
import subprocess
import urllib.request
from pathlib import Path

from .report import VERDICT_JA

API = "https://api.github.com"
BASE_BRANCH = "main"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def _field(yaml_text: str, key: str) -> str:
    m = re.search(rf"^{key}:\s*\"?([^\"#\n]+?)\"?\s*(#.*)?$", yaml_text, re.M)
    if not m:
        raise SystemExit(f"request.yaml: missing `{key}`")
    return m.group(1).strip()


def _git(*args: str) -> list[str]:
    out = subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout
    return [line for line in out.splitlines() if line]


def changed_files(req_dir: Path, family: str) -> list[str]:
    """Paths to commit: all of requests/REQ-n plus families/<family>/** and coverage.json differing from base."""
    scope = [f"families/{family}", "coverage.json"]
    base = os.environ.get("FACTORY_BASE_REF", f"origin/{BASE_BRANCH}")
    paths = {p.as_posix() for p in req_dir.rglob("*") if p.is_file()}
    paths |= set(_git("diff", "--name-only", base, "--", *scope))
    paths |= set(_git("ls-files", "--others", "--exclude-standard", "--", *scope))
    return sorted(paths)


class GitHub:
    def __init__(self, repo: str, dry_run: bool):
        self.repo, self.dry_run, self.n = repo, dry_run, 0

    def call(self, method: str, path: str, body: dict | None = None, fake: dict | None = None) -> dict:
        url = f"/repos/{self.repo}{path}"
        if self.dry_run:
            self.n += 1
            shown = {k: (f"<{len(v)} base64 chars>" if k == "content" else v) for k, v in (body or {}).items()}
            print(f"{method} {url}" + (f" {json.dumps(shown, ensure_ascii=False)}" if body else ""))
            return fake if fake is not None else {"sha": f"<sha{self.n}>"}
        req = urllib.request.Request(
            API + url,
            method=method,
            data=None if body is None else json.dumps(body).encode(),
            headers={
                "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read() or b"{}")


SAFETY_APPROVER = "@riita10069"
PLAIN_VERDICT = {"REGRESSION_SUSPECTED": "悪化の疑いあり", "NO_REGRESSION": "悪化は見られず",
                 "INSUFFICIENT": "データ不足で判断保留"}


def _labels(cls: str) -> list[str]:
    return ["in-range"] if cls == "in_range" else ["out-of-range", "needs-safety-approval"]


def _fail_delta(reg: dict) -> str:
    measured = [c for c in reg.get("cells", []) if "baseline" in c]
    if not measured:
        return "—"
    return f"{sum(c['baseline']['fail'] for c in measured)} → {sum(c['candidate']['fail'] for c in measured)} 件"


def _coverage_delta(cov: dict) -> str:
    before = {c["label"]: c["hits"] for c in cov.get("before", [])}
    after = {c["label"]: c for c in cov.get("after", [])}
    req = [after[label] for label in cov.get("requested", []) if label in after]
    if not req:
        return "—"
    hits_before = sum(before.get(c["label"], 0) for c in req)
    reached = sum(c["hits"] >= c["target"] for c in req)
    return f"要求 {len(req)} セル: 有効 {hits_before} → {sum(c['hits'] for c in req)} 件（目標到達 {reached}/{len(req)}）"


def summary_block(report: dict) -> str:
    reg, n = report.get("regression") or {}, report["counts"]
    verdict = report.get("verdict")
    label_note = (f"`out-of-range` `needs-safety-approval`: 承認済み論理空間の変更を含むため、"
                  f"安全承認者 {SAFETY_APPROVER} の承認が必須" if report["class"] == "out_of_range"
                  else "`in-range`: 承認済み論理空間の範囲内（concrete の追加のみ）。通常レビュー 1 名でマージ可")
    rows = [
        ("回帰判定", f"**{verdict}**（{VERDICT_JA.get(verdict, '回帰比較なし')}）"
                    + (f" {reg['baseline']} → {reg['candidate']}" if reg else "")),
        ("分類", f"`{report['class']}`"),
        ("件数", f"生成 {n['generated']} / 制約で事前除外 {n['excluded_by_constraint']} / "
                 f"シミュレーション {n['simulated']} / 棄却 {n['rejected']} / 有効 {n['valid']}"),
        ("FAIL（期待値違反）", _fail_delta(reg)),
        ("カバレッジ", _coverage_delta(report.get("coverage") or {})),
        ("ラベル", label_note),
    ]
    return "| 項目 | 内容 |\n|---|---|\n" + "\n".join(f"| {k} | {v} |" for k, v in rows)


def pr_body(req_id: str, report: dict, rationale_md: str, report_md: str, repo: str, commit_sha: str) -> str:
    svgs = [e for e in report.get("evidence", []) if e.endswith(".svg")]
    images = "\n\n".join(
        f"![{e}](https://raw.githubusercontent.com/{repo}/{commit_sha}/requests/{req_id}/evidence/{e})" for e in svgs)
    parts = [f"## 要約 {req_id}", summary_block(report),
             "合否は CI の `gate` が決定的に判定します（LLM は判定しません）。",
             "## エビデンス", images or "（なし）",
             "## 判断根拠（rationale.md）", rationale_md.strip() or "（なし）",
             "## ファクトリー報告（report.md）",
             f"<details><summary>report.md を表示</summary>\n\n{report_md.strip()}\n\n</details>"]
    if os.environ.get("AGENTS_SESSION_ID"):
        parts.append(f"<!-- session: {os.environ['AGENTS_SESSION_ID']} -->")
    return "\n\n".join(parts) + "\n"


def issue_comment(report: dict, pr_url: str) -> str:
    reg = report.get("regression") or {}
    cells = reg.get("cells", [])
    if cells:
        worse = sum(c["verdict"] == "REGRESSION_SUSPECTED" for c in cells)
        line1 = (f"{reg['candidate']} で悪化したか（{reg['baseline']} 比）: 依頼の {len(cells)} 条件中 {worse} 条件で悪化の疑いあり"
                 "（※ SUT はデモ用のモックで、実車の結果ではありません）。")
        # Drop parameter names ("initial_gap 10–20 m" -> "10–20 m") to keep the comment short.
        line2 = "／".join(f"{re.sub(r'[a-z]+_[a-z_]+ ', '', c['cell'])}: {PLAIN_VERDICT[c['verdict']]}" for c in cells)
    else:
        line1, line2 = "今回の依頼では SUT バージョン間の比較は行っていません。", ""
    line3 = f"詳細と根拠: {pr_url}"
    line4 = ("論理空間の変更を含むため、安全担当の承認待ちです。" if report["class"] == "out_of_range"
             else "承認済みの範囲内なので、gate 通過後に通常レビューで承認・マージされる見込みです。")
    return "\n".join(line for line in (line1, line2, line3, line4) if line)


def publish(req_id: str, dry_run: bool = False) -> int:
    req_dir = Path("requests") / req_id
    request_yaml = _read(req_dir / "request.yaml")
    issue, family = int(_field(request_yaml, "issue")), _field(request_yaml, "family")
    report = json.loads(_read(req_dir / "report.json") or "{}")
    cls = report.get("class")
    if cls not in ("in_range", "out_of_range"):
        raise SystemExit("report.json: run `python -m factory classify` first")
    repo = os.environ.get("GITHUB_REPOSITORY", "riita10069/scenario-master-demo")
    gh = GitHub(repo, dry_run)
    branch = f"factory/{req_id}"

    base_sha = gh.call("GET", f"/git/ref/heads/{BASE_BRANCH}", fake={"object": {"sha": "<main_sha>"}})["object"]["sha"]
    base_tree = gh.call("GET", f"/git/commits/{base_sha}", fake={"tree": {"sha": "<main_tree>"}})["tree"]["sha"]
    tree = []
    for path in changed_files(req_dir, family):
        p = Path(path)
        if not p.exists():
            tree.append({"path": path, "mode": "100644", "type": "blob", "sha": None})
            continue
        blob = gh.call("POST", "/git/blobs", {"content": base64.b64encode(p.read_bytes()).decode(), "encoding": "base64"})
        tree.append({"path": path, "mode": "100644", "type": "blob", "sha": blob["sha"]})
    tree_sha = gh.call("POST", "/git/trees", {"base_tree": base_tree, "tree": tree})["sha"]
    summary = _field(request_yaml, "summary")
    commit_sha = gh.call("POST", "/git/commits",
                         {"message": f"{req_id}: {summary}", "tree": tree_sha, "parents": [base_sha]})["sha"]

    existing = gh.call("GET", f"/git/matching-refs/heads/{branch}", fake=[])
    if any(r["ref"] == f"refs/heads/{branch}" for r in existing):
        gh.call("PATCH", f"/git/refs/heads/{branch}", {"sha": commit_sha, "force": True})
    else:
        gh.call("POST", "/git/refs", {"ref": f"refs/heads/{branch}", "sha": commit_sha})

    title = f"[{req_id}] {summary}"
    body = pr_body(req_id, report, _read(req_dir / "rationale.md"), _read(req_dir / "report.md"), repo, commit_sha)
    owner = repo.split("/")[0]
    prs = gh.call("GET", f"/pulls?head={owner}:{branch}&state=open", fake=[])
    if prs:
        pr = gh.call("PATCH", f"/pulls/{prs[0]['number']}", {"title": title, "body": body})
    else:
        pr = gh.call("POST", "/pulls", {"title": title, "head": branch, "base": BASE_BRANCH, "body": body},
                     fake={"number": 0, "html_url": f"https://github.com/{repo}/pull/<new>"})

    gh.call("PUT", f"/issues/{pr['number']}/labels", {"labels": _labels(cls)})
    gh.call("POST", f"/issues/{issue}/comments", {"body": issue_comment(report, pr["html_url"])})
    print(pr["html_url"])
    return 0
