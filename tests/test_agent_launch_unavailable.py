"""agent/launch.py: a session that cannot take a turn (budget_reached) — close-out vs hand-off to a human."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("launch_u", ROOT / "agent" / "launch.py")
launch = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(launch)


def _record(monkeypatch) -> list:
    calls: list = []
    monkeypatch.setattr(launch, "gh", lambda method, path, body=None: calls.append((method, path, body)) or {})
    return calls


def test_merge_close_out_closes_issue_without_llm(monkeypatch) -> None:
    calls = _record(monkeypatch)
    assert launch.unavailable(7, "sess_x", "budget_reached", "PR #8 merged") == 0
    assert [(m, p) for m, p, _ in calls] == [("POST", f"/repos/{launch.REPO}/issues/7/comments"),
                                             ("PATCH", f"/repos/{launch.REPO}/issues/7")]
    assert calls[1][2] == {"state": "closed", "state_reason": "completed"}


def test_other_events_go_to_a_human(monkeypatch) -> None:
    calls = _record(monkeypatch)
    assert launch.unavailable(7, "sess_x", "budget_reached", None) == launch.NEEDS_HUMAN
    assert calls[0] == ("POST", f"/repos/{launch.REPO}/issues/7/labels", {"labels": ["needs-human"]})
    assert not any(m == "PATCH" for m, _, _ in calls)
