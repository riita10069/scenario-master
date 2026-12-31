"""L1 gate: grounding + interval arithmetic (space level) and the pre-sim F-checks (concrete level).

Space level, over the logical box (every independent range, derived enclosures):
- each cross constraint is always / maybe / never; `never` means the logical space is empty;
- every primary cover cell must be reachable: the cell meets every parameter range and no
  constraint is `never` inside it (sound: an unreachable verdict is a proof);
- required road length s0 + v_ego,max · t_end,max + margin must fit the usable s-range.

Concrete level: the pre-sim discard rules of the old gate (F-ids of the failure-mode taxonomy),
judged from the concrete parameters, the grounding and the vehicle bounding boxes, with a passive
Ego (constant speed) and esmini's sinusoidal lane change y = D/2 (1 - cos(pi t / T)).

Lane-intrusion approximation (R157 §5.2.5.2, TTC_LaneIntrusion): the outside of the target's front
tyre is approximated by the target body edge (half width); the reference line is
`r157.intrusion_beyond_mark_m` beyond the ego-side edge of the road mark between the two lanes.
"""
import math
from typing import Any, Callable

from src.common.paths import ROOT
from src.common.units import UNITS
from src.common.yamlio import gate
from src.coverage.engine import cell_label
from src.grounding.ground import Grounding, arg_value, roles, route_issues
from src.grounding.intervals import NEVER, Interval, add, full_box, judge, logical_box, mul
from src.grounding.xodr import load
from src.parser.profile import EPS, independent, phase_duration, phases

Row = dict[str, Any]
Geo = dict[str, dict[str, float]]
VERDICT_TEXT = {"always": "常に成立", "maybe": "条件付きで成立", "never": "常に不成立"}
SPACE_SOURCE = "profile/PROFILE.md (L1: interval arithmetic over keep())"
CELL_SOURCE = "profile/PROFILE.md (L1: cover cell reachability); ISO 34505 (coverage)"
ROAD_SOURCE = "JAMA Ver4.0 road geometry classes; R157 Annex 3 Table 2 (number of lanes)"
SPAN_PARTS = 4  # report resolution of reachable_span (sub-intervals per cover axis), not a threshold


def _row(check: str, concrete_id: str | None, passed: bool, verdict: str, detail: str, source: str) -> Row:
    return {"level": "L1", "check": check, "concrete_id": concrete_id, "passed": bool(passed), "verdict": verdict,
            "detail": detail, "source": source}


# --- kinematics of one concrete ------------------------------------------------------------------
def kinematics(sc: dict, values: dict[str, float], g: Grounding, geo: Geo, gates: dict) -> dict[str, float]:
    """Passive-Ego timeline: lane-intrusion / visibility / completion times, gaps and TTCs, lateral peaks."""
    rl = roles(sc)
    lc = next(p for p in phases(sc, values) if p["name"] == rl.lane_change_phase)
    d, t_lc, cs = g.lane_offset, lc["duration_s"], lc["start_s"]
    v_ego, v_tgt = arg_value(rl.ego_speed, values), arg_value(rl.target_speed, values)
    vrel, gap0 = v_ego - v_tgt, arg_value(rl.gap, values)

    def tau(y: float) -> float:  # time into the lane change at which the lateral displacement reaches y
        return t_lc / math.pi * math.acos(max(-1.0, min(1.0, 1 - 2 * y / d)))

    def ttc(gap: float) -> float:
        return gap / vrel if vrel > 0 else math.inf

    y_int = d / 2 + g.mark_width / 2 + gate(gates, "r157.intrusion_beyond_mark_m") - geo["Target"]["width"] / 2
    t_int, t_vis, t_done = cs + tau(y_int), cs + tau(gate(gates, "r157.wander_m")), cs + t_lc
    gap_int, gap_done = gap0 - vrel * t_int, gap0 - vrel * t_done
    return {"t_int": t_int, "t_vis": t_vis, "t_done": t_done, "gap_int": gap_int, "gap_done": gap_done,
            "ttc_int": ttc(gap_int), "ttc_done": ttc(gap_done), "t_end": phase_duration(sc, values),
            "vy_peak": math.pi * d / (2 * t_lc), "ay_peak": math.pi ** 2 * d / (2 * t_lc ** 2),
            "v_ego": v_ego, "v_target": v_tgt, "v_rel": vrel, "gap0": gap0}


