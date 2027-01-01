"""Trajectory measures of one esmini run: family-independent KPIs and simulator-health facts.

Pure functions over the dat2csv --extended trajectory; importable by the factory without running the
simulator. Bumper gaps use the vehicle boxes of the scenario that produced the trajectory
(<csv dir>/scenario.xosc, written by runner.run_scenario). Thresholds come from profile/gates.yaml `kpi.*`.
Nothing here decides whether a run is a meaningful test; the AI reads these facts and the birdseye image.
"""
from __future__ import annotations

import csv
import math
from pathlib import Path
from typing import Any

from lxml import etree

from src.common import yamlio
from src.common.paths import ROOT
from src.grounding import xodr
from src.parser.profile import parse_testcase

Row = dict[str, Any]
Rows = dict[str, list[Row]]
Geometry = dict[str, dict[str, float]]
SCENARIO_FILE = "scenario.xosc"


def gates() -> dict:
    return yamlio.load(ROOT / "profile" / "gates.yaml")


def load_trajectory(csv_path: Path | str) -> Rows:
    """{entity: [{t, road, lane, s, lat, v, x, y, h}]} in time order."""
    rows: Rows = {}
    with open(csv_path, newline="") as f:
        for r in csv.DictReader(f, skipinitialspace=True):
            rows.setdefault(r["name"].strip(), []).append({
                "t": float(r["time"]), "road": int(r["roadId"]), "lane": int(r["laneId"]), "s": float(r["s"]),
                "lat": float(r["t"]), "v": float(r["speed"]), "x": float(r["x"]), "y": float(r["y"]),
                "h": float(r["h"]),
            })
    return rows


def geometry(xosc_path: Path | str) -> Geometry:
    """Inline vehicle boxes relative to the esmini reference point: {entity: {front, rear, width, length}}."""
    root = etree.parse(str(xosc_path)).getroot()
    out = {}
    for obj in root.iter("ScenarioObject"):
        bb = obj.find("Vehicle/BoundingBox")
        cx = float(bb.find("Center").get("x"))
        dim = bb.find("Dimensions")
        length, width = float(dim.get("length")), float(dim.get("width"))
        out[obj.get("name")] = {"front": cx + length / 2, "rear": length / 2 - cx, "width": width, "length": length}
    return out


def bumper_gap(geo: Geometry, e: Row, g: Row) -> float:
    return g["s"] - e["s"] - geo["Ego"]["front"] - geo["Target"]["rear"]


def conflict(geo: Geometry, ego: list[Row], tgt: list[Row]) -> list[tuple[float, float, float, float]]:
    """Frames with Target in Ego's lane and ahead: (t, bumper gap, closing speed, Ego speed)."""
    return [(e["t"], bumper_gap(geo, e, g), e["v"] - g["v"], e["v"])
            for e, g in zip(ego, tgt) if g["lane"] == e["lane"] and g["s"] > e["s"]]


def footprint(row: Row, box: dict[str, float]) -> list[tuple[float, float]]:
    """World corners of an actor's bounding box at one frame (x, y, heading h from the trajectory)."""
    c, s = math.cos(row["h"]), math.sin(row["h"])
    hw = box["width"] / 2
    local = ((box["front"], hw), (box["front"], -hw), (-box["rear"], -hw), (-box["rear"], hw))
    return [(row["x"] + lx * c - ly * s, row["y"] + lx * s + ly * c) for lx, ly in local]


def _overlap(a: list[tuple[float, float]], b: list[tuple[float, float]]) -> bool:
    """Separating-axis test of two convex quadrilaterals (oriented boxes): True iff they intersect."""
    for poly in (a, b):
        for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
            nx, ny = y0 - y1, x1 - x0
            pa = [nx * x + ny * y for x, y in a]
            pb = [nx * x + ny * y for x, y in b]
            if max(pa) < min(pb) or max(pb) < min(pa):
                return False
    return True


def first_contact(geo: Geometry, ego: list[Row], tgt: list[Row]) -> tuple[Row, Row] | None:
    """First frame whose oriented bounding boxes intersect (heading included, as esmini's collision check), or None."""
    for e, g in zip(ego, tgt):
        if _overlap(footprint(e, geo["Ego"]), footprint(g, geo["Target"])):
            return e, g
    return None


def artefact(rows: Rows, g: dict) -> dict[str, Any] | None:
    """F11: first speed or position jump of any actor ({actor, t, what}) or None."""
    max_accel, max_jump = yamlio.gate(g, "kpi.artefact_accel_mps2"), yamlio.gate(g, "kpi.artefact_jump_m")
    for name, traj in sorted(rows.items()):
        for a, b in zip(traj, traj[1:]):
            dt = b["t"] - a["t"]
            if dt <= 0:
                continue
            if abs(b["v"] - a["v"]) / dt > max_accel:
                return {"actor": name, "t": b["t"], "what": f"|Δv/Δt|={abs(b['v'] - a['v']) / dt:.1f} m/s²"}
            if b["road"] == a["road"] and abs((b["s"] - a["s"]) - (a["v"] + b["v"]) / 2 * dt) > max_jump:
                return {"actor": name, "t": b["t"], "what": f"位置ジャンプ {b['s'] - a['s']:.2f} m/フレーム"}
    return None


