"""Coverage of a family: primary cover cells (the safety team's cross cover with `target:`), hits of committed
(AI-judged meaningful, human-approved) concretes, weighted coverage, freshness and holes.

Weighted coverage: cell weight = exposure weight (manifest.yaml `exposure`, synthetic 【仮定】) x criticality
weight (mean of the gates.yaml coverage.classes weights over the expectation classes the AI gave the cell's
concretes; the largest class weight for a cell without concretes, i.e. an unknown cell counts as critical).
Weighted coverage = sum(w * min(hits / target, 1)) / sum(w) over the cells inside the logical space.
"""
import json
from pathlib import Path

from src.common.paths import ROOT, concrete_dir, logical_path, manifest_path, request_dir
from src.common.units import UNITS
from src.common.yamlio import gate, load
from src.evidence import ledger
from src.parser.profile import EPS, derive, load_logical, parse_file, primary_cover, violations


# --- cells -------------------------------------------------------------------------------------
def _cells(dims: list[dict]) -> list[dict]:
    cells: list[dict] = [{}]
    for d in dims:
        cells = [{**c, d["name"]: [lo, hi]} for c in cells for lo, hi in zip(d["edges"], d["edges"][1:])]
    return cells


def grid(sc: dict) -> dict:
    """Primary cells plus the secondary (target-less) bucket and cross covers."""
    p = primary_cover(sc)
    buckets = {c["name"]: {"name": c["name"], "unit": c["unit"]["name"], "edges": [x["value"] for x in c["buckets"]["items"]]}
               for c in sc["cover"] if "buckets" in c}
    primary_names = {d["name"] for d in p["dims"]}
    return {"name": p["name"], "dims": p["dims"], "target": p["target"], "cells": _cells(p["dims"]),
            "secondary": [b for n, b in buckets.items() if n not in primary_names],
            "secondary_cross": [{"name": c["name"], "dims": [buckets[i["name"]] for i in c["items"]["items"]]}
                                for c in sc["cover"] if "items" in c and "target" not in c]}


def cell_label(g: dict, cell: dict) -> str:
    return " × ".join(f"{d['name']} {cell[d['name']][0]:g}–{cell[d['name']][1]:g} {d['unit']}" for d in g["dims"])


def _bucket(edges: list[float], v: float) -> int | None:
    return next((i for i in range(len(edges) - 1) if edges[i] <= v < edges[i + 1] or
                 (i == len(edges) - 2 and v == edges[-1])), None)


def cell_of(g: dict, values: dict[str, float]) -> dict | None:
    """Cell containing an SI assignment (buckets are [lo, hi), the last one is closed)."""
    cell = {}
    for d in g["dims"]:
        idx = _bucket(d["edges"], round(values[d["name"]] / UNITS[d["unit"]][1], 6))
        if idx is None:
            return None
        cell[d["name"]] = [d["edges"][idx], d["edges"][idx + 1]]
    return cell


def in_space(sc: dict, g: dict, cell: dict) -> bool:
    """Whether the cell lies inside the parameter ranges of logical space `sc` on every cover axis."""
    for d in g["dims"]:
        p, f = sc["parameters"][d["name"]], UNITS[d["unit"]][1]
        lo, hi = cell[d["name"]]
        if lo < p["min_si"] / f - EPS or hi > p["max_si"] / f + EPS:
            return False
    return True


# --- committed concretes -------------------------------------------------------------------------
def concrete_values(path: Path, sc: dict) -> dict[str, float]:
    ext = parse_file(path)["extends"]
    if len(ext) != 1:
        raise ValueError(f"{path}: a concrete file needs exactly one extend block")
    return derive(sc, ext[0]["pins"])


def committed_concretes(family: str, sc: dict, exclude_prefix: str | None = None,
                        only: set[str] | None = None) -> list[dict]:
    """library/<family>/concrete/*.osc -> [{id, path, values, inside}] (`inside`: no violation of `sc`).

    exclude_prefix drops one generator's ids (a request's own earlier attempt); `only` restricts to ids.
    """
    out = []
    for p in sorted(concrete_dir(family).glob("*.osc")):
        if exclude_prefix and p.stem.startswith(exclude_prefix):
            continue
        if only is not None and p.stem not in only:
            continue
        values = concrete_values(p, sc)
        out.append({"id": p.stem, "path": p, "values": values, "inside": not violations(sc, values)})
    return out


def _hits(dims: list[dict], concretes: list[dict]) -> dict[str, list[str]]:
    g = {"dims": dims}
    hits: dict[str, list[str]] = {}
    for c in concretes:
        cell = cell_of(g, c["values"])
        if cell is not None:
            hits.setdefault(cell_label(g, cell), []).append(c["id"])
    return hits


