"""Cover cells from the DSL cover() directives and hit counts of approved (gate-valid) concretes."""
from pathlib import Path

from .profile_parser import UNITS, ProfileError, derive, parse_file


def _bucket_cover(sc, b):
    name = b["name"]
    if name not in sc["parameters"]:
        raise ProfileError(f"cover({name}) needs a declared parameter")
    edges = [x["value"] for x in b["buckets"]["items"]]
    if edges != sorted(edges) or len(edges) < 2:
        raise ProfileError(f"cover({name}) buckets must be ascending with at least two edges")
    unit = b["unit"]["name"]
    if UNITS.get(unit, (None,))[0] != sc["parameters"][name]["type"]:
        raise ProfileError(f"cover({name}) unit '{unit}' does not match its type")
    return {"name": name, "unit": unit, "edges": edges}


def grid(sc):
    """Primary cells from the cross cover (`cover(x, items: [a, b], target: n)`); other bucket covers are secondary."""
    crosses = [c for c in sc["cover"] if "items" in c]
    if len(crosses) != 1:
        raise ProfileError("profile v0 needs exactly one cross cover(name, items: [...], target: n)")
    cross = crosses[0]
    buckets = {c["name"]: _bucket_cover(sc, c) for c in sc["cover"] if "buckets" in c}
    items = [i["name"] for i in cross["items"]["items"]]
    missing = [n for n in items if n not in buckets]
    if missing:
        raise ProfileError(f"cover items {missing} need cover(<item>, unit: .., buckets: [..])")
    dims = [buckets[n] for n in items]
    cells = [{}]
    for d in dims:
        cells = [{**c, d["name"]: [lo, hi]} for c in cells for lo, hi in zip(d["edges"], d["edges"][1:])]
    return {"name": cross["name"], "dims": dims, "target": int(cross["target"]["value"]), "cells": cells,
            "secondary": [b for n, b in buckets.items() if n not in items]}


def cell_label(g, cell):
    return " × ".join(f"{d['name']} {cell[d['name']][0]:g}–{cell[d['name']][1]:g} {d['unit']}" for d in g["dims"])


def cell_of(g, values):
    """Cell containing an SI assignment (buckets are [lo, hi), the last one is closed)."""
    cell = {}
    for d in g["dims"]:
        v = round(values[d["name"]] / UNITS[d["unit"]][1], 6)
        idx = _bucket(d["edges"], v)
        if idx is None:
            return None
        cell[d["name"]] = [d["edges"][idx], d["edges"][idx + 1]]
    return cell


def approved_concretes(family, exclude_req, sc):
    """Committed concretes: family baseline plus every other request's concrete/*.osc (values incl. derived)."""
    paths = sorted(Path("families", family, "concrete").glob("*.osc"))
    for req in sorted(Path("requests").glob("*/")):
        if req.name != exclude_req:
            paths += sorted((req / "concrete").glob("*.osc"))
    out = []
    for p in paths:
        ext = parse_file(p)["extends"]
        if len(ext) != 1:
            raise ProfileError(f"{p}: a concrete file needs exactly one extend block")
        out.append({"id": p.stem, "path": str(p), "values": derive(sc, ext[0]["pins"])})
    return out


def _bucket(edges, v):
    return next((i for i in range(len(edges) - 1) if edges[i] <= v < edges[i + 1] or
                 (i == len(edges) - 2 and v == edges[-1])), None)


def table(g, concretes):
    """coverage.json body: hits per primary cell and per secondary bucket (callers pass gate-valid concretes only)."""
    hits = {}
    for c in concretes:
        cell = cell_of(g, c["values"])
        if cell is not None:
            key = cell_label(g, cell)
            hits[key] = hits.get(key, 0) + 1
    secondary = []
    for d in g["secondary"]:
        counts = [0] * (len(d["edges"]) - 1)
        for c in concretes:
            i = _bucket(d["edges"], round(c["values"][d["name"]] / UNITS[d["unit"]][1], 6))
            if i is not None:
                counts[i] += 1
        secondary.append({"name": d["name"], "unit": d["unit"], "buckets": [
            {"range": [lo, hi], "hits": n} for (lo, hi), n in zip(zip(d["edges"], d["edges"][1:]), counts)]})
    return {
        "cover": g["name"],
        "items": [{"name": d["name"], "unit": d["unit"], "buckets": d["edges"]} for d in g["dims"]],
        "target": g["target"],
        "cells": [{"cell": c, "label": cell_label(g, c), "hits": hits.get(cell_label(g, c), 0),
                   "target": g["target"]} for c in g["cells"]],
        "secondary": secondary,
    }
