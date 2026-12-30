"""Scenario validity gate (SUT-independent) and R157 expectation classes.

CHECKS is the single table of discard rules (F-ids of the failure-mode taxonomy in the design
notes). Pre-sim checks use only the concrete parameters, the template and the OpenDRIVE file;
post-sim checks judge a passive-Ego esmini run (Ego without controller, constant speed). Any
failed check DISCARDs the concrete (never counted in coverage).

Valid concretes then get an expectation class (NOT pass/fail):
- preventable_r157: R157 §5.2.5.2 (a)(b)(c) all hold -> the system shall avoid the collision.
- cc_driver: (a)-(c) fail but the R157 Annex 3 performance model 1 (esmini ALKS_R157SM_Controller,
  model=ReferenceDriver, default parameters; sut/reference.yaml) avoids it -> at least C&C driver (§5.2.7).
- unpreventable: the reference driver collides -> mitigate (impact speed <= reference), no deactivation (§5.2.5.4).

Lane-intrusion approximation (§5.2.5.2 definition of TTC_LaneIntrusion): the outside of the
target's front tyre is approximated by the target body edge (catalog half width); the reference
line is 0.3 m beyond the ego-side edge of the lane marking between the two lanes (xodr roadMark).
The lateral profile is esmini's sinusoidal lane change y = D/2 (1 - cos(pi t / T)).
"""
import math
from pathlib import Path

from .concretize import GRID_STEP
from .esmini import conflict, measures, run_parallel, scene, simulate
from .profile_parser import UNITS, independent, phase_duration
from .sut import load_sut

TTC_CRITICAL_S = 4.0          # F2
VY_MIN_MPS = 0.17             # F5: JAMA Ver4.0 Fig.103 (3 sigma lower bound)
LAT_ACCEL_MAX_MPS2 = 8.0      # F5: ~ mu g on a dry road
OBSERVE_AFTER_S = 3.0         # F6
ROAD_MARGIN_M = 5.0           # F7
LEGAL_SPEED_KPH = (50.0, 120.0)  # F8: 施行令 §27-3 minimum 50; max 100 (施行令 §27) or 120 on sign-designated sections (道交法 §22-1)
WANDER_M = 0.375              # F15 and R157 (b): R157 Annex 3 Table 1 risk perception point
END_LAT_TOL_M = 0.2           # F9: R171 Annex 4 §4.2.5.2.6.1.3
INTRUSION_BEYOND_MARK_M = 0.3  # R157 §5.2.5.2 TTC_LaneIntrusion reference line
VISIBLE_S = 0.72              # R157 §5.2.5.2(b)
R157_DECEL_MPS2, R157_TTC_ADD_S = 6.0, 0.35  # R157 §5.2.5.2(c)
LANE_OFFSET_TOL_M = 0.01

CLASS_EXPECTATION = {
    "preventable_r157": ("衝突しないこと", "R157 §5.2.5.2"),
    "cc_driver": ("衝突しないこと（C&C ドライバー以上）", "R157 §5.2.7 / Annex 3 PM1"),
    "unpreventable": ("被害軽減（衝突速度 ≤ 基準ドライバー）・非作動にしない", "R157 §5.2.5.4"),
}


# --- kinematics of one concrete (passive Ego, constant speeds, sinusoidal lane change) ---------
def kinematics(template, sc, v):
    sn = scene(template)
    geo = sn["vehicles"]
    road = sn["roads"][sn["road"]]
    lanes = road["sections"][0][1]
    inner = min((sn["ego_lane"], sn["target_lane"]), key=abs)
    mark = lanes[inner]["mark_width"]
    d, t_lc, cs, vrel = v["lane_offset"], v["lane_change_time"], v["cut_in_start"], v["rel_speed"]

    def tau(y):  # time into the lane change at which the lateral displacement reaches y
        return t_lc / math.pi * math.acos(max(-1.0, min(1.0, 1 - 2 * y / d)))

    y_int = d / 2 + mark / 2 + INTRUSION_BEYOND_MARK_M - geo["Target"]["width"] / 2
    t_int, t_vis, t_done = cs + tau(y_int), cs + tau(WANDER_M), cs + t_lc
    gap_int, gap_done = v["initial_gap"] - vrel * t_int, v["initial_gap"] - vrel * t_done
    return {"t_int": t_int, "t_vis": t_vis, "t_done": t_done, "gap_int": gap_int, "gap_done": gap_done,
            "ttc_int": gap_int / vrel, "ttc_done": gap_done / vrel, "t_end": phase_duration(sc, v),
            "vy_peak": math.pi * d / (2 * t_lc), "ay_peak": math.pi ** 2 * d / (2 * t_lc ** 2),
            "lane_offset_xodr": (lanes[sn["ego_lane"]]["width"] + lanes[sn["target_lane"]]["width"]) / 2}