def table(g: dict, concretes: list[dict], space: dict) -> dict:
    """Hits per primary cell (in_space: inside logical space `space`) and per secondary cover."""
    hits = _hits(g["dims"], concretes)
    secondary = []
    for d in g["secondary"]:
        h = _hits([d], concretes)
        secondary.append({"name": d["name"], "unit": d["unit"], "buckets": [
            {"range": [lo, hi], "hits": len(h.get(cell_label({"dims": [d]}, {d["name"]: [lo, hi]}), []))}
            for lo, hi in zip(d["edges"], d["edges"][1:])]})
    for x in g["secondary_cross"]:
        h = _hits(x["dims"], concretes)
        secondary.append({"name": x["name"], "items": [d["name"] for d in x["dims"]], "cells": [
            {"label": cell_label(x, c), "hits": len(h.get(cell_label(x, c), []))} for c in _cells(x["dims"])]})
    return {
        "cover": g["name"], "target": g["target"],
        "items": [{"name": d["name"], "unit": d["unit"], "buckets": d["edges"]} for d in g["dims"]],
        "cells": [{"cell": c, "label": cell_label(g, c), "hits": len(hits.get(cell_label(g, c), [])),
                   "concretes": sorted(hits.get(cell_label(g, c), [])), "target": g["target"],
                   "in_space": in_space(space, g, c)} for c in g["cells"]],
        "secondary": secondary,
    }


# --- weights ---------------------------------------------------------------------------------------
def exposure_weight(exposure: dict, cell: dict) -> float:
    for e in exposure["cells"]:
        if all(e.get(k) == v for k, v in cell.items()):
            return float(e["weight"])
    return float(exposure["default_weight"])


def criticality_weight(classes: list[str], class_weights: dict[str, float]) -> float:
    if not classes:
        return max(class_weights.values())
    return sum(class_weights[c] for c in classes) / len(classes)


def weighted(cells: list[dict], exposure: dict, classes: dict[str, str], class_weights: dict[str, float]) -> dict:
    """Adds exposure/criticality/weight to every cell (in place) and returns the weighted coverage summary."""
    num = den = 0.0
    for c in cells:
        known = [classes[i] for i in c["concretes"] if i in classes]
        c["exposure_weight"] = exposure_weight(exposure, c["cell"])
        c["criticality_weight"] = round(criticality_weight(known, class_weights), 6)
        c["weight"] = round(c["exposure_weight"] * c["criticality_weight"], 6)
        if c["in_space"]:
            num += c["weight"] * min(c["hits"] / c["target"], 1.0)
            den += c["weight"]
    space = [c for c in cells if c["in_space"]]
    return {"weighted": round(num / den, 4) if den else 0.0,
            "unweighted": round(sum(min(c["hits"] / c["target"], 1.0) for c in space) / len(space), 4) if space else 0.0,
            "cells_full": sum(c["hits"] >= c["target"] for c in space), "cells": len(space)}


# --- evidence-derived facts ------------------------------------------------------------------------
def evaluations(family: str) -> list[dict]:
    """Accepted runs of the family, in ledger order: [{request_id, seq, recorded_at, candidate, concretes{id: class}}]."""
    out = []
    for req_id, rec in sorted(ledger.latest_records().items(), key=lambda kv: kv[1]["seq"]):
        if rec["family"] != family:
            continue
        path = request_dir(req_id) / "report.json"
        if not path.exists():
            continue
        rep = json.loads(path.read_text(encoding="utf-8"))
        if rep.get("status") != "ok":
            continue
        reg = rep.get("regression") or {}
        out.append({"request_id": req_id, "seq": rec["seq"], "recorded_at": rec["recorded_at"],
                    "candidate": reg.get("candidate"),
                    "concretes": {c["id"]: c["class"] for c in rep.get("concretes", [])}})
    return out


def family_coverage(family: str, gates: dict, extra_classes: dict[str, str] | None = None) -> dict:
    """Coverage body of one family from the committed library + evidence (no freshness)."""
    _, sc = load_logical(logical_path(family))
    g = grid(sc)
    concretes = [c for c in committed_concretes(family, sc) if c["inside"]]
    classes = {i: cls for ev in evaluations(family) for i, cls in ev["concretes"].items()}
    classes.update(extra_classes or {})
    tab = table(g, concretes, sc)
    manifest = load(manifest_path(family))
    weights = {k: v["weight"] for k, v in gate(gates, "coverage.classes").items()}
    tab["summary"] = weighted(tab["cells"], manifest["exposure"], classes, weights)
    tab["exposure_assumption"] = manifest["exposure"]["assumption"]
    return tab


def families() -> list[str]:
    """Library families: directories holding manifest.yaml, as library-relative paths."""
    lib = ROOT / "library"
    return sorted(p.parent.relative_to(lib).as_posix() for p in lib.rglob("manifest.yaml"))
