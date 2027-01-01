"""Start or continue the Steward session for a GitHub event (runs in GitHub Actions).

  python agent/launch.py issue  --number N [--dry-run]
  python agent/launch.py review --pr N     [--dry-run]
  python agent/launch.py merged --pr N [--release URL] [--dry-run]

One session per request: request_id = "<owner/repo>#issue-<n>". It is resolved by
sessions.list(metadata={"request_id": ...}) across all pages; when absent, a session is created from the
saved Steward agent (SF_STEWARD_AGENT_ID) with the vault (SF_VAULT_ID). Each event is sent as a new turn
and streamed to the log.

Independent review (Agents API outcomes): before an issue/review turn an outcome is set on the session, so a
separate evaluator model checks the agent's judgement files (validity.yaml, verdict.yaml) against the
evidence in the workspace after the turn. On needs_revision the agent revises in follow-up turns (at most
launch.outcome.max_iterations evaluations). The final evaluation is posted on the PR and labelled
`ai-review:pass` / `ai-review:needs-revision`. The merge close-out turn clears the outcome first.

Runner fallback: sandbox env-var credentials are snapshotted at sandbox creation (Day-0 verified), so a
long-lived session's GITHUB_TOKEN goes stale after rotation and `python -m src publish` exits 5 inside the
sandbox. The turn's final JSON then reports publish exit 5; this script downloads the change set the
publisher mirrored to /workspace/outputs/REQ-n/, re-runs `python -m src verify REQ-n` and publishes with the
runner's fresh App token.

Env: GITHUB_TOKEN (App installation token), GITHUB_REPOSITORY, OPENAI_API_KEY (or ~/.config/openai/key),
SF_STEWARD_AGENT_ID, SF_VAULT_ID (repo variables written by agent/deploy.py).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path, PurePosixPath
from types import SimpleNamespace
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.common.exits import CREDENTIAL_STALE, NEEDS_HUMAN  # noqa: E402

OUTPUTS = "/workspace/outputs"
CHANGED_LIST = "changed_files.txt"
REQ_IN_BRANCH = re.compile(r"^factory/(REQ-(\d+))$")

# Data-class rule: only issue/review text leaves GitHub, after replacing SUT and product names with
# pseudonyms. Keys match case-sensitively as whole words; see README「仮名化」.
PSEUDONYMS = {
    "E2E": "SUT-A",
    "ProPilot": "PRODUCT-X",
    "Highway Assist": "FEATURE-H",
}


def pseudonymise(text: str) -> str:
    for real, alias in PSEUDONYMS.items():
        text = re.sub(rf"\b{re.escape(real)}\b", alias, text)
    return text


def load_config() -> dict:
    return yaml.safe_load((ROOT / "agent" / "agents.yaml").read_text(encoding="utf-8"))


REPO = os.environ.get("GITHUB_REPOSITORY") or load_config()["repo"]


def gh(method: str, path: str, body: dict | None = None) -> Any:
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


def openai_client() -> Any:
    from openai import OpenAI

    key = os.environ.get("OPENAI_API_KEY") or Path("~/.config/openai/key").expanduser().read_text().strip()
    return OpenAI(api_key=key)


def request_id(issue: int) -> str:
    return f"{REPO}#issue-{issue}"


def create_payload(issue: int) -> dict:
    return {
        "agent_id": os.environ.get("SF_STEWARD_AGENT_ID", "<SF_STEWARD_AGENT_ID>"),
        "vault_ids": [os.environ.get("SF_VAULT_ID", "<SF_VAULT_ID>")],
        "metadata": {"request_id": request_id(issue), "issue": str(issue), "repo": REPO},
        "spend_control": {"limit": load_config()["launch"]["spend_limit"]},
    }


def resolve_session(client: Any, issue: int) -> tuple[str, bool]:
    """(session_id, created). The newest live session tagged with this request_id wins; all pages are scanned.
    Sessions in a terminal `failed` state cannot take new turns, so they are skipped (the evidence they left
    stays retrievable by ID)."""
    rid = request_id(issue)
    found = [s for s in client.beta.agents.sessions.list(metadata={"request_id": rid})
             if (s.metadata or {}).get("request_id") == rid and s.status != "failed"]
    if found:
        return max(found, key=lambda s: s.created_at).id, False
    return client.beta.agents.sessions.create(**create_payload(issue)).id, True


def outcome_criteria(req_id: str) -> str:
    d = f"/workspace/repo/evidence/requests/{req_id}"
    return (
        f"あなたは Scenario Factory の独立審査役です。{d}/ の証拠ファイルと /workspace/repo のファミリー定義だけを見て、"
        "エージェントの判定を審査してください（会話は見えません）。\n"
        "1. facts.json の健全な具体シナリオすべてについて、validity.yaml の meaningful が、鳥瞰図 birdseye/<id>.passive.png"
        "（画像を実際に開いて見る）と kpis/<id>.passive.json の事実に合っているか。library/<family>/functional.md の外乱と"
        "危険が実際に起きているものだけが meaningful: true か。\n"
        "2. expectation（期待クラス）が基準ドライバーの結果 kpis/<id>.reference.json と profile/gates.yaml の coverage.classes の"
        "basis に合っているか。\n"
        "3. verdict.yaml の各 SUT の pass/fail が sut_facts.json、kpis/<id>.<sut>.json、birdseye/<id>.<sut>.png と期待クラスに"
        "照らして正しいか。regression の判定が個々の判定から導けるか。\n"
        "4. reason が見た事実（時刻、車間、衝突の有無）を具体的に書いているか。\n"
        "validity.yaml や verdict.yaml が無い（ポリシー違反や入力エラーで止まった）場合は、facts.json / sut_facts.json から"
        "その停止が妥当かだけを確かめ、妥当なら pass としてください。\n"
        "問題があれば needs_revision とし、どの具体シナリオのどの判定が、どの証拠のどの値と矛盾するかを具体的に書いてください。"
    )


def set_outcome(client: Any, session_id: str, req_id: str) -> None:
    cfg = load_config()["launch"]["outcome"]
    client.beta.agents.sessions.events.create(session_id, events=[{
        "type": "agent.session.input.set_outcome",
        "outcome": {"model": cfg["model"], "input": outcome_criteria(req_id), "max_iterations": cfg["max_iterations"]}}])


def clear_outcome(client: Any, session_id: str) -> None:
    if client.beta.agents.sessions.retrieve(session_id).outcome is not None:
        client.beta.agents.sessions.events.create(session_id, events=[{"type": "agent.session.input.clear_outcome"}])


ROOT_TURN_DONE = {"completed", "failed", "cancelled"}
EVAL_DONE = {"completed", "failed", "interrupted"}


def _next_root_turn(client: Any, session_id: str, after: int, deadline: float, poll: float) -> Any | None:
    """The first root turn created after `after` (unix s) once it has finished, or None at the deadline."""
    while time.time() < deadline:
        turns = [t for t in client.beta.agents.sessions.turns.list(session_id)
                 if t.subagent_id is None and t.created_at > after]
        done = sorted((t for t in turns if t.status in ROOT_TURN_DONE), key=lambda t: t.created_at)
        if done:
            return done[0]
        time.sleep(poll)
    return None


def await_review(client: Any, session_id: str, turn_id: str) -> tuple[str, Any | None]:
    """Follow the outcome evaluations from `turn_id` through any revision turns: (final turn id, final evaluation)."""
    cfg = load_config()["launch"]
    S = client.beta.agents.sessions
    outcome = S.retrieve(session_id).outcome
    if outcome is None:
        return turn_id, None
    deadline = time.time() + cfg["review_wait_s"]
    turn = S.turns.retrieve(turn_id, session_id=session_id)
    while time.time() < deadline:
        ev = next((e for e in S.outcome_evaluations.list(outcome.id, session_id=session_id, order="asc", limit=100)
                   if e.turn_id == turn.id), None)
        if ev is None or ev.status not in EVAL_DONE:
            time.sleep(cfg["busy_poll_s"])
            continue
        print(f"outcome evaluation {ev.iteration}: {ev.status} {ev.verdict}\n{ev.feedback or ''}", flush=True)
        if ev.status == "completed" and ev.verdict == "needs_revision" and ev.iteration < outcome.max_iterations:
            nxt = _next_root_turn(client, session_id, turn.created_at, deadline, cfg["busy_poll_s"])
            if nxt is None:
                return turn.id, ev
            print(f"revision turn {nxt.id}: {nxt.status}", flush=True)
            turn = nxt
            continue
        return turn.id, ev
    return turn.id, None


def turn_output(client: Any, session_id: str, turn_id: str) -> str:
    """Text of the last assistant message of a turn (items are listed newest first)."""
    for it in client.beta.agents.sessions.items.list(session_id):
        d = it.model_dump()
        if d["type"] == "message" and d.get("role") == "assistant" and d.get("turn_id") == turn_id:
            return "".join(c.get("text", "") for c in d.get("content") or [])
    return ""


def report_review(req_id: str, issue_no: int, evaluation: Any | None) -> None:
    """Post the independent evaluator's verdict on the request's PR (or its Issue when no PR exists)."""
    verdict = evaluation.verdict if evaluation is not None and evaluation.status == "completed" else None
    label = {"pass": "ai-review:pass", "needs_revision": "ai-review:needs-revision"}.get(verdict)
    text = ("独立 AI 審査（Agents API outcome、会話を見ない別の評価モデルが証拠ファイルだけを見て審査）: "
            + (f"**{verdict}**（{evaluation.iteration} 回目）\n\n{evaluation.feedback or ''}" if verdict else
               "審査結果を取得できませんでした（人が証拠を確認してください）"))
    owner = REPO.split("/")[0]
    prs = gh("GET", f"/repos/{REPO}/pulls?head={owner}:factory/{req_id}&state=open")
    target = prs[0]["number"] if prs else issue_no
    gh("POST", f"/repos/{REPO}/issues/{target}/comments", {"body": text})
    if label and prs:
        stale = {"ai-review:pass", "ai-review:needs-revision"} - {label}
        for name in stale:
            if any(lb["name"] == name for lb in prs[0].get("labels", [])):
                gh("DELETE", f"/repos/{REPO}/issues/{target}/labels/{urllib.parse.quote(name)}")
        gh("POST", f"/repos/{REPO}/issues/{target}/labels", {"labels": [label]})


def header(req_id: str, session_id: str) -> str:
    return (f"リポジトリ: {REPO}（/workspace/repo）\n依頼 ID: {req_id}\nセッション: {session_id}\n"
            f"publish の前に `export AGENTS_SESSION_ID={session_id}` を設定してください。\n")


def issue_input(issue: dict, session_id: str) -> str:
    n = issue["number"]
    labels = ", ".join(sorted(label["name"] for label in issue.get("labels", [])))
    return (header(f"REQ-{n}", session_id)
            + f"\n新しいシナリオ依頼です。agent/steward.md の Phase 0 から順に進め、publish してください。\n"
              f"Issue #{n}: {pseudonymise(issue['title'])}\nラベル: {labels}\n\n{pseudonymise(issue.get('body') or '')}\n")


def review_input(pr: dict, req_id: str, review: dict, comments: list[dict], session_id: str) -> str:
    lines = [f"- `{c['path']}`: {pseudonymise(c['body'])}" for c in comments]
    return (header(req_id, session_id)
            + f"\nPR #{pr['number']}（{req_id}、ブランチ {pr['head']['ref']}）にレビュー（changes requested）が付きました。"
              "agent/steward.md の「レビュー指摘」に従って対応し、run と publish をやり直してください。\n\n"
              f"レビュー本文:\n{pseudonymise(review.get('body') or '')}\n\n" + ("行コメント:\n" + "\n".join(lines) if lines else ""))


def merged_input(pr: dict, req_id: str, release: str, session_id: str) -> str:
    return (header(req_id, session_id)
            + f"\nPR #{pr['number']}（{req_id}）が main にマージされました。リリース: {release or '（なし）'}\n"
              "agent/steward.md の「マージ後のクローズ」に従い、Issue にまとめのコメントを書いて Issue を閉じ、"
              "他の open な scenario-request Issue への影響（重複・前提の変化）を確認してください。publish は不要です。\n")


def stream_turn(client: Any, session_id: str, text: str) -> Any:
    t0 = time.time()
    stream = client.beta.agents.sessions.stream(session_id, input=text)
    with stream.with_result_collection():
        for ev in stream:
            t = getattr(ev, "type", "")
            if "delta" not in t:
                print(f"[{time.time() - t0:6.1f}s] {t}", flush=True)
        result = stream.get_final_result()
    print("=== output_text\n" + (result.output_text or ""))
    print(json.dumps({"session_id": result.session_id, "turn_id": result.turn_id,
                      "elapsed_s": round(time.time() - t0, 1)}))
    return result


def final_json(output_text: str) -> dict:
    """The Steward's final JSON (agent/steward.md「最終返答」): the last JSON object with a `req_id`."""
    text, decoder = output_text or "", json.JSONDecoder()
    for start in reversed([i for i, ch in enumerate(text) if ch == "{"]):
        try:
            obj, _ = decoder.raw_decode(text[start:])
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and "req_id" in obj:
            return obj
    raise SystemExit("turn output has no final JSON with req_id")


