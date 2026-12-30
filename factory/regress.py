"""Per requested cell regression verdict: baseline SUT vs candidate SUT on the same gate-valid concretes.

Per concrete each SUT gets FAIL/PASS against its R157 expectation class (sut.verdict).
REGRESSION_SUSPECTED in a cell if the candidate has more FAILs than the baseline, or - with
equal FAILs - if its worst case is in the danger zone (min TTC < 2 s or min time headway
< 0.5 s) and worse than the baseline's (min bumper gap below 80 %, or min TTC >= 0.5 s lower).
INSUFFICIENT below 2 concretes in the cell; otherwise NO_REGRESSION.
"""
CLASSES = ("preventable_r157", "cc_driver", "unpreventable")
MIN_CONCRETES = 2
GAP_RATIO = 0.8
TTC_DROP_S = 0.5
CRITICAL_TTC_S = 2.0          # R157 Annex 3 Fig.2 note, JAMA §6.3.1 (longitudinal hazard boundary)
CRITICAL_THW_S = 0.5
NO_CLOSING_TTC_S = 99.0       # Ego never closed in after the cut-in


def _worst(ms):
    def low(key):
        return min((m[key] for m in ms if m[key] is not None), default=None)

    return {"fail": sum(m["verdict"] == "FAIL" for m in ms), "collision": sum(m["collision"] for m in ms),
            "aeb": sum(m["aeb"] for m in ms), "min_gap_m": low("min_gap_m"), "min_ttc_s": low("min_ttc_s"),
            "min_thw_s": low("min_thw_s"), "max_decel_mps2": max(m["max_decel_mps2"] for m in ms),
            "artefacts": sum(m["artefact"] is not None for m in ms)}


def verdict_of(b, c):
    if c["fail"] > b["fail"]:
        return "REGRESSION_SUSPECTED", [f"期待値違反 (FAIL) {b['fail']} → {c['fail']} 件"]
    worse = []
    if b["min_gap_m"] is not None and c["min_gap_m"] is not None and c["min_gap_m"] < GAP_RATIO * b["min_gap_m"]:
        worse.append(f"最小車間 {b['min_gap_m']:.1f} m → {c['min_gap_m']:.1f} m")
    bt = NO_CLOSING_TTC_S if b["min_ttc_s"] is None else b["min_ttc_s"]
    ct = NO_CLOSING_TTC_S if c["min_ttc_s"] is None else c["min_ttc_s"]
    if ct <= bt - TTC_DROP_S:
        worse.append(f"最小 TTC {'—' if b['min_ttc_s'] is None else f'{bt:.2f} s'} → {ct:.2f} s")
    critical = ct < CRITICAL_TTC_S or (c["min_thw_s"] is not None and c["min_thw_s"] < CRITICAL_THW_S)
    zone = f"危険域（TTC < {CRITICAL_TTC_S:g} s または車間時間 < {CRITICAL_THW_S:g} s）"
    if worse:
        worse.append(f"{zone}に入る" if critical else f"悪化はあるが{zone}の外")
    return ("REGRESSION_SUSPECTED" if worse and critical else "NO_REGRESSION"), worse


def regress(requested, concretes, gate_by_id, results, baseline, candidate):
    """requested: [(cell, label)]; concretes: gate-valid ones of this run; results: {sut: {id: measures}}."""
    cells = []
    for cell, label in requested:
        ids = [c["id"] for c in concretes if c["cell"] == cell]
        classes = {k: sum(gate_by_id[i]["class"] == k for i in ids) for k in CLASSES}
        row = {"cell": label, "n": len(ids), "concretes": ids, "classes": classes}
        if len(ids) < MIN_CONCRETES:
            row.update(verdict="INSUFFICIENT", reasons=[f"評価対象 {len(ids)} 件 (< {MIN_CONCRETES})"])
        else:
            b = _worst([results[baseline][i] for i in ids])
            c = _worst([results[candidate][i] for i in ids])
            b["fail_by_class"] = {k: sum(results[baseline][i]["verdict"] == "FAIL" for i in ids
                                         if gate_by_id[i]["class"] == k) for k in CLASSES}
            c["fail_by_class"] = {k: sum(results[candidate][i]["verdict"] == "FAIL" for i in ids
                                         if gate_by_id[i]["class"] == k) for k in CLASSES}
            v, reasons = verdict_of(b, c)
            row.update(verdict=v, reasons=reasons, baseline=b, candidate=c)
        cells.append(row)
    verdicts = {r["verdict"] for r in cells}
    overall = next((v for v in ("REGRESSION_SUSPECTED", "INSUFFICIENT") if v in verdicts), "NO_REGRESSION")
    return {"baseline": baseline, "candidate": candidate, "verdict": overall, "cells": cells}