def quantised(sc, values):
    """F10 key: independent parameters on the sampling grid."""
    out = []
    for n in independent(sc):
        unit = sc["parameters"][n]["unit"]
        out.append(round(values[n] / UNITS[unit][1] / GRID_STEP[unit]))
    return tuple(out)


# --- pre-sim checks: fn(ctx) -> (ok, detail) -----------------------------------------------------
def f1_overtaken(c):
    k, v = c["k"], c["v"]
    return k["gap_int"] > 0, (
        f"車線侵入基準点 t={k['t_int']:.2f}s で車間 {k['gap_int']:.1f} m" if k["gap_int"] > 0 else
        f"割り込み不成立（Target が追い抜かれた）: 車線侵入基準点 t={k['t_int']:.2f}s までの接近量 "
        f"相対速度 {v['rel_speed'] * 3.6:.0f} km/h × {k['t_int']:.2f} s = {v['rel_speed'] * k['t_int']:.1f} m "
        f"≥ 初期車間 dx0 {v['initial_gap']:.1f} m（バンパー間）")


def f2_no_criticality(c):
    k = c["k"]
    ttc = k["ttc_done"]
    return ttc <= TTC_CRITICAL_S, f"車線変更完了時の passive TTC={ttc:.2f}s（閾値 {TTC_CRITICAL_S:g}s）" + (
        "" if ttc <= TTC_CRITICAL_S else " → 危険なし（本ファミリー対象外）")


def f4_overlap_t0(c):
    geo, v = c["scene"]["vehicles"], c["v"]
    lateral = v["lane_offset"] < (geo["Ego"]["width"] + geo["Target"]["width"]) / 2
    ok = v["initial_gap"] > 0 or not lateral
    return ok, f"t0 バンパー間 {v['initial_gap']:.1f} m / 横中心間 {v['lane_offset']:.2f} m" + ("" if ok else " → 重なり")


def f5_lateral_dynamics(c):
    k = c["k"]
    ok = k["vy_peak"] >= VY_MIN_MPS and k["ay_peak"] <= LAT_ACCEL_MAX_MPS2
    return ok, f"Vy_peak={k['vy_peak']:.2f} m/s (≥ {VY_MIN_MPS}), a_y,peak={k['ay_peak']:.2f} m/s² (≤ {LAT_ACCEL_MAX_MPS2:g})"


def f6_window(c):
    k = c["k"]
    rest = k["t_end"] - k["t_done"]
    return rest >= OBSERVE_AFTER_S, f"車線変更完了 t={k['t_done']:.2f}s, 終了 t={k['t_end']:.2f}s（完了後 {rest:.1f}s ≥ {OBSERVE_AFTER_S:g}s）"


def f7_road(c):
    sn, v, k, sc = c["scene"], c["v"], c["k"], c["sc"]
    road = sn["roads"][sn["road"]]
    issues = []
    for name, r in sc["roads"].items():
        for rc in r["constraints"]:
            actual = road.get(rc["attr"])
            if actual is None or not {">=": actual >= rc["value"], "<=": actual <= rc["value"], ">": actual > rc["value"],
                                      "<": actual < rc["value"], "==": actual == rc["value"]}[rc["op"]]:
                issues.append(f"keep({rc['src']}) 不成立 (実際 {actual})")
    ds = v["initial_gap"] + sn["vehicles"]["Ego"]["front"] + sn["vehicles"]["Target"]["rear"]
    spans = {"Ego": (sn["ego_s0"], sn["ego_s0"] + v["ego_speed"] * k["t_end"] + ROAD_MARGIN_M, sn["ego_lane"]),
             "Target": (sn["ego_s0"] + ds, sn["ego_s0"] + ds + v["cut_in_speed"] * k["t_end"] + ROAD_MARGIN_M,
                        sn["target_lane"])}
    for who, (s_a, s_b, lane) in spans.items():
        if s_b > road["length"]:
            issues.append(f"{who} の走行範囲 s={s_a:.0f}–{s_b:.0f} m が道路長 {road['length']:.0f} m を超える")
        for s, lanes in road["sections"]:
            if s < s_b and lanes.get(lane, {}).get("type") != "driving":
                issues.append(f"{who} の車線 {lane} が s={s:.0f} m の区間で走行車線でない")
    if abs(k["lane_offset_xodr"] - v["lane_offset"]) > LANE_OFFSET_TOL_M:
        issues.append(f"DSL lane_offset {v['lane_offset']:.3f} m ≠ xodr の車線中心間距離 {k['lane_offset_xodr']:.3f} m")
    return not issues, "; ".join(issues) or "道路・2車線とも走行範囲で存在し、lane_offset は xodr と一致"


