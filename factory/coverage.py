"""Cover cells from the DSL cover() directives and hit counts of approved (gate-valid) concretes.

The primary coverage metric belongs to the safety team: it is the one cross cover with a
`target:` (e.g. cover(gap_x_ego, items: [initial_gap, ego_speed], target: 3)). Every other
cover() is secondary (reported in coverage.json, never a target). cover_policy() enforces that a
request may only add bucket edges to existing covers and add new target-less covers.
"""
from pathlib import Path

from .profile_parser import EPS, UNITS, ProfileError, derive, parse_file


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


def _cells(dims):
    cells = [{}]
    for d in dims:
        cells = [{**c, d["name"]: [lo, hi]} for c in cells for lo, hi in zip(d["edges"], d["edges"][1:])]
    return cells


def grid(sc):
    """Primary cells (the cross cover with target) plus secondary bucket and cross covers."""
    buckets = {c["name"]: _bucket_cover(sc, c) for c in sc["cover"] if "buckets" in c}
    crosses = [c for c in sc["cover"] if "items" in c]
    for c in crosses:
        missing = [i["name"] for i in c["items"]["items"] if i["name"] not in buckets]
        if missing:
            raise ProfileError(f"cover({c['name']}) items {missing} need cover(<item>, unit: .., buckets: [..])")
    primary = [c for c in crosses if "target" in c]
    if len(primary) != 1:
        raise ProfileError("profile v0 needs exactly one cross cover with target: (the primary coverage metric)")
    dims = [buckets[i["name"]] for i in primary[0]["items"]["items"]]
    return {"name": primary[0]["name"], "dims": dims, "target": int(primary[0]["target"]["value"]),
            "cells": _cells(dims),
            "secondary": [b for n, b in buckets.items() if n not in {d["name"] for d in dims}],
            "secondary_cross": [{"name": c["name"], "dims": [buckets[i["name"]] for i in c["items"]["items"]]}
                                for c in crosses if "target" not in c]}


def cover_policy(base, head):
    """Violations (Japanese) of the coverage-metric policy, comparing head covers with the approved base."""
    bcov, hcov = ({c["name"]: c for c in s["cover"]} for s in (base, head))
    bad = []
    for name, b in bcov.items():
        h = hcov.get(name)
        if h is None:
            bad.append(f"cover({name}) が削除されています（既存のカバレッジ指標は安全チームの管理対象で、削除・置換できません）")
            continue
        for key in sorted((set(b) | set(h)) - {"buckets", "text"}):
            if b.get(key) != h.get(key):
                bad.append(f"cover({name}) の {key} は変更できません（既存のカバレッジ指標は安全チームの管理対象）")
        if "buckets" in b:
            old = [x["value"] for x in b["buckets"]["items"]]
            new = [x["value"] for x in h.get("buckets", {"items": []})["items"]]
            removed = ", ".join(f"{x:g}" for x in old if x not in new)
            if removed:
                bad.append(f"cover({name}) の bucket 境界 {removed} が削除されています（既存の軸に境界を追加することのみ可能）")
    for name, h in hcov.items():
        if name not in bcov and "target" in h:
            bad.append(f"新しい cover({name}) に target は指定できません（主カバレッジ指標は安全チームの既存指標のみ。"
                       "新しい cover() は副次指標として target なしで追加してください）")
    return bad


def cell_label(g, cell):
    return " × ".join(f"{d['name']} {cell[d['name']][0]:g}–{cell[d['name']][1]:g} {d['unit']}" for d in g["dims"])


def _bucket(edges, v):
    return next((i for i in range(len(edges) - 1) if edges[i] <= v < edges[i + 1] or
                 (i == len(edges) - 2 and v == edges[-1])), None)


def cell_of(g, values):
    """Cell containing an SI assignment (buckets are [lo, hi), the last one is closed)."""
    cell = {}
    for d in g["dims"]:
        idx = _bucket(d["edges"], round(values[d["name"]] / UNITS[d["unit"]][1], 6))
        if idx is None:
            return None
        cell[d["name"]] = [d["edges"][idx], d["edges"][idx + 1]]
    return cell


def in_space(sc, g, cell):
    """Whether the cell lies inside the parameter ranges of logical space sc (on every cover axis)."""
    for d in g["dims"]:
        p, f = sc["parameters"][d["name"]], UNITS[d["unit"]][1]
        lo, hi = cell[d["name"]]
        if lo < p["min_si"] / f - EPS or hi > p["max_si"] / f + EPS:
            return False
    return True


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


def _hits(dims, concretes):
    g = {"dims": dims}
    hits = {}
    for c in concretes:
        cell = cell_of(g, c["values"])
        if cell is not None:
            hits[cell_label(g, cell)] = hits.get(cell_label(g, cell), 0) + 1
    return hits


def table(g, concretes, space):
    """coverage.json body: hits per primary cell (in_space = inside logical space `space`) and secondary covers.

    Callers pass gate-valid concretes only; concretes are re-binned into g's cells, so a "before" table of the
    base concretes uses the head cells and marks cells outside the base ranges with in_space = false.
    """
    hits = _hits(g["dims"], concretes)
    secondary = []
    for d in g["secondary"]:
        h = _hits([d], concretes)
        secondary.append({"name": d["name"], "unit": d["unit"], "buckets": [
            {"range": [lo, hi], "hits": h.get(cell_label({"dims": [d]}, {d["name"]: [lo, hi]}), 0)}
            for lo, hi in zip(d["edges"], d["edges"][1:])]})
    for x in g["secondary_cross"]:
        h = _hits(x["dims"], concretes)
        secondary.append({"name": x["name"], "items": [d["name"] for d in x["dims"]], "cells": [
            {"label": cell_label(x, c), "hits": h.get(cell_label(x, c), 0)} for c in _cells(x["dims"])]})
    return {
        "cover": g["name"],
        "items": [{"name": d["name"], "unit": d["unit"], "buckets": d["edges"]} for d in g["dims"]],
        "target": g["target"],
        "cells": [{"cell": c, "label": cell_label(g, c), "hits": hits.get(cell_label(g, c), 0),
                   "target": g["target"], "in_space": in_space(space, g, c)} for c in g["cells"]],
        "secondary": secondary,
    }
