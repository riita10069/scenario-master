"""Freshness of the SUT verdict per coverage cell against the latest build in sut/registry.yaml.

Per cell: last_evaluated_build = the candidate SUT of the most recent accepted run that evaluated a concrete of
the cell; days_to_verdict = days from the latest build's release to that verdict (None until the latest
build has been evaluated there); stale = the cell has concretes, its last verdict is not on the latest build,
and the latest build was released more than freshness.max_age_days before `as_of`.
"""
from datetime import date

from src.common.paths import ROOT
from src.common.yamlio import gate, load


def registry() -> dict:
    return load(ROOT / "sut" / "registry.yaml")


def latest_build(reg: dict) -> dict:
    return next(b for b in reg["builds"] if b["id"] == reg["latest"])


def _day(stamp: str) -> date:
    return date.fromisoformat(str(stamp)[:10])


def as_of_from(evals: list[dict], reg: dict) -> date:
    """Deterministic reference date for snapshots: the latest ledger date or latest release, whichever is later."""
    days = [_day(e["recorded_at"]) for e in evals] + [_day(latest_build(reg)["released"])]
    return max(days)


def cell_freshness(cells: list[dict], evals: list[dict], reg: dict, as_of: date, gates: dict) -> list[dict]:
    """cells: coverage cells with `label` and `concretes`; evals: coverage.engine.evaluations()."""
    max_age = gate(gates, "freshness.max_age_days")
    latest = latest_build(reg)
    released = _day(latest["released"])
    out = []
    for c in cells:
        ids = set(c["concretes"])
        last = next((e for e in reversed(evals) if ids & set(e["concretes"]) and e["candidate"]), None)
        on_latest = last is not None and last["candidate"] == latest["id"]
        age = (as_of - released).days
        out.append({
            "label": c["label"], "latest_build": latest["id"],
            "last_evaluated_build": last["candidate"] if last else None,
            "last_evaluated_at": str(last["recorded_at"])[:10] if last else None,
            "last_request": last["request_id"] if last else None,
            "days_to_verdict": (_day(last["recorded_at"]) - released).days if on_latest else None,
            "stale": bool(ids) and not on_latest and age > max_age,
        })
    return out