def allowed(rel: str, req_id: str) -> bool:
    p = PurePosixPath(rel)
    if p.is_absolute() or ".." in p.parts or not p.parts:
        return False
    return (p.parts[:3] == ("evidence", "requests", req_id) or rel == "evidence/index.jsonl"
            or p.parts[0] in ("library", "coverage"))


def download_outputs(client: Any, result: Any, req_id: str) -> None:
    """Copy this turn's artifacts under /workspace/outputs/REQ-n/ into the checkout at the same paths, and
    delete the paths changed_files.txt lists without an artifact (deleted in the sandbox)."""
    prefix = f"{OUTPUTS}/{req_id}/"
    arts = client.beta.agents.sessions.artifacts
    got: dict[str, str] = {}
    for art in arts.list(result.session_id):
        if art.turn_id == result.turn_id and art.path.startswith(prefix):
            got[art.path[len(prefix):]] = art.id
    if CHANGED_LIST not in got:
        raise SystemExit(f"no {CHANGED_LIST} under {prefix} in turn {result.turn_id}")
    for rel in sorted(got):
        if rel != CHANGED_LIST and not allowed(rel, req_id):
            raise SystemExit(f"artifact outside allowed paths: {rel}")
    with arts.with_streaming_response.content(got[CHANGED_LIST], session_id=result.session_id) as resp:
        listed = resp.read().decode("utf-8").split()
    for rel in listed:
        if not allowed(rel, req_id):
            raise SystemExit(f"{CHANGED_LIST} lists a path outside allowed paths: {rel}")
        dest = ROOT / rel
        if rel in got:
            dest.parent.mkdir(parents=True, exist_ok=True)
            with arts.with_streaming_response.content(got[rel], session_id=result.session_id) as resp:
                resp.stream_to_file(dest)
        else:
            dest.unlink(missing_ok=True)
    print("downloaded:\n  " + "\n  ".join(sorted(listed)))