def quantised(sc: dict, values: dict[str, float], gates: dict) -> tuple[int, ...]:
    """F10 / L6 duplicate key: independent parameters on the sampling grid."""
    step = gate(gates, "l1.grid_step")
    out = []
    for n in independent(sc):
        unit = sc["parameters"][n]["unit"]
        out.append(round(values[n] / UNITS[unit][1] / step[unit]))
    return tuple(out)


# --- pre-sim checks: fn(ctx) -> (ok, detail) -----------------------------------------------------
def f1_overtaken(c: dict) -> tuple[bool, str]:
    k = c["k"]
    return k["gap_int"] > 0, (
        f"車線侵入基準点 t={k['t_int']:.2f}s で車間 {k['gap_int']:.1f} m" if k["gap_int"] > 0 else
        f"割り込み不成立（Target が追い抜かれた）: 車線侵入基準点 t={k['t_int']:.2f}s までの接近量 "
        f"相対速度 {k['v_rel'] * 3.6:.0f} km/h × {k['t_int']:.2f} s = {k['v_rel'] * k['t_int']:.1f} m "
        f"≥ 初期車間 dx0 {k['gap0']:.1f} m（バンパー間）")


def f2_no_criticality(c: dict) -> tuple[bool, str]:
    ttc, limit = c["k"]["ttc_done"], gate(c["gates"], "l1.ttc_critical_s")
    return ttc <= limit, f"車線変更完了時の passive TTC={ttc:.2f}s（閾値 {limit:g}s）" + (
        "" if ttc <= limit else " → 危険なし（本ファミリー対象外）")


def f4_overlap_t0(c: dict) -> tuple[bool, str]:
    geo, k, g = c["geo"], c["k"], c["g"]
    lateral = g.lane_offset < (geo["Ego"]["width"] + geo["Target"]["width"]) / 2
    ok = k["gap0"] > 0 or not lateral
    return ok, f"t0 バンパー間 {k['gap0']:.1f} m / 横中心間 {g.lane_offset:.2f} m" + ("" if ok else " → 重なり")


def f5_lateral_dynamics(c: dict) -> tuple[bool, str]:
    k, vy_min, ay_max = c["k"], gate(c["gates"], "l1.vy_min_mps"), gate(c["gates"], "l1.lat_accel_max_mps2")
    ok = k["vy_peak"] >= vy_min and k["ay_peak"] <= ay_max
    return ok, f"Vy_peak={k['vy_peak']:.2f} m/s (≥ {vy_min:g}), a_y,peak={k['ay_peak']:.2f} m/s² (≤ {ay_max:g})"


def f6_window(c: dict) -> tuple[bool, str]:
    k, need = c["k"], gate(c["gates"], "l1.observe_after_s")
    rest = k["t_end"] - k["t_done"]
    return rest >= need, f"車線変更完了 t={k['t_done']:.2f}s, 終了 t={k['t_end']:.2f}s（完了後 {rest:.1f}s ≥ {need:g}s）"


def f7_road(c: dict) -> tuple[bool, str]:
    g, k, geo, sc = c["g"], c["k"], c["geo"], c["sc"]
    road = load(ROOT / g.xodr_path).roads[g.road_id]
    issues = route_issues(sc["roads"][roles(sc).route]["constraints"], road)
    margin = gate(c["gates"], "l1.road_margin_m")
    ds = k["gap0"] + geo["Ego"]["front"] + geo["Target"]["rear"]
    spans = {"Ego": (g.ego_s0, g.ego_s0 + k["v_ego"] * k["t_end"] + margin),
             "Target": (g.ego_s0 + ds, g.ego_s0 + ds + k["v_target"] * k["t_end"] + margin)}
    for who, (s_a, s_b) in spans.items():
        if s_a < g.s_range[0] or s_b > g.s_range[1]:
            issues.append(f"{who} の走行範囲 s={s_a:.0f}–{s_b:.0f} m が走行可能区間 "
                          f"s={g.s_range[0]:.0f}–{g.s_range[1]:.0f} m（両車線が走行車線）を超える")
    dsl = c["v"].get("lane_offset")
    if dsl is not None and abs(g.lane_offset - dsl) > gate(c["gates"], "l1.lane_offset_tol_m"):
        issues.append(f"DSL lane_offset {dsl:.3f} m ≠ xodr の車線中心間距離 {g.lane_offset:.3f} m")
    return not issues, "; ".join(issues) or "道路・2車線とも走行範囲で存在し、lane_offset は xodr と一致"


