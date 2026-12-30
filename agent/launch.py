"""Start or continue a Scenario Factory agent session (OpenAI Agents API).

  python agent/launch.py start --issue N [--dry-run]
  python agent/launch.py review --pr N [--dry-run]
  python agent/launch.py mint-token          # local only; Actions uses create-github-app-token

The sandbox never holds a GitHub token. The agent mirrors its outputs into
/workspace/outputs/REQ-N/; after the turn this script downloads those artifacts into the local
checkout, re-runs `factory verify`, and runs `factory publish` with GITHUB_TOKEN from the runner.

Env: GITHUB_TOKEN (App installation token), GITHUB_REPOSITORY (owner/repo),
OPENAI_API_KEY (or ~/.config/openai/key locally), ESMINI_BIN.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
import uuid
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
REPO = os.environ.get("GITHUB_REPOSITORY", "riita10069/scenario-master-demo")
MODEL = "gpt-6.3-astra"
SPEND_LIMIT_CENTS = 300
ESMINI_URL = "https://github.com/esmini/esmini/releases/download/v3.13.0/esmini-bin_Linux.zip"
OUTPUTS = "/workspace/outputs"
SESSION_MARKER = re.compile(r"<!--\s*session:\s*(sess_[A-Za-z0-9_-]+)\s*-->")
REQ_IN_BRANCH = re.compile(r"^factory/(REQ-\d+)$")

# Data-class rule: only the issue text leaves GitHub, after replacing SUT/product names.
# Keys are matched case-sensitively as whole words; see README "仮名化".
PSEUDONYMS = {
    "E2E": "SUT-A",
    "ProPilot": "PRODUCT-X",
    "Highway Assist": "FEATURE-H",
}


def pseudonymise(text: str) -> str:
    for real, alias in PSEUDONYMS.items():
        text = re.sub(rf"\b{re.escape(real)}\b", alias, text)
    return text


def gh(method: str, path: str, body: dict | None = None) -> dict:
    req = urllib.request.Request(
        f"https://api.github.com{path}",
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


def openai_client():
    from openai import OpenAI

    key = os.environ.get("OPENAI_API_KEY") or Path("~/.config/openai/key").expanduser().read_text().strip()
    return OpenAI(api_key=key)


def session_payload(issue: dict) -> dict:
    n = issue["number"]
    return {
        "agent": {
            "model": MODEL,
            "instructions": (ROOT / "agent" / "instructions.md").read_text(encoding="utf-8"),
            "reasoning": {"effort": "medium"},
        },
        "environment": {
            "type": "openai_hosted",
            "container_size": "medium",
            "network": {"access": "restricted", "allowed_domains": ["github.com", "release-assets.githubusercontent.com"]},
            "setup_commands": [
                {"command": f"git clone https://github.com/{REPO}.git repo"},
                {
                    "command": f"curl -fsSL -o /tmp/esmini.zip {ESMINI_URL} && unzip -q /tmp/esmini.zip -d /tmp/esmini"
                    " && mkdir -p .esmini && mv /tmp/esmini/esmini/bin .esmini/bin",
                    "cwd": "/workspace/repo",
                },
                {"command": "python3 -m factory --help", "cwd": "/workspace/repo"},
            ],
        },
        "input": (
            f"リポジトリ: {REPO}（/workspace/repo）\nIssue #{n}: {pseudonymise(issue['title'])}\n\n"
            f"{pseudonymise(issue.get('body') or '')}\n\n"
            f"このリクエストを REQ-{n} として処理し、成果物を {OUTPUTS}/REQ-{n}/ に出力してください。"
        ),
        "metadata": {"request_id": f"REQ-{n}-{uuid.uuid4().hex[:8]}", "issue": str(n), "repo": REPO},
        "spend_control": {"limit": SPEND_LIMIT_CENTS},
    }


def stream_turn(stream, t0: float, on_created=None):
    with stream.with_result_collection():
        for ev in stream:
            t = getattr(ev, "type", "")
            if t == "agent.session.created":
                print(f"session: {ev.session.id}", flush=True)
                if on_created:
                    on_created(ev.session.id)
            if "delta" not in t:
                print(f"[{time.time() - t0:6.1f}s] {t}", flush=True)
        result = stream.get_final_result()
    print("=== output_text\n" + (result.output_text or ""))
    print(json.dumps({"session_id": result.session_id, "turn_id": result.turn_id, "elapsed_s": round(time.time() - t0, 1)}))
    return result


def allowed(rel: str, req_id: str) -> bool:
    p = PurePosixPath(rel)
    if p.is_absolute() or ".." in p.parts:
        return False
    return rel == "coverage.json" or p.parts[0] == "families" or p.parts[:2] == ("requests", req_id)


def download_outputs(client, result, req_id: str) -> None:
    """Copy this turn's artifacts under /workspace/outputs/REQ-n/ into the checkout at the same paths."""
    prefix = f"{OUTPUTS}/{req_id}/"
    arts = client.beta.agents.sessions.artifacts
    got = []
    for art in arts.list(result.session_id):
        if art.turn_id != result.turn_id or not art.path.startswith(prefix):
            continue
        rel = art.path[len(prefix):]
        if rel == "changed_files.txt":
            continue
        if not allowed(rel, req_id):
            sys.exit(f"artifact outside allowed paths: {rel}")
        dest = ROOT / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        with arts.with_streaming_response.content(art.id, session_id=result.session_id) as resp:
            resp.stream_to_file(dest)
        got.append(rel)
    if not got:
        sys.exit(f"no artifacts under {prefix} in turn {result.turn_id}")
    print("downloaded:\n  " + "\n  ".join(sorted(got)))