def runner_publish(req_id: str, session_id: str) -> int:
    env = {**os.environ, "SF_SESSION_ID": session_id}
    env.pop("AGENTS_SESSION_ID", None)  # the runner is not the sandbox: no /workspace/outputs mirror
    for cmd in (["verify", req_id], ["publish", req_id]):
        print("$ python -m src", " ".join(cmd), flush=True)
        rc = subprocess.run([sys.executable, "-m", "src", *cmd], cwd=ROOT, env=env).returncode
        if rc:
            return rc
    return 0


def after_turn(client: Any, result: Any, req_id: str) -> int:
    """result: {session_id, turn_id, output_text} of the final turn (after any revision turns)."""
    final = final_json(result.output_text)
    publish_rc = (final.get("publish") or {}).get("exit_code")
    if publish_rc == CREDENTIAL_STALE:
        print(f"{req_id}: sandbox token is stale (publish exit 5) -> runner fallback", flush=True)
        download_outputs(client, result, req_id)
        return runner_publish(req_id, result.session_id)
    return int(publish_rc or 0)  # needs_human / not published are normal outcomes reported on GitHub


BUSY = {"in_progress"}                  # a turn is still running: wait for it


def wait_until_free(client: Any, session_id: str) -> str:
    """Poll until the session leaves `in_progress` (bounded by launch.busy_wait_s); return its status."""
    cfg = load_config()["launch"]
    deadline = time.time() + cfg["busy_wait_s"]
    while True:
        status = client.beta.agents.sessions.retrieve(session_id).status
        if status not in BUSY or time.time() > deadline:
            return status
        time.sleep(cfg["busy_poll_s"])