def f8_speed(c: dict) -> tuple[bool, str]:
    k = c["k"]
    lo, hi = gate(c["gates"], "l1.legal_speed_min_kph"), gate(c["gates"], "l1.legal_speed_max_kph")
    e, t = round(k["v_ego"] * 3.6, 6), round(k["v_target"] * 3.6, 6)
    ok = lo <= e <= hi and lo <= t <= hi
    return ok, f"Ve0={e:.0f} km/h, Vo0={t:.0f} km/h（法定 {lo:g}–{hi:g} km/h）"


def f10_duplicate(c: dict) -> tuple[bool, str]:
    ok = c["key"] not in c["seen"]
    return ok, "重複なし" if ok else "量子化パラメータが既存の具体シナリオと同一"


def f15_initial_lateral(c: dict) -> tuple[bool, str]:
    dev, limit = max(abs(x) for x in c["g"].lateral_offsets.values()), gate(c["gates"], "r157.wander_m")
    return dev <= limit, f"初期横偏差 {dev:.2f} m (≤ {limit:g} m)"


# F-id, check name, function, source. Verdict of every failed check: discard.
CHECKS: tuple[tuple[str, str, Callable[[dict], tuple[bool, str]], str], ...] = (
    ("F7", "road_and_lanes", f7_road, "JAMA Ver4.0 road geometry classes; R157 Annex 3 Table 2 (number of lanes)"),
    ("F8", "speed_odd_legal", f8_speed, "R157 §5.2.3.1; 施行令 §27, §27-3; 道交法 §22-1 (120 km/h designated)"),
    ("F4", "overlap_at_t0", f4_overlap_t0, "R171 Annex 5 §3.4.8.2.1(b) sanity check"),
    ("F15", "initial_lateral_deviation", f15_initial_lateral, "R157 Annex 3 Table 1 (0.375 m); JAMA Fig.113"),
    ("F5", "lateral_dynamics", f5_lateral_dynamics, "JAMA Ver4.0 Fig.103 (0.17-1.8 m/s); physics (mu g)"),
    ("F6", "observation_window", f6_window, "R171 Annex 4 §4.2.5.2.6.1.2 (TTC at completion)"),
    ("F10", "duplicate", f10_duplicate, "ISO 34505 (coverage, frequency)"),
    ("F1", "overtaken_before_intrusion", f1_overtaken, "R157 Annex 3 §3.4.2.1(a); JAMA No.4 condition 4"),
    ("F2", "no_criticality", f2_no_criticality, "R157 Annex 3 Fig.2 note; JAMA §6.3.1; R157 Annex 5 §3.3.1"),
)


def l1_concrete(sc: dict, g: Grounding, geo: Geo, concretes: list[dict], known_keys: set[tuple[int, ...]],
                gates: dict) -> list[Row]:
    """Pre-sim F-checks of every concrete ({id, values (full SI)}), in input order then CHECKS order.

    `known_keys` are the quantised keys of already committed concretes; each judged concrete adds its own
    key, so a later duplicate inside the same batch is discarded too (F10)."""
    seen = set(known_keys)
    rows = []
    for con in concretes:
        values = con["values"]
        key = quantised(sc, values, gates)
        ctx = {"v": values, "k": kinematics(sc, values, g, geo, gates), "sc": sc, "g": g, "geo": geo,
               "key": key, "seen": seen, "gates": gates}
        for fid, name, fn, source in CHECKS:
            ok, detail = fn(ctx)
            rows.append(_row(f"{fid}:{name}", con["id"], ok, "pass" if ok else "discard", detail, source))
        seen.add(key)
    return rows


# --- space level ---------------------------------------------------------------------------------
def cell_bounds(sc: dict, grid: dict, cell: dict, filters: dict[str, tuple[float, float]]
                ) -> tuple[dict[str, Interval] | None, list[str]]:
    """Independent-parameter box of a cover cell (∩ ranges ∩ filters); (None, reasons) if empty.

    Buckets are [lo, hi) except the last one, which is closed (coverage.engine.cell_of)."""
    dims = {d["name"]: d for d in grid["dims"]}
    box, reasons = {}, []
    for name in independent(sc):
        p = sc["parameters"][name]
        lo, hi, open_hi = p["min_si"], p["max_si"], False
        if name in dims:
            d, f = dims[name], UNITS[dims[name]["unit"]][1]
            c_lo, c_hi = cell[name][0] * f, cell[name][1] * f
            if c_hi <= hi + EPS:
                open_hi = cell[name][1] != d["edges"][-1]
                hi = c_hi
            lo = max(lo, c_lo)
            if lo > hi + EPS or (open_hi and lo >= hi - EPS):
                reasons.append(f"{name} {cell[name][0]:g}–{cell[name][1]:g} {d['unit']} が論理空間 {name} {p['src']} "
                               "と交わらない")
                continue
        if name in filters:
            lo, hi = max(lo, filters[name][0]), min(hi, filters[name][1])
            if lo > hi + EPS:
                reasons.append(f"要求フィルタ {name} が論理空間 {name} {p['src']} と交わらない")
                continue
        box[name] = Interval(lo, max(lo, hi))
    return (None, reasons) if reasons else (box, [])


