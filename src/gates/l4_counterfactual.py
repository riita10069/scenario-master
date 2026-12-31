"""L4: counterfactual verdict. The same concrete re-run with the Target lane change removed (Target keeps its
lane, passive Ego). The cut-in is shown to cause the conflict iff the conflict disappears: no lead vehicle in
the Ego lane, or passive min TTC there >= l4.min_ttc_without_cut_in_s (gates.yaml), and no contact."""
from src.common.yamlio import gate

def l4_row(concrete_id: str, cf_kpis: dict, gates: dict) -> dict:
    thr = gate(gates, "l4.min_ttc_without_cut_in_s")
    if cf_kpis["collision"]:
        ok, detail = False, "割り込みなしでも接触する（衝突の原因が割り込みではない）"
    elif cf_kpis["cut_in_time_s"] is None:
        ok, detail = True, "割り込みなしでは Ego 車線に先行車がいない → 衝突の危険は割り込みに起因"
    elif cf_kpis["min_ttc_s"] is None or cf_kpis["min_ttc_s"] >= thr:
        ttc = "接近なし" if cf_kpis["min_ttc_s"] is None else f"{cf_kpis['min_ttc_s']:.2f}s"
        ok, detail = True, f"割り込みなしの passive min TTC {ttc}（≥ {thr:g}s）→ 危険は割り込みに起因"
    else:
        ok, detail = False, (f"割り込みなしでも passive min TTC {cf_kpis['min_ttc_s']:.2f}s（< {thr:g}s）"
                             "→ 危険の原因が割り込みではない")
    return {"level": "L4", "check": "counterfactual:no_lane_change", "concrete_id": concrete_id, "passed": ok,
            "verdict": "pass" if ok else "discard", "detail": detail,
            "source": gates["l4"]["min_ttc_without_cut_in_s"]["source"]}