def unavailable(issue_no: int, session_id: str, status: str, close_out: str | None) -> int:
    """The session cannot take a turn (e.g. `budget_reached`). Merge close-out is deterministic and done here;
    any other event is handed to a human (label needs-human) instead of silently starting a second session."""
    note = f"Steward セッション `{session_id}` が `{status}` のため、このイベントを処理できません。"
    if close_out is not None:
        gh("POST", f"/repos/{REPO}/issues/{issue_no}/comments", {"body": f"{close_out}\n\n（{note}ランナーがクローズしました）"})
        gh("PATCH", f"/repos/{REPO}/issues/{issue_no}", {"state": "closed", "state_reason": "completed"})
        return 0
    gh("POST", f"/repos/{REPO}/issues/{issue_no}/labels", {"labels": ["needs-human"]})
    gh("POST", f"/repos/{REPO}/issues/{issue_no}/comments",
       {"body": f"{note}人の判断が必要です（費用上限の引き上げ、または新しいセッションでのやり直し）。"})
    return NEEDS_HUMAN


def run_event(issue_no: int, req_id: str, make_input: Any, dry_run: bool, publishes: bool,
              close_out: str | None = None) -> int:
    if dry_run:
        print(json.dumps({"resolve": {"metadata": {"request_id": request_id(issue_no)}},
                          "create_if_absent": create_payload(issue_no),
                          "turn_input": make_input("<session_id>")}, ensure_ascii=False, indent=2))
        return 0
    client = openai_client()
    session_id, created = resolve_session(client, issue_no)
    print(f"session: {session_id} ({'created' if created else 'resumed'})", flush=True)
    if created:
        gh("POST", f"/repos/{REPO}/issues/{issue_no}/comments",
           {"body": f"Steward が受け付けました / session `{session_id}`"})
    else:
        status = wait_until_free(client, session_id)
        if status != "idle":
            print(f"session status: {status}", flush=True)
            return unavailable(issue_no, session_id, status, close_out)
    if publishes:
        set_outcome(client, session_id, req_id)   # a fresh outcome per event: the evaluator reviews this work
    else:
        clear_outcome(client, session_id)         # the close-out turn is not reviewed
    result = stream_turn(client, session_id, make_input(session_id))
    if not publishes:
        return 0
    final_turn, evaluation = await_review(client, session_id, result.turn_id)
    done = result
    if final_turn != result.turn_id:  # the agent revised after the evaluator's feedback; use its last report
        text = turn_output(client, session_id, final_turn)
        try:
            final_json(text)
            done = SimpleNamespace(session_id=session_id, turn_id=final_turn, output_text=text)
        except SystemExit:
            print(f"revision turn {final_turn} has no final JSON; using turn {result.turn_id}", flush=True)
    rc = after_turn(client, done, req_id)
    report_review(req_id, issue_no, evaluation)
    return rc


