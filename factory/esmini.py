"""esmini adapter: headless runs, OpenDRIVE/template scene facts and trajectory measures shared by gate and SUT."""
import csv
import os
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

from .compile import compile_xosc, geometry

DT = 0.05
AEB_DECEL_MPS2 = 8.0          # ReferenceDriver AEB applies 8.34 m/s^2; its driver braking is <= 7.6
ARTEFACT_ACCEL_MPS2 = 10.0    # F11: |dv/dt| above this is not a car
ARTEFACT_JUMP_M = 0.5         # F11: |ds - v dt| per frame


def esmini_bin():
    return Path(os.environ.get("ESMINI_BIN", ".esmini/bin")).resolve()


def esmini_version():
    try:
        out = subprocess.run([str(esmini_bin() / "esmini"), "--version"], capture_output=True, text=True).stdout
    except OSError:
        return "unavailable"
    tag = [ln.split(":", 1)[1].strip() for ln in out.splitlines() if "GIT TAG" in ln]
    return tag[0] if tag else "unknown"


@lru_cache(maxsize=None)
def scene(template: Path):
    """Road network and initial placement used by the template (Ego LanePosition, Target RelativeLanePosition)."""
    root = ET.parse(template).getroot()
    xodr = (template.parent / root.find("RoadNetwork/LogicFile").get("filepath")).resolve()
    roads = {}
    for road in ET.parse(xodr).getroot().iter("road"):
        link = road.find("link")
        sections = []
        for sec in road.iter("laneSection"):
            lanes = {}
            for lane in sec.iter("lane"):
                w = lane.find("width")
                mark = lane.find("roadMark")
                lanes[int(lane.get("id"))] = {"type": lane.get("type"), "width": float(w.get("a")) if w is not None else 0.0,
                                              "mark_width": float(mark.get("width")) if mark is not None else 0.0}
            sections.append((float(sec.get("s")), lanes))
        driving = {i for _, lanes in sections for i, ln in lanes.items() if ln["type"] == "driving" and i != 0}
        roads[int(road.get("id"))] = {
            "length": float(road.get("length")),
            "has_successor": link is not None and link.find("successor") is not None,
            "driving_lanes": driving, "sections": sections,
            "min_lanes": float(max(sum(1 for i in driving if i > 0), sum(1 for i in driving if i < 0))),
        }
    decls = {p.get("name"): p.get("value") for p in root.iter("ParameterDeclaration")}
    ego_pos = root.find(".//Private[@entityRef='Ego']//LanePosition")
    tgt_pos = root.find(".//Private[@entityRef='Target']//RelativeLanePosition")
    ego_lane = int(ego_pos.get("laneId"))
    s0 = ego_pos.get("s")
    return {"roads": roads, "road": int(ego_pos.get("roadId")), "ego_lane": ego_lane,
            "target_lane": ego_lane + int(tgt_pos.get("dLane")),
            "ego_s0": float(decls[s0[1:]] if s0.startswith("$") else s0),
            "ego_offset": float(ego_pos.get("offset", "0")), "target_offset": float(tgt_pos.get("offset", "0")),
            "vehicles": geometry(template)}


def simulate(template: Path, sc, values, sut):
    """Run esmini headless with a fixed timestep; return {entity: [samples]}."""
    with tempfile.TemporaryDirectory(prefix="factory-") as tmp:
        tmp = Path(tmp)
        xosc = compile_xosc(template, sc, values, sut, tmp / "scenario.xosc")
        bin_dir = esmini_bin()
        subprocess.run([str(bin_dir / "esmini"), "--headless", "--osc", str(xosc), "--fixed_timestep", str(DT),
                        "--record", "sim.dat", "--logfile_path", "log.txt"], cwd=tmp, check=True, capture_output=True)
        subprocess.run([str(bin_dir / "dat2csv"), "sim.dat", "--extended"], cwd=tmp, check=True, capture_output=True)
        rows = {}
        with open(tmp / "sim.csv") as f:
            for r in csv.DictReader(f, skipinitialspace=True):
                rows.setdefault(r["name"].strip(), []).append({
                    "t": float(r["time"]), "road": int(r["roadId"]), "lane": int(r["laneId"]),
                    "s": float(r["s"]), "lat": float(r["t"]), "v": float(r["speed"]),
                })
    return rows


def run_parallel(fn, items):
    with ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as ex:
        return list(ex.map(fn, items))


def bumper_gap(sc_geo, e, g):
    return g["s"] - e["s"] - sc_geo["Ego"]["front"] - sc_geo["Target"]["rear"]


def conflict(geo, ego, tgt):
    """Frames with Target in Ego's lane and ahead: (t, bumper gap, closing speed, Ego speed)."""
    return [(e["t"], bumper_gap(geo, e, g), e["v"] - g["v"], e["v"])
            for e, g in zip(ego, tgt) if g["lane"] == e["lane"] and g["s"] > e["s"]]


def first_contact(geo, ego, tgt):
    """First frame whose bounding boxes overlap (longitudinal and lateral), or None."""
    half_w = (geo["Ego"]["width"] + geo["Target"]["width"]) / 2
    for e, g in zip(ego, tgt):
        if abs(g["lat"] - e["lat"]) < half_w and g["s"] - geo["Target"]["rear"] < e["s"] + geo["Ego"]["front"] \
                and g["s"] + geo["Target"]["front"] > e["s"] - geo["Ego"]["rear"]:
            return e, g
    return None


def artefact(rows):
    """F11: first speed or position jump of any actor ({actor, t, what}) or None."""
    for name, traj in sorted(rows.items()):
        for a, b in zip(traj, traj[1:]):
            dt = b["t"] - a["t"]
            if dt <= 0:
                continue
            if abs(b["v"] - a["v"]) / dt > ARTEFACT_ACCEL_MPS2:
                return {"actor": name, "t": b["t"], "what": f"|Δv/Δt|={abs(b['v'] - a['v']) / dt:.1f} m/s²"}
            if b["road"] == a["road"] and abs((b["s"] - a["s"]) - (a["v"] + b["v"]) / 2 * dt) > ARTEFACT_JUMP_M:
                return {"actor": name, "t": b["t"], "what": f"位置ジャンプ {b['s'] - a['s']:.2f} m/フレーム"}
    return None


def measures(geo, rows):
    """Response measures of one run: min TTC / headway / bumper gap, braking, contact and impact speed."""
    ego, tgt = rows["Ego"], rows["Target"]
    frames = conflict(geo, ego, tgt)
    ttcs = [gap / c for _, gap, c, _ in frames if c > 0.1]
    thws = [gap / v for _, gap, _, v in frames if v > 0.1]
    decel = max(((a["v"] - b["v"]) / DT for a, b in zip(ego, ego[1:])), default=0.0)
    contact = first_contact(geo, ego, tgt)
    art = artefact(rows)
    return {
        "min_ttc_s": round(min(ttcs), 2) if ttcs else None,   # None: Ego never closed in after the cut-in
        "min_thw_s": round(min(thws), 2) if thws else None,   # time headway = bumper gap / Ego speed
        "min_gap_m": round(min(gap for _, gap, _, _ in frames), 2) if frames else None,
        "max_decel_mps2": round(decel, 2),
        "aeb": decel >= AEB_DECEL_MPS2,
        "collision": contact is not None,
        "impact_speed_mps": round(max(contact[0]["v"] - contact[1]["v"], 0.0), 2) if contact else None,
        "artefact": art and f"{art['actor']} t={art['t']:.2f}s {art['what']}",
    }