def cell_reachability(sc: dict, grid: dict, cell: dict, filters: dict[str, tuple[float, float]]) -> list[str]:
    """Reasons (Japanese) why no point of the cell satisfies the DSL; empty = reachable (no `never`)."""
    bounds, reasons = cell_bounds(sc, grid, cell, filters)
    if bounds is None:
        return reasons
    box = full_box(sc, bounds)
    return [f"keep({c['src']}) がセル内で常に不成立" for c in sc["constraints"] if judge(c, box) == NEVER]


def reachable_span(sc: dict, grid: dict, cell: dict, filters: dict[str, tuple[float, float]],
                   parts: int = SPAN_PARTS) -> dict[str, list[bool]]:
    """Per cover axis: which of `parts` equal sub-intervals of the cell are not proven unreachable."""
    bounds, _ = cell_bounds(sc, grid, cell, filters)
    hit = {d["name"]: [False] * parts for d in grid["dims"]}
    if bounds is None:
        return hit
    for d in grid["dims"]:
        name, f = d["name"], UNITS[d["unit"]][1]
        lo, w = cell[name][0] * f, (cell[name][1] - cell[name][0]) * f / parts
        for i in range(parts):
            a, b = max(bounds[name].lo, lo + i * w), min(bounds[name].hi, lo + (i + 1) * w)
            if a <= b + EPS:
                box = full_box(sc, {**bounds, name: Interval(a, max(a, b))})
                hit[name][i] = all(judge(c, box) != NEVER for c in sc["constraints"])
    return hit


def _duration_bound(sc: dict, box: dict[str, Interval]) -> Interval:
    total = Interval.point(0.0)
    for ph in sc["do"]["members"]:
        d = ph["args"]["duration"]
        total = add(total, box[d["name"]] if d["kind"] == "ref" else Interval.point(d["si"]))
    return total


def l1_space(sc: dict, grid: dict, g: Grounding, gates: dict, cells: list[dict] | None = None,
             filters: dict[str, tuple[float, float]] | None = None) -> list[Row]:
    """Space-level rows: one per cross constraint, the road-length bound, one per cell (default: all cells)."""
    filters = filters or {}
    box = logical_box(sc)
    rows = []
    for c in sc["constraints"]:
        verdict = judge(c, box)
        rows.append(_row(f"constraint:{c['src']}", None, verdict != NEVER, verdict,
                         f"keep({c['src']}) は論理空間全体で{VERDICT_TEXT[verdict]} ({c['where']})", SPACE_SOURCE))
    rl = roles(sc)
    v_ego = box[rl.ego_speed["name"]] if rl.ego_speed["kind"] == "ref" else Interval.point(rl.ego_speed["si"])
    t_end = _duration_bound(sc, box)
    margin = gate(gates, "l1.road_margin_m")
    need = add(mul(v_ego, t_end), Interval.point(g.ego_s0 + margin)).hi
    ok = need <= g.s_range[1]
    rows.append(_row("road_length_bound", None, ok, "pass" if ok else "fail",
                     f"必要道路長 s0 {g.ego_s0:g} m + Ve0,max {v_ego.hi * 3.6:.0f} km/h × t_end,max {t_end.hi:.2f} s "
                     f"+ 余裕 {margin:g} m = {need:.0f} m（走行可能区間 s≤{g.s_range[1]:.0f} m）", ROAD_SOURCE))
    for cell in cells if cells is not None else grid["cells"]:
        reasons = cell_reachability(sc, grid, cell, filters)
        label = cell_label(grid, cell)
        rows.append(_row(f"cell_reachable:{label}", None, not reasons, "unreachable" if reasons else "reachable",
                         "; ".join(reasons) or f"セル {label} は DSL 制約の下で到達可能（never 制約なし）", CELL_SOURCE))
    return rows

