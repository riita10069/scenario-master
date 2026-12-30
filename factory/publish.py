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


def pr_body(req_id: str, report_md: str, rationale_md: str) -> str:
    parts = [f"## 依頼 {req_id}", "## 判断根拠（rationale.md）", rationale_md.strip() or "（なし）",
             "## ファクトリー報告（report.md）", report_md.strip() or "（なし）",
             "## 承認について",
             "合否は CI の `gate` が決定的に判定します。LLM は判定しません。"
             "`logical.osc` の変更は CODEOWNERS（安全承認者）の承認が必須です。"]
    if os.environ.get("AGENTS_SESSION_ID"):
        parts.append(f"<!-- session: {os.environ['AGENTS_SESSION_ID']} -->")
    return "\n\n".join(parts) + "\n"


def verdict_summary(report: dict) -> str:
    reg = report.get("regression") or {}
    lines = [f"- 総合: **{report.get('verdict')}**（{reg.get('baseline')} → {reg.get('candidate')}）"]
    for c in reg.get("cells", []):
        fails = f", FAIL {c['baseline']['fail']}→{c['candidate']['fail']}" if "baseline" in c else ""
        why = f" — {'; '.join(c['reasons'])}" if c.get("reasons") else ""
        lines.append(f"- {c['cell']}: **{c['verdict']}**（n={c['n']}{fails}）{why}")
    return "\n".join(lines)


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
    body = pr_body(req_id, _read(req_dir / "report.md"), _read(req_dir / "rationale.md"))
    owner = repo.split("/")[0]
    prs = gh.call("GET", f"/pulls?head={owner}:{branch}&state=open", fake=[])
    if prs:
        pr = gh.call("PATCH", f"/pulls/{prs[0]['number']}", {"title": title, "body": body})
    else:
        pr = gh.call("POST", "/pulls", {"title": title, "head": branch, "base": BASE_BRANCH, "body": body},
                     fake={"number": 0, "html_url": f"https://github.com/{repo}/pull/<new>"})

    labels = ["in-range"] if cls == "in_range" else ["out-of-range", "needs-safety-approval"]
    gh.call("PUT", f"/issues/{pr['number']}/labels", {"labels": labels})
    gh.call("POST", f"/issues/{issue}/comments", {"body": (
        f"{req_id} の PR を作成/更新しました: {pr['html_url']}\n\n"
        f"分類: `{cls}`\n\n回帰判定:\n{verdict_summary(report)}\n\n"
        "※ マージ可否は CI `gate` と安全承認者のレビューで決まります。")})
    print(pr["html_url"])
    return 0