def f8_speed(c):
    v = c["v"]
    lo, hi = LEGAL_SPEED_KPH
    e, t = round(v["ego_speed"] * 3.6, 6), round(v["cut_in_speed"] * 3.6, 6)
    ok = lo <= e <= hi and lo <= t <= hi
    return ok, f"Ve0={e:.0f} km/h, Vo0={t:.0f} km/h（法定 {lo:g}–{hi:g} km/h）"


def f10_duplicate(c):
    ok = c["key"] not in c["seen"]
    return ok, "重複なし" if ok else "量子化パラメータが既存の具体シナリオと同一"


def f15_initial_lateral(c):
    sn = c["scene"]
    dev = max(abs(sn["ego_offset"]), abs(sn["target_offset"]))
    return dev <= WANDER_M, f"初期横偏差 {dev:.2f} m (≤ {WANDER_M} m)"


# --- post-sim checks on the passive run: fn(run) -> (ok, detail) -------------------------------
def f1_post_cut_in_ahead(r):
    t = r["frames"][0][0] if r["frames"] else None
    return t is not None, (f"t={t:.2f}s に Ego の前方で Ego 車線へ進入" if t is not None
                           else "Target は Ego の前方で Ego 車線に入らなかった（追い抜かれた）")


def f2_post_conflict(r):
    ttcs = [gap / cl for _, gap, cl, _ in r["frames"] if cl > 0.1]
    if not ttcs:
        return False, "Ego が Target に接近しない（衝突の危険がない）"
    return min(ttcs) < TTC_CRITICAL_S, f"passive min TTC={min(ttcs):.2f}s（閾値 {TTC_CRITICAL_S:g}s）"


def f6_post_observation(r):
    if not r["frames"]:
        return False, "割り込みが成立しないため評価不能"
    rest = r["rows"]["Ego"][-1]["t"] - r["frames"][0][0]
    return rest >= OBSERVE_AFTER_S, f"割り込み後 {rest:.1f}s 観測（≥ {OBSERVE_AFTER_S:g}s）"


def f7_post_road(r):
    issues = []
    for name, traj in sorted(r["rows"].items()):
        road = r["scene"]["roads"][traj[-1]["road"]]
        if not road["has_successor"] and traj[-1]["s"] >= road["length"] - ROAD_MARGIN_M:
            issues.append(f"{name} が道路終端に到達 (s={traj[-1]['s']:.0f} m)")
        bad = [p for p in traj if p["lane"] not in r["scene"]["roads"][p["road"]]["driving_lanes"]]
        if bad:
            issues.append(f"{name} が t={bad[0]['t']:.2f}s に走行車線外 (lane {bad[0]['lane']})")
    return not issues, "; ".join(issues) or "道路終端なし・常に走行車線上"


def f9_post_final_lane(r):
    e0, e_end, g_end = r["rows"]["Ego"][0], r["rows"]["Ego"][-1], r["rows"]["Target"][-1]
    err = abs(g_end["lat"] - e0["lat"])
    ok = g_end["lane"] == e_end["lane"] and err <= END_LAT_TOL_M
    return ok, f"終了時 Target lane {g_end['lane']} / Ego lane {e_end['lane']}, 車線中央からの横偏差 {err:.2f} m (≤ {END_LAT_TOL_M})"


def f11_post_artefact(r):
    art = measures(r["scene"]["vehicles"], r["rows"])["artefact"]
    return art is None, "速度・位置ジャンプなし" if art is None else f"シミュレータ異常: {art}"


