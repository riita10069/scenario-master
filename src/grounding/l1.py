"""L1 gate (family-independent): the logical space on the map, before anything is simulated.

Space level, over the logical box (every independent range, derived enclosures):
- each cross constraint is always / maybe / never; `never` means the logical space is empty;
- every requested primary cover cell must be reachable: the cell meets every parameter range and no
  constraint is `never` inside it (sound: an unreachable verdict is a proof);
- required road length s0 + v_ego,max · t_end,max + margin must fit the usable s-range of the map.

Concrete level: only the duplicate key (quantised independent parameters, ISO 34505). Whether a concrete is
a meaningful test is judged by the AI after running it (validity.yaml), not by per-family rules here.
"""
from typing import Any

from src.common.units import UNITS
from src.common.yamlio import gate
from src.coverage.engine import cell_label
from src.grounding.ground import Grounding, roles
from src.grounding.intervals import NEVER, Interval, add, full_box, judge, logical_box, mul
from src.parser.profile import EPS, independent

Row = dict[str, Any]
VERDICT_TEXT = {"always": "常に成立", "maybe": "条件付きで成立", "never": "常に不成立"}
SPACE_SOURCE = "profile/PROFILE.md (L1: interval arithmetic over keep())"
CELL_SOURCE = "profile/PROFILE.md (L1: cover cell reachability); ISO 34505 (coverage)"
ROAD_SOURCE = "profile/PROFILE.md (L1: road length bound on the OpenDRIVE map)"
DUP_SOURCE = "ISO 34505 (coverage, frequency): one concrete per quantised parameter key"


def _row(check: str, concrete_id: str | None, passed: bool, verdict: str, detail: str, source: str) -> Row:
    return {"level": "L1", "check": check, "concrete_id": concrete_id, "passed": bool(passed), "verdict": verdict,
            "detail": detail, "source": source}


def quantised(sc: dict, values: dict[str, float], gates: dict) -> tuple[int, ...]:
    """Duplicate key (L1 and L4): independent parameters on the sampling grid."""
    step = gate(gates, "l1.grid_step")
    out = []
    for n in independent(sc):
        unit = sc["parameters"][n]["unit"]
        out.append(round(values[n] / UNITS[unit][1] / step[unit]))
    return tuple(out)


def duplicate_rows(sc: dict, concretes: list[dict], known_keys: set[tuple[int, ...]], gates: dict) -> list[Row]:
    """One row per concrete ({id, values}): its quantised key is new to the library and to the batch."""
    seen, rows = set(known_keys), []
    for con in concretes:
        key = quantised(sc, con["values"], gates)
        ok = key not in seen
        rows.append(_row("duplicate", con["id"], ok, "pass" if ok else "discard",
                         "重複なし" if ok else "量子化パラメータが既存の具体シナリオと同一", DUP_SOURCE))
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