def road_end_reached(rows: Rows, roads: dict, g: dict) -> bool:
    """Any actor ends within the margin of the end of a road that has no successor."""
    margin = yamlio.gate(g, "kpi.road_end_margin_m")
    for traj in rows.values():
        road = roads[traj[-1]["road"]]
        if not road.has_successor and traj[-1]["s"] >= road.length - margin:
            return True
    return False


def off_road(rows: Rows, roads: dict) -> str | None:
    """First frame of any actor outside the driving lanes of its road, or None."""
    for name, traj in sorted(rows.items()):
        bad = next((p for p in traj if p["lane"] not in roads[p["road"]].driving_lanes), None)
        if bad:
            return f"{name} t={bad['t']:.2f}s lane {bad['lane']}"
    return None


def lane_events(rows: Rows) -> dict[str, list[dict[str, Any]]]:
    """Lane changes per actor as reported by esmini: [{t, from, to}]."""
    return {name: [{"t": round(b["t"], 3), "from": a["lane"], "to": b["lane"]}
                   for a, b in zip(traj, traj[1:]) if a["lane"] != b["lane"]]
            for name, traj in sorted(rows.items())}


def sample(rows: Rows, geo: Geometry, times: list[float]) -> list[dict[str, Any]]:
    """State of every actor at the frames nearest to `times` plus the Ego-Target bumper gap (Target ahead > 0)."""
    ego, tgt = rows["Ego"], rows["Target"]
    out = []
    for t in times:
        i = min(range(len(ego)), key=lambda k: abs(ego[k]["t"] - t))
        e, g = ego[i], tgt[i]
        out.append({"t": round(e["t"], 3), "gap_m": round(bumper_gap(geo, e, g), 2), "same_lane": e["lane"] == g["lane"],
                    **{name: {k: round(r[i][k], 3) if isinstance(r[i][k], float) else r[i][k]
                              for k in ("lane", "s", "lat", "v")} for name, r in sorted(rows.items())}})
    return out


def measures(geo: Geometry, rows: Rows, xodr_path: Path | str, g: dict) -> dict[str, Any]:
    """KPI dict of one run: conflict measures (before the first contact), collision, lane events and the
    simulator-health facts."""
    ego, tgt = rows["Ego"], rows["Target"]
    roads = xodr.load(xodr_path).roads
    contact = first_contact(geo, ego, tgt)
    t_contact = contact[0]["t"] if contact else None
    frames = [f for f in conflict(geo, ego, tgt) if t_contact is None or f[0] < t_contact]
    ttcs = [gap / c for _, gap, c, _ in frames if c > yamlio.gate(g, "kpi.min_closing_speed_mps")]
    thws = [gap / v for _, gap, _, v in frames if v > yamlio.gate(g, "kpi.min_ego_speed_for_thw_mps")]
    decel = max(((a["v"] - b["v"]) / (b["t"] - a["t"]) for a, b in zip(ego, ego[1:]) if b["t"] > a["t"]),
                default=0.0)
    art = artefact(rows, g)
    return {
        "min_ttc_s": round(min(ttcs), 2) if ttcs else None,   # None: Ego never closed in on a lead in its lane
        "min_thw_s": round(min(thws), 2) if thws else None,   # time headway = bumper gap / Ego speed
        "min_gap_m": round(min(gap for _, gap, _, _ in frames), 2) if frames else None,
        "max_decel_mps2": round(decel, 2),
        "aeb": decel >= yamlio.gate(g, "kpi.aeb_decel_mps2"),
        "collision": contact is not None,
        "contact_time_s": round(t_contact, 3) if contact else None,
        "impact_speed_mps": round(max(contact[0]["v"] - contact[1]["v"], 0.0), 2) if contact else None,
        "lead_entry_time_s": round(frames[0][0], 3) if frames else None,  # Target first ahead in Ego's lane
        "lane_events": lane_events(rows),
        "duration_s": round(ego[-1]["t"], 3),
        "overlap_at_start": first_contact(geo, ego[:1], tgt[:1]) is not None,
        "off_road": off_road(rows, roads),
        "road_end_reached": road_end_reached(rows, roads, g),
        "speed_jump": art is not None,
        "artefact": art and f"{art['actor']} t={art['t']:.2f}s {art['what']}",
    }


def _kpi_key(name: str, kpis: dict[str, Any]) -> str:
    """record(<name>) -> KPI key: exact name or name + unit suffix (min_ttc -> min_ttc_s)."""
    if name in kpis:
        return name
    keys = [k for k in kpis if k.rsplit("_", 1)[0] == name]
    if len(keys) != 1:
        raise KeyError(f"record({name}) names no KPI computed by esmini_mcp (available: {sorted(kpis)})")
    return keys[0]


def extract_kpis(trajectory_csv: Path | str, testcase_path: Path | str, xodr_path: Path | str) -> dict[str, Any]:
    """KPI dict + the testcase criteria (SI, passed through) + the values of its record() lines."""
    csv_path = Path(trajectory_csv)
    g = gates()
    kpis = measures(geometry(csv_path.parent / SCENARIO_FILE), load_trajectory(csv_path), xodr_path, g)
    testcase = parse_testcase(testcase_path)
    recorded = [{"name": k["name"], "unit": k.get("unit"), "text": k.get("text"),
                 "value": kpis[_kpi_key(k["name"], kpis)]} for k in testcase["kpis"]]
    return {**kpis, "criteria": dict(sorted(testcase["criteria"].items())), "recorded": recorded}