# F-id, check name, stage, function, source. Verdict of every failed check: DISCARD.
CHECKS = (
    ("F7", "road_and_lanes", "pre", f7_road, "JAMA Ver4.0 road geometry classes; R157 Annex 3 Table 2 (number of lanes)"),
    ("F8", "speed_odd_legal", "pre", f8_speed, "R157 §5.2.3.1; 施行令 §27, §27-3; 道交法 §22-1 (120 km/h designated)"),
    ("F4", "overlap_at_t0", "pre", f4_overlap_t0, "R171 Annex 5 §3.4.8.2.1(b) sanity check"),
    ("F15", "initial_lateral_deviation", "pre", f15_initial_lateral, "R157 Annex 3 Table 1 (0.375 m); JAMA Fig.113"),
    ("F5", "lateral_dynamics", "pre", f5_lateral_dynamics, "JAMA Ver4.0 Fig.103 (0.17-1.8 m/s); physics (mu g)"),
    ("F6", "observation_window", "pre", f6_window, "R171 Annex 4 §4.2.5.2.6.1.2 (TTC at completion)"),
    ("F10", "duplicate", "pre", f10_duplicate, "ISO 34505 (coverage, frequency)"),
    ("F1", "overtaken_before_intrusion", "pre", f1_overtaken, "R157 Annex 3 §3.4.2.1(a); JAMA No.4 condition 4"),
    ("F2", "no_criticality", "pre", f2_no_criticality, "R157 Annex 3 Fig.2 note; JAMA §6.3.1; R157 Annex 5 §3.3.1"),
    ("F1", "cut_in_ahead", "post", f1_post_cut_in_ahead, "R157 Annex 3 §3.4.2.1(a)"),
    ("F9", "final_lane", "post", f9_post_final_lane, "R171 Annex 4 §4.2.5.2.6.1.1-.3"),
    ("F7", "road_continuity", "post", f7_post_road, "JAMA Ver4.0 road geometry classes"),
    ("F2", "passive_conflict", "post", f2_post_conflict, "R157 Annex 3 Fig.2 note; JAMA §6.3.1"),
    ("F6", "observation_after_cut_in", "post", f6_post_observation, "R171 Annex 4 §4.2.5.2.6.1.2"),
    ("F11", "simulator_artefact", "post", f11_post_artefact, "R171 Annex 5 §3.4.8.2.1(b); R157 Annex 5 §1.1 Correctness"),
)


def _run_checks(stage, ctx):
    out = []
    for fid, name, st, fn, source in CHECKS:
        if st == stage:
            ok, detail = fn(ctx)
            out.append({"id": fid, "check": name, "stage": stage, "pass": bool(ok), "detail": detail, "source": source})
    return out


def r157_conditions(v, k):
    """R157 §5.2.5.2 (a)(b)(c) with their numbers."""
    thr = v["rel_speed"] / (2 * R157_DECEL_MPS2) + R157_TTC_ADD_S
    return {
        "a": {"ok": v["rel_speed"] > 0, "detail": f"一定速度で自車より {v['rel_speed'] * 3.6:.0f} km/h 遅い"},
        "b": {"ok": k["t_int"] - k["t_vis"] >= VISIBLE_S,
              "detail": f"横移動の可視時間 {k['t_int'] - k['t_vis']:.2f}s（≥ {VISIBLE_S}s）"},
        "c": {"ok": k["ttc_int"] > thr, "detail": f"TTC_LaneIntrusion {k['ttc_int']:.2f}s（> {thr:.2f}s）"},
    }


def gate(template: Path, sc, concretes, known_keys, classify=True):
    """Judge every concrete; returns (results in input order, passive trajectories by id, reference runs by id)."""
    sn = scene(template)
    seen = set(known_keys)
    results, pre_ok = [], []
    for c in concretes:
        k = kinematics(template, sc, c["values"])
        key = quantised(sc, c["values"])
        checks = _run_checks("pre", {"v": c["values"], "k": k, "sc": sc, "scene": sn, "key": key, "seen": seen})
        seen.add(key)
        results.append({"id": c["id"], "checks": checks, "kinematics": {n: round(x, 3) for n, x in k.items()}})
        if all(x["pass"] for x in checks):
            pre_ok.append((c, results[-1]))
    trajs = dict(zip([c["id"] for c, _ in pre_ok],
                     run_parallel(lambda cr: simulate(template, sc, cr[0]["values"], None), pre_ok)))
    for c, res in pre_ok:
        rows = trajs[c["id"]]
        res["checks"] += _run_checks("post", {"rows": rows, "scene": sn,
                                              "frames": conflict(sn["vehicles"], rows["Ego"], rows["Target"])})
    valid = []
    for res in results:
        res["failed"] = [f"{x['id']}:{x['check']}" for x in res["checks"] if not x["pass"]]
        res["valid"] = not res["failed"]
        if res["valid"]:
            valid.append(res)
    if not classify:
        return results, trajs, {}
    by_id = {c["id"]: c for c in concretes}
    ref = load_sut("reference")
    ref_rows = dict(zip([r["id"] for r in valid],
                        run_parallel(lambda r: simulate(template, sc, by_id[r["id"]]["values"], ref), valid)))
    for res in valid:
        cond = r157_conditions(by_id[res["id"]]["values"], kinematics(template, sc, by_id[res["id"]]["values"]))
        ref_m = measures(sn["vehicles"], ref_rows[res["id"]])
        if all(x["ok"] for x in cond.values()):
            cls = "preventable_r157"
        else:
            cls = "unpreventable" if ref_m["collision"] else "cc_driver"
        res.update({"class": cls, "r157": cond, "reference": ref_m})
    return results, trajs, ref_rows
