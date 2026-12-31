"""L3: trajectory intent checks of the passive-Ego run (port of the post-sim checks of factory/gate.py).

The Ego has no controller (constant speed), so validity does not depend on the SUT. Inputs are the
esmini trajectory (src.mcp_servers.esmini_mcp.kpis.load_trajectory), the KPI dict of extract_kpis and the
OpenDRIVE network. Every failed check DISCARDs the concrete. `booleans` maps the same run onto the L5
visual-audit schema deterministically.
"""
from collections.abc import Callable

from src.common.yamlio import gate
from src.grounding.xodr import RoadNetwork
from src.mcp_servers.esmini_mcp.kpis import first_contact

Rows = dict[str, list[dict]]


def _f1_cut_in_ahead(rows: Rows, kpis: dict, net: RoadNetwork, gates: dict) -> tuple[bool, str]:
    t = kpis["cut_in_time_s"]
    return t is not None, (f"t={t:.2f}s に Ego の前方で Ego 車線へ進入" if t is not None
                           else "Target は Ego の前方で Ego 車線に入らなかった（追い抜かれた）")


def _f9_final_lane(rows: Rows, kpis: dict, net: RoadNetwork, gates: dict) -> tuple[bool, str]:
    tol = gate(gates, "l3.end_lat_tol_m")
    e0, e_end, g_end = rows["Ego"][0], rows["Ego"][-1], rows["Target"][-1]
    err = abs(g_end["lat"] - e0["lat"])
    ok = g_end["lane"] == e_end["lane"] and err <= tol
    return ok, (f"終了時 Target lane {g_end['lane']} / Ego lane {e_end['lane']}, "
                f"車線中央からの横偏差 {err:.2f} m (≤ {tol:g})")


def _f7_road(rows: Rows, kpis: dict, net: RoadNetwork, gates: dict) -> tuple[bool, str]:
    margin = gate(gates, "l3.road_margin_m")
    issues = []
    for name, traj in sorted(rows.items()):
        road = net.roads[traj[-1]["road"]]
        if not road.has_successor and traj[-1]["s"] >= road.length - margin:
            issues.append(f"{name} が道路終端に到達 (s={traj[-1]['s']:.0f} m)")
        bad = [p for p in traj if p["lane"] not in net.roads[p["road"]].driving_lanes]
        if bad:
            issues.append(f"{name} が t={bad[0]['t']:.2f}s に走行車線外 (lane {bad[0]['lane']})")
    return not issues, "; ".join(issues) or "道路終端なし・常に走行車線上"


def _f2_conflict(rows: Rows, kpis: dict, net: RoadNetwork, gates: dict) -> tuple[bool, str]:
    thr = gate(gates, "l3.ttc_critical_s")
    ttc = kpis["min_ttc_s"]
    if ttc is None:
        return False, "Ego が Target に接近しない（衝突の危険がない）"
    return ttc < thr, f"passive min TTC={ttc:.2f}s（閾値 {thr:g}s）"


def _f6_observation(rows: Rows, kpis: dict, net: RoadNetwork, gates: dict) -> tuple[bool, str]:
    need = gate(gates, "l3.observe_after_s")
    if kpis["cut_in_time_s"] is None:
        return False, "割り込みが成立しないため評価不能"
    rest = rows["Ego"][-1]["t"] - kpis["cut_in_time_s"]
    return rest >= need, f"割り込み後 {rest:.1f}s 観測（≥ {need:g}s）"


def _f11_artefact(rows: Rows, kpis: dict, net: RoadNetwork, gates: dict) -> tuple[bool, str]:
    art = kpis["artefact"]
    return art is None, "速度・位置ジャンプなし" if art is None else f"シミュレータ異常: {art}"


Check = Callable[[Rows, dict, RoadNetwork, dict], tuple[bool, str]]
CHECKS: tuple[tuple[str, str, Check, str], ...] = (
    ("F1", "cut_in_ahead", _f1_cut_in_ahead, "R157 Annex 3 §3.4.2.1(a)"),
    ("F9", "final_lane", _f9_final_lane, "R171 Annex 4 §4.2.5.2.6.1.1-.3"),
    ("F7", "road_continuity", _f7_road, "JAMA Ver4.0 road geometry classes"),
    ("F2", "passive_conflict", _f2_conflict, "R157 Annex 3 Fig.2 note; JAMA §6.3.1"),
    ("F6", "observation_after_cut_in", _f6_observation, "R171 Annex 4 §4.2.5.2.6.1.2"),
    ("F11", "simulator_artefact", _f11_artefact, "R171 Annex 5 §3.4.8.2.1(b); R157 Annex 5 §1.1 Correctness"),
)


def l3_rows(concrete_id: str, rows: Rows, kpis: dict, net: RoadNetwork, gates: dict) -> list[dict]:
    out = []
    for fid, name, fn, source in CHECKS:
        ok, detail = fn(rows, kpis, net, gates)
        out.append({"level": "L3", "check": f"{fid}:{name}", "concrete_id": concrete_id, "passed": bool(ok),
                    "verdict": "pass" if ok else "discard", "detail": detail, "source": source})
    return out


def booleans(rows: Rows, kpis: dict, net: RoadNetwork, geo: dict) -> dict[str, bool]:
    """The L5 boolean fields, derived from the passive run (the L3 side of the L3/L5 comparison)."""
    ego, tgt = rows["Ego"], rows["Target"]
    on_road = all(p["lane"] in net.roads[p["road"]].driving_lanes for traj in rows.values() for p in traj)
    return {
        "cut_in_visible": tgt[0]["lane"] != tgt[-1]["lane"],
        "target_starts_adjacent_lane": abs(tgt[0]["lane"] - ego[0]["lane"]) == 1 and tgt[0]["lane"] * ego[0]["lane"] > 0,
        "target_ends_in_ego_lane": tgt[-1]["lane"] == ego[-1]["lane"],
        "target_ahead_of_ego_at_lane_entry": kpis["cut_in_time_s"] is not None,
        "actors_on_drivable_road": on_road,
        "overlap_at_start": first_contact(geo, ego[:1], tgt[:1]) is not None,
    }
