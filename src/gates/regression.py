"""Per requested cell regression verdict: baseline SUT vs candidate SUT on the same gate-valid concretes.

Port of demo-baseline factory/regress.py. Per concrete each SUT gets FAIL/PASS against its R157 class
(sut_eval.verdict). A cell is REGRESSION_SUSPECTED if the candidate has more FAILs than the baseline, or -
with equal FAILs - if its worst case is in the danger zone (min TTC < regression.critical_ttc_s or min time
headway < regression.critical_thw_s) and worse than the baseline's (min bumper gap below
regression.gap_ratio of the baseline, or min TTC at least regression.ttc_drop_s lower). INSUFFICIENT below
regression.min_concretes concretes; otherwise NO_REGRESSION. All thresholds: profile/gates.yaml.
"""
from src.common.yamlio import gate

CLASSES = ("preventable_r157", "cc_driver", "unpreventable")
VERDICT_ORDER = ("REGRESSION_SUSPECTED", "INSUFFICIENT")


def worst(ms: list[dict]) -> dict:
    def low(key: str) -> float | None:
        return min((m[key] for m in ms if m[key] is not None), default=None)

    return {"fail": sum(m["verdict"] == "FAIL" for m in ms), "collision": sum(bool(m["collision"]) for m in ms),
            "aeb": sum(bool(m["aeb"]) for m in ms), "min_gap_m": low("min_gap_m"), "min_ttc_s": low("min_ttc_s"),
            "min_thw_s": low("min_thw_s"), "max_decel_mps2": max(m["max_decel_mps2"] for m in ms),
            "artefacts": sum(m["artefact"] is not None for m in ms)}


def verdict_of(b: dict, c: dict, gates: dict) -> tuple[str, list[str]]:
    if c["fail"] > b["fail"]:
        return "REGRESSION_SUSPECTED", [f"期待値違反 (FAIL) {b['fail']} → {c['fail']} 件"]
    gap_ratio, ttc_drop = gate(gates, "regression.gap_ratio"), gate(gates, "regression.ttc_drop_s")
    crit_ttc, crit_thw = gate(gates, "regression.critical_ttc_s"), gate(gates, "regression.critical_thw_s")
    no_closing = gate(gates, "regression.no_closing_ttc_s")
    worse = []
    if b["min_gap_m"] is not None and c["min_gap_m"] is not None and c["min_gap_m"] < gap_ratio * b["min_gap_m"]:
        worse.append(f"最小車間 {b['min_gap_m']:.1f} m → {c['min_gap_m']:.1f} m")
    bt = no_closing if b["min_ttc_s"] is None else b["min_ttc_s"]
    ct = no_closing if c["min_ttc_s"] is None else c["min_ttc_s"]
    if ct <= bt - ttc_drop:
        worse.append(f"最小 TTC {'—' if b['min_ttc_s'] is None else f'{bt:.2f} s'} → {ct:.2f} s")
    critical = ct < crit_ttc or (c["min_thw_s"] is not None and c["min_thw_s"] < crit_thw)
    zone = f"危険域（TTC < {crit_ttc:g} s または車間時間 < {crit_thw:g} s）"
    if worse:
        worse.append(f"{zone}に入る" if critical else f"悪化はあるが{zone}の外")
    return ("REGRESSION_SUSPECTED" if worse and critical else "NO_REGRESSION"), worse


def regress(cells: list[tuple[dict, str]], concretes: list[dict], classes: dict[str, str],
            results: dict[str, dict[str, dict]], baseline: str, candidate: str, gates: dict) -> dict:
    """cells: [(cell, label)]; concretes: gate-valid [{id, cell}]; classes: id -> class; results: {sut: {id: kpis}}."""
    min_n = gate(gates, "regression.min_concretes")
    rows = []
    for cell, label in cells:
        ids = [c["id"] for c in concretes if c["cell"] == cell]
        mix = {k: sum(classes[i] == k for i in ids) for k in CLASSES}
        row = {"cell": label, "n": len(ids), "concretes": ids, "classes": mix}
        if len(ids) < min_n:
            row.update(verdict="INSUFFICIENT", reasons=[f"評価対象 {len(ids)} 件 (< {min_n})"])
        else:
            b = worst([results[baseline][i] for i in ids])
            c = worst([results[candidate][i] for i in ids])
            for agg, sut in ((b, baseline), (c, candidate)):
                agg["fail_by_class"] = {k: sum(results[sut][i]["verdict"] == "FAIL" for i in ids if classes[i] == k)
                                        for k in CLASSES}
            v, reasons = verdict_of(b, c, gates)
            row.update(verdict=v, reasons=reasons, baseline=b, candidate=c)
        rows.append(row)
    verdicts = {r["verdict"] for r in rows}
    overall = next((v for v in VERDICT_ORDER if v in verdicts), "NO_REGRESSION")
    return {"baseline": baseline, "candidate": candidate, "verdict": overall, "cells": rows}