def pr_request(pr_no: int, dry_run: bool) -> tuple[dict, str, int]:
    pr = ({"number": pr_no, "head": {"ref": "factory/REQ-41"}} if dry_run
          else gh("GET", f"/repos/{REPO}/pulls/{pr_no}"))
    m = REQ_IN_BRANCH.match(pr["head"]["ref"])
    if not m:
        raise SystemExit(f"PR #{pr_no}: head branch is not factory/REQ-n")
    return pr, m.group(1), int(m.group(2))


def cmd_issue(args: argparse.Namespace) -> int:
    issue = ({"number": args.number, "title": "<issue title>", "body": "<issue body>",
              "labels": [{"name": "scenario-request"}]} if args.dry_run
             else gh("GET", f"/repos/{REPO}/issues/{args.number}"))
    return run_event(args.number, f"REQ-{args.number}", lambda sid: issue_input(issue, sid), args.dry_run, True)


def cmd_review(args: argparse.Namespace) -> int:
    pr, req_id, n = pr_request(args.pr, args.dry_run)
    if args.dry_run:
        review, comments = {"id": 0, "body": "<review body>"}, [{"path": "<path>", "body": "<comment>"}]
    else:
        reviews = gh("GET", f"/repos/{REPO}/pulls/{args.pr}/reviews?per_page=100")
        review = [r for r in reviews if r["state"] == "CHANGES_REQUESTED"][-1]
        comments = gh("GET", f"/repos/{REPO}/pulls/{args.pr}/reviews/{review['id']}/comments?per_page=100")
    return run_event(n, req_id, lambda sid: review_input(pr, req_id, review, comments, sid), args.dry_run, True)


def cmd_merged(args: argparse.Namespace) -> int:
    pr, req_id, n = pr_request(args.pr, args.dry_run)
    close_out = (f"PR #{pr['number']}（{req_id}）が main にマージされました。配布物: {args.release or '（なし）'}\n"
                 f"証拠一式: evidence/requests/{req_id}/")
    return run_event(n, req_id, lambda sid: merged_input(pr, req_id, args.release, sid), args.dry_run, False,
                     close_out=close_out)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("issue")
    i.add_argument("--number", type=int, required=True)
    r = sub.add_parser("review")
    r.add_argument("--pr", type=int, required=True)
    m = sub.add_parser("merged")
    m.add_argument("--pr", type=int, required=True)
    m.add_argument("--release", default="", help="release URL created by pr-closed.yml")
    for s in (i, r, m):
        s.add_argument("--dry-run", action="store_true")
    args = p.parse_args()
    return {"issue": cmd_issue, "review": cmd_review, "merged": cmd_merged}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