def verify_and_publish(req_id: str, session_id: str, dry_run: bool) -> int:
    report_path = ROOT / "requests" / req_id / "report.json"
    # classify writes status needs_human on policy violations; no status means run never completed.
    report = json.loads(report_path.read_text(encoding="utf-8")) if report_path.exists() else {}
    status = report.get("status", "missing")
    if status != "ok":
        # Nothing verifiable to publish; hand the request back to a human on the Issue.
        body = (f"{req_id}: ファクトリーの結果が `{status}` のため PR は作成しません。人間の判断が必要です"
                f"（needs_human）。session `{session_id}`")
        print(body)
        if not dry_run:
            gh("POST", f"/repos/{REPO}/issues/{req_id.split('-')[1]}/comments", {"body": body})
        return 2
    env = {**os.environ, "AGENTS_SESSION_ID": session_id}
    for cmd in (["verify", req_id], ["publish", req_id] + (["--dry-run"] if dry_run else [])):
        print("$ python -m factory", " ".join(cmd), flush=True)
        rc = subprocess.run([sys.executable, "-m", "factory", *cmd], cwd=ROOT, env=env).returncode
        if rc:
            return rc
    return 0


def cmd_start(args) -> int:
    if args.dry_run:
        issue = {"number": args.issue, "title": "<issue title>", "body": "<issue body>"}
        payload = session_payload(issue)
        payload["agent"]["instructions"] = f"<agent/instructions.md: {len(payload['agent']['instructions'])} chars>"
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    issue = gh("GET", f"/repos/{REPO}/issues/{args.issue}")
    client = openai_client()

    def acknowledge(session_id: str) -> None:
        gh("POST", f"/repos/{REPO}/issues/{args.issue}/comments",
           {"body": f"Agent が受け付けました / session `{session_id}`"})

    result = stream_turn(client.beta.agents.sessions.create(**session_payload(issue), stream=True), time.time(),
                         acknowledge)
    req_id = f"REQ-{args.issue}"
    download_outputs(client, result, req_id)
    return verify_and_publish(req_id, result.session_id, False)


def cmd_review(args) -> int:
    if args.dry_run:
        pr = {"body": "<!-- session: sess_example -->", "head": {"ref": "factory/REQ-41"}}
        reviews = [{"state": "CHANGES_REQUESTED", "body": "<review body>"}]
    else:
        pr = gh("GET", f"/repos/{REPO}/pulls/{args.pr}")
        reviews = gh("GET", f"/repos/{REPO}/pulls/{args.pr}/reviews?per_page=100")
    m = SESSION_MARKER.search(pr.get("body") or "")
    b = REQ_IN_BRANCH.match(pr["head"]["ref"])
    if not m or not b:
        sys.exit(f"PR #{args.pr}: session marker or factory/REQ-n branch not found")
    session_id, req_id = m.group(1), b.group(1)
    review = [r for r in reviews if r["state"] == "CHANGES_REQUESTED"][-1]
    text = (
        f"PR #{args.pr}（{req_id}）にレビュー（changes requested）が付きました。指摘に対応して "
        f"`python -m factory run {req_id}` を再実行し、main からの変更全体を {OUTPUTS}/{req_id}/ に出力し直してください。\n\n"
        f"{pseudonymise(review['body'] or '')}"
    )
    if args.dry_run:
        print(json.dumps({"session_id": session_id, "input": text}, ensure_ascii=False, indent=2))
        return verify_and_publish(req_id, session_id, True) if args.with_publish else 0
    client = openai_client()
    result = stream_turn(client.beta.agents.sessions.stream(session_id, input=text), time.time())
    download_outputs(client, result, req_id)
    return verify_and_publish(req_id, session_id, False)


def cmd_mint_token(args) -> int:
    import jwt  # PyJWT, local use only

    pem = Path("~/.config/github/agent_app.pem").expanduser().read_text()
    now = int(time.time())
    app_jwt = jwt.encode({"iat": now - 60, "exp": now + 540, "iss": os.environ["APP_ID"]}, pem, algorithm="RS256")
    os.environ["GITHUB_TOKEN"] = app_jwt
    inst = gh("GET", f"/repos/{REPO}/installation")
    tok = gh("POST", f"/app/installations/{inst['id']}/access_tokens")
    print(tok["token"])  # intended for `export GITHUB_TOKEN=$(...)`
    return 0


def main() -> int:
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("start")
    s.add_argument("--issue", type=int, required=True)
    s.add_argument("--dry-run", action="store_true")
    r = sub.add_parser("review")
    r.add_argument("--pr", type=int, required=True)
    r.add_argument("--dry-run", action="store_true")
    r.add_argument("--with-publish", action="store_true", help="with --dry-run: also run publish --dry-run")
    sub.add_parser("mint-token")
    args = p.parse_args()
    return {"start": cmd_start, "review": cmd_review, "mint-token": cmd_mint_token}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
