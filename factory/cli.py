"""python -m factory {classify,run,verify,publish} -- run from the repository root.

Exit codes of `run`: 0 ok, 1 gate rejected concretes, 2 policy violation (needs_human),
3 input error (request.yaml / DSL / base unavailable; fix and retry, not counted as an attempt).
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from . import miniyaml
from .compile import geometry
from .concretize import concretize, reachable_span, seed_of
from .coverage import approved_concretes, cell_label, cover_policy, grid, table
from .esmini import esmini_version, simulate
from .evidence import coverage_svg, crossing, manifest, regression_svg, rejected_svg, sha256_bytes, sha256_json
from .gate import gate, quantised
from .profile_parser import UNITS, ProfileError, holds, independent, parse_file, violations
from .regress import regress
from .report import markdown, write_json
from .sut import measure

MAX_ATTEMPTS = 3
KINDS = ("extend_space", "fill_coverage")
CLEANUP_SAMPLES_PER_CELL = 6
CLEAR_GAP_M = 2.0  # rejected_example.svg: valid counterpart must visibly be ahead at the lane crossing
EPS = 1e-6


class InputError(Exception):
    pass


# --- inputs ---------------------------------------------------------------------------------
def load_request(req_id):
    path = Path("requests", req_id, "request.yaml")
    if not path.exists():
        raise InputError(f"{path} がありません")
    req = miniyaml.loads(path.read_text(encoding="utf-8"))
    if not isinstance(req, dict):
        raise InputError(f"{path}: マッピングではありません")
    for key in ("id", "issue", "family", "kind", "summary", "requested_cells"):
        if req.get(key) in (None, ""):
            raise InputError(f"{path}: '{key}' がありません")
    if req["id"] != req_id:
        raise InputError(f"{path}: id '{req['id']}' がディレクトリ名 {req_id} と一致しません")
    if req["kind"] not in KINDS:
        raise InputError(f"{path}: kind は {KINDS} のいずれか")
    if not Path("families", req["family"], "logical.osc").exists():
        raise InputError(f"{path}: family '{req['family']}' がありません")
    cells = req["requested_cells"]
    if not isinstance(cells, list) or not cells or not all(isinstance(c, dict) and c for c in cells):
        raise InputError(f"{path}: requested_cells は {{軸: [下限, 上限]}} のリスト")
    for c in cells:
        for k, v in c.items():
            if not (isinstance(v, list) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v) and v[0] < v[1]):
                raise InputError(f"{path}: requested_cells の {k}: {v} は [下限, 上限] の数値ペアではありません")
    rc = req.get("regression_check") or {"baseline": "v3.3", "candidate": "v3.4"}
    for role in ("baseline", "candidate"):
        if not Path("sut", f"{rc.get(role)}.yaml").exists():
            raise InputError(f"{path}: regression_check.{role} の sut/{rc.get(role)}.yaml がありません")
    req["regression_check"] = rc
    return req


def scenario_of(path):
    scenarios = parse_file(path)["scenarios"]
    if len(scenarios) != 1:
        raise ProfileError(f"{path}: logical.osc needs exactly one scenario")
    return next(iter(scenarios.items()))


def base_logical(family, base_file):
    """Text of the approved logical.osc: --base file or `git show $FACTORY_BASE_REF:families/<f>/logical.osc`."""
    if base_file:
        return Path(base_file).read_text(encoding="utf-8")
    ref = os.environ.get("FACTORY_BASE_REF", "origin/main")
    try:
        return subprocess.run(["git", "show", f"{ref}:families/{family}/logical.osc"], capture_output=True,
                              text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        raise InputError(f"承認済み logical.osc を {ref} から取得できません（--base で指定可）") from None


def parse_base(text):
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp, "logical.osc")
        p.write_text(text, encoding="utf-8")
        return scenario_of(p)[1]


# --- classification and policy --------------------------------------------------------------
def _do_shape(node):
    if isinstance(node, dict):
        return {k: _do_shape(v) for k, v in node.items() if k != "line"}
    if isinstance(node, list):
        return [_do_shape(v) for v in node]
    return node


def _cover_src(c):
    def show(v):
        if v["kind"] == "list":
            return "[" + ", ".join(show(x) for x in v["items"]) + "]"
        if v["kind"] == "number":
            return f"{v['value']:g}"
        return v.get("name") or v.get("src") or f'"{v.get("value")}"'

    return ", ".join(f"{k}: {show(v)}" for k, v in c.items() if k != "name")


def classify_models(base, sc):
    diff = []
    for name in sorted(set(base["parameters"]) | set(sc["parameters"])):
        b, n = base["parameters"].get(name), sc["parameters"].get(name)
        if b is None or n is None:
            diff.append(f"パラメータ {name} を{'追加' if b is None else '削除'}")
        elif b.get("src") != n.get("src") or b["type"] != n["type"]:
            diff.append(f"{name}: {b.get('src')} -> {n.get('src')}")
    bder, nder = ({k: d["src"] for k, d in s["derived"].items()} for s in (base, sc))
    diff += [f"導出式 {k}: keep({bder.get(k, '（なし）')}) -> keep({nder.get(k, '（削除）')})"
             for k in sorted(set(bder) | set(nder)) if bder.get(k) != nder.get(k)]
    bsrc, nsrc = [c["src"] for c in base["constraints"]], [c["src"] for c in sc["constraints"]]
    diff += [f"制約を追加: keep({s})" for s in nsrc if s not in bsrc]
    diff += [f"制約を削除: keep({s})" for s in bsrc if s not in nsrc]
    if base["roads"] != sc["roads"]:
        diff.append("road の制約を変更")
    bcov, ncov = ({c["name"]: _cover_src(c) for c in s["cover"]} for s in (base, sc))
    diff += [f"cover({k}): {bcov.get(k, '（なし）')} -> {ncov.get(k, '（削除）')}"
             for k in sorted(set(bcov) | set(ncov)) if bcov.get(k) != ncov.get(k)]
    if _do_shape(base["do"]) != _do_shape(sc["do"]) or base["actors"] != sc["actors"]:
        diff.append("do ツリー / アクターを変更")
    return ("in_range" if not diff else "out_of_range"), diff


def requested_cells(req, sc, g):
    """Map request.yaml requested_cells onto the primary cover cells.

    Axes that are not primary cover axes (e.g. rel_speed) are FILTERS: generation samples only inside
    the requested range, while targets, coverage and the report stay per primary cell (projection).
    Returns (cells [(cell, label)], violations, filters {name: (lo_si, hi_si)}, filter labels).
    """
    dims = {d["name"]: d for d in g["dims"]}
    units = {d["name"]: d["unit"] for d in g["secondary"]}
    out, bad, filters, labels = [], [], {}, {}
    for entry in req["requested_cells"]:
        for name in sorted(set(entry) - set(dims)):
            if name not in independent(sc):
                raise InputError(f"requested_cells の軸 {name} は cover 軸 {sorted(dims)} でも独立パラメータでもありません")
            p = sc["parameters"][name]
            unit = units.get(name, p["unit"])
            f = UNITS[unit][1]
            lo, hi = entry[name]
            if lo < p["min_si"] / f - EPS or hi > p["max_si"] / f + EPS:
                bad.append(f"要求範囲 {name} {lo:g}–{hi:g} {unit} が論理空間 {name} {p['src']} に含まれません（範囲の縮小）")
            if name in filters and filters[name] != (lo * f, hi * f):
                raise InputError(f"requested_cells の副次軸 {name} は全エントリで同じ範囲にしてください（フィルタとして扱います）")
            filters[name], labels[name] = (lo * f, hi * f), f"{lo:g}–{hi:g} {unit}"
        box = {}
        for name, d in dims.items():
            lo, hi = entry.get(name, [d["edges"][0], d["edges"][-1]])
            p, f = sc["parameters"][name], UNITS[d["unit"]][1]
            if lo < p["min_si"] / f - EPS or hi > p["max_si"] / f + EPS:
                bad.append(f"要求範囲 {name} {lo:g}–{hi:g} {d['unit']} が論理空間 {name} {p['src']} に含まれません（範囲の縮小）")
            if lo not in d["edges"] or hi not in d["edges"]:
                bad.append(f"要求範囲 {name} {lo:g}–{hi:g} {d['unit']} が cover の bucket 境界 {d['edges']} と一致しません")
            box[name] = (lo, hi)
        for cell in g["cells"]:
            if all(box[n][0] <= cell[n][0] and cell[n][1] <= box[n][1] for n in dims):
                item = (cell, cell_label(g, cell))
                if item not in out:
                    out.append(item)
    for c in sc["constraints"]:
        if len(c["names"]) == 1 and (c["names"][0] in dims or c["names"][0] in filters):
            bad.append(f"keep({c['src']}) は要求セルの軸 {c['names'][0]} を直接制限します（範囲の縮小）")
    return out, bad, filters, labels


# --- pipeline -------------------------------------------------------------------------------
def _span_text(bounds, hits, unit):
    lo, hi = bounds
    w = (hi - lo) / len(hits)
    parts = [f"{lo + i * w:g}–{lo + (i + 1) * w:g}" for i, h in enumerate(hits) if h]
    return f"{len(parts)}/{len(hits)} 区間" + (f"（{', '.join(parts)} {unit}）" if parts else "")


def execute(req_id, base_text, out_dir: Path, attempt, history):
    """Run concretize -> gate -> SUT -> coverage -> regression -> evidence -> report into out_dir."""
    t0 = time.monotonic()
    timing = {}
    req = load_request(req_id)
    family = req["family"]
    logical = Path("families", family, "logical.osc")
    template = Path("families", family, "template.xosc")
    name, sc = scenario_of(logical)
    base = parse_base(base_text)
    bad = cover_policy(base, sc)
    base_g = grid(base)
    g = base_g if bad else grid(sc)
    cls, diff = classify_models(base, sc)
    cells, filters, filter_labels = [], {}, {}
    if not bad:
        cells, bad, filters, filter_labels = requested_cells(req, sc, g)
    first = history[0] if history else None
    if first and first["requested_cells_sha256"] != sha256_json(req["requested_cells"]):
        bad.append("requested_cells が初回試行から変更されています")
    if req["kind"] == "fill_coverage" and cls != "in_range":
        bad.append("kind: fill_coverage では論理空間 (logical.osc) を変更できません")

    approved = approved_concretes(family, req_id, sc)
    before_cur = {c["label"]: c["hits"] for c in table(g, approved, sc)["cells"]}
    wanted = [(cell, g["target"] - before_cur[label]) for cell, label in cells if before_cur[label] < g["target"]]
    concretes, stats = ([], []) if bad else concretize(
        sc, g, wanted, req_id, req_id, name, f"../../../families/{family}/logical.osc", filters)
    bad += [f"要求セル {s['label']} は DSL 制約の下で到達不能（必要 {s['wanted']} 件中 {s['generated']} 件のみ生成）"
            for s in stats if not s["reachable"]]
    timing["concretize"] = time.monotonic() - t0

    results, trajs, _ = gate(template, sc, concretes, [quantised(sc, a["values"]) for a in approved]) \
        if concretes and not bad else ([], {}, {})
    timing["gate"] = time.monotonic() - t0 - sum(timing.values())
    by_id = {r["id"]: r for r in results}
    valid = [c for c in concretes if by_id.get(c["id"], {}).get("valid")]
    rejected = [c for c in concretes if c["id"] in by_id and not by_id[c["id"]]["valid"]]
    exit_code = 2 if bad else (1 if rejected else 0)

    reg, sut_results, sut_rows = None, {}, {}
    if exit_code == 0 and valid:
        rc = req["regression_check"]
        sut_results, sut_rows = measure(template, sc, valid, [rc["baseline"], rc["candidate"]], by_id)
        reg = regress(cells, valid, by_id, sut_results, rc["baseline"], rc["candidate"])
    timing["sut"] = time.monotonic() - t0 - sum(timing.values())

    cov_before = table(g, approved, base)   # base concretes re-binned into the head cells
    cov_after = table(g, approved + valid, sc)
    approved_space = None
    added = [c for c in sc["constraints"] if c["src"] not in {b["src"] for b in base["constraints"]}]
    if not bad:
        approved_space = {"existing_outside": {"total": len(approved),
                                               "ids": [a["id"] for a in approved if violations(sc, a["values"])]},
                          "cleanup": cleanup(base, base_g, added, cells, template, req_id) if added else None}
    timing["cleanup"] = time.monotonic() - t0 - sum(timing.values())

    # --- write outputs ---
    concrete_dir, ev_dir = out_dir / "concrete", out_dir / "evidence"
    shutil.rmtree(concrete_dir, ignore_errors=True)
    ev_dir.mkdir(parents=True, exist_ok=True)
    for p in ev_dir.iterdir():
        if p.name != "rejected_example.svg" or rejected:
            p.unlink()
    outputs = {"class": sha256_json({"class": cls, "diff": diff})}
    if exit_code == 0:
        concrete_dir.mkdir(parents=True)
        for c in valid:
            (concrete_dir / f"{c['id']}.osc").write_text(c["text"], encoding="utf-8")
            outputs[f"concrete/{c['id']}.osc"] = sha256_bytes(c["text"].encode())
    gate_out = [{k: r.get(k) for k in ("id", "valid", "failed", "class")} for r in results]
    outputs.update(gate=sha256_json(gate_out), sut=sha256_json(sut_results), regression=sha256_json(reg),
                   coverage=sha256_json(cov_after), approved_space=sha256_json(approved_space))

    labels = [label for _, label in cells]
    (ev_dir / "coverage.svg").write_text(coverage_svg(cov_before, cov_after, labels), encoding="utf-8")
    if rejected:
        bad_one = next((c for c in rejected if any(f.startswith("F1:") for f in by_id[c["id"]]["failed"])), rejected[0])
        bad_rows = trajs.get(bad_one["id"]) or simulate(template, sc, bad_one["values"], None)
        geo = geometry(template)

        def clear_gap(rows):
            x = crossing(geo, rows)
            return x[2] if x else float("-inf")

        # clearest valid counterpart: this run's valid concrete with the largest bumper gap at the lane crossing;
        # if none is visibly ahead, the approved concrete with the smallest initial gap that is
        candidates = [(c["id"], trajs[c["id"]]) for c in valid]
        good = max(candidates, key=lambda x: (clear_gap(x[1]), x[0]), default=None)
        if good is None or clear_gap(good[1]) < CLEAR_GAP_M:
            for a in sorted(approved, key=lambda a: (a["values"]["initial_gap"], a["id"])):
                rows = simulate(template, sc, a["values"], None)
                if clear_gap(rows) >= CLEAR_GAP_M:
                    good = (a["id"], rows)
                    break
        (ev_dir / "rejected_example.svg").write_text(
            rejected_svg(geo, (bad_one["id"], bad_rows), good), encoding="utf-8")
    if reg and reg["cells"] and any(r["n"] for r in reg["cells"]):
        cand = reg["candidate"]
        req_ids = [i for r in reg["cells"] for i in r["concretes"]]

        def badness(i):  # worst = candidate FAIL where the baseline passes, then smallest candidate gap
            m, b = sut_results[cand][i], sut_results[reg["baseline"]][i]
            new_fail = m["verdict"] == "FAIL" and b["verdict"] != "FAIL"
            return (not new_fail, m["min_gap_m"] if m["min_gap_m"] is not None else -1.0, i)

        worst = min(req_ids, key=badness)
        cs = next(c for c in valid if c["id"] == worst)["values"]["cut_in_start"]
        (ev_dir / "regression.svg").write_text(regression_svg(
            geometry(template), worst, by_id[worst]["class"], by_id[worst]["reference"]["collision"],
            reg["baseline"], sut_rows[reg["baseline"]][worst], cand, sut_rows[cand][worst], cs), encoding="utf-8")

    status = {0: "ok", 1: "gate_rejected", 2: "needs_human"}[exit_code]
    attempts = history + [{"attempt": attempt, "exit_code": exit_code, "status": status,
                           "logical_sha256": sha256_bytes(logical.read_bytes()),
                           "requested_cells_sha256": sha256_json(req["requested_cells"])}]
    per_cell = []
    for s in stats:
        ids = [c["id"] for c in concretes if c["cell"] == s["cell"]]
        span = reachable_span(sc, g, s["cell"], req_id, filters)
        per_cell.append({**{k: s[k] for k in ("label", "wanted", "generated", "excluded_by_constraint")},
                         "rejected": sum(1 for i in ids if not by_id.get(i, {"valid": True})["valid"]),
                         "valid": sum(1 for i in ids if by_id.get(i, {}).get("valid")),
                         "reachable_span": {d["name"]: _span_text(s["cell"][d["name"]], span[d["name"]], d["unit"])
                                            for d in g["dims"]}})
    report = {
        "id": req_id, "issue": req["issue"], "family": family, "kind": req["kind"], "summary": req["summary"],
        "class": cls, "diff": diff, "exit_code": exit_code, "status": status,
        "attempt": attempt, "max_attempts": MAX_ATTEMPTS, "attempts": attempts,
        "policy_violations": bad, "filters": filter_labels,
        "counts": {"generated": len(concretes), "excluded_by_constraint": sum(s["excluded_by_constraint"] for s in stats),
                   "discarded_pre_sim": len(results) - len(trajs), "simulated": len(trajs),
                   "rejected": len(rejected), "valid": len(valid)},
        "cells": per_cell,
        "rejected": [{"id": c["id"], "cell": c["cell_label"], "params": c["display"], "failed": by_id[c["id"]]["failed"],
                      "details": [f"{x['id']}: {x['detail']}" for x in by_id[c["id"]]["checks"] if not x["pass"]]}
                     for c in rejected],
        "concretes": [{"id": c["id"], "cell": c["cell_label"], "params": c["display"], "derived": c["derived"],
                       "class": by_id[c["id"]]["class"],
                       "r157": {k: x["detail"] + (" ✓" if x["ok"] else " ✗") for k, x in by_id[c["id"]]["r157"].items()},
                       "reference": by_id[c["id"]]["reference"]} for c in valid],
        "sut": sut_results, "regression": reg, "verdict": reg["verdict"] if reg else None,
        "coverage": {"before": cov_before["cells"], "after": cov_after["cells"], "requested": labels},
        "approved_space": approved_space,
        "evidence": ["manifest.json"] + sorted(p.name for p in ev_dir.glob("*.svg")),
    }
    write_json(out_dir / "report.json", report)
    (out_dir / "report.md").write_text(markdown(report), encoding="utf-8")
    timing["total"] = time.monotonic() - t0
    inputs = [str(p) for p in [logical, template, Path("requests", req_id, "request.yaml"),
                               *sorted(Path("sut").glob("*.yaml")), *sorted(Path("resources").rglob("*.x*"))]]
    inputs += [a["path"] for a in approved]
    man = manifest(req_id, seed_of(req_id), inputs, outputs, list(ev_dir.glob("*.svg")), esmini_version())
    man["timing_s"] = {k: round(v, 2) for k, v in timing.items()}
    write_json(ev_dir / "manifest.json", man)
    return report, man, cov_after, attempts


def cleanup(base, base_g, added, cells, template, req_id):
    """How many approved-space cells the added constraints clean up (they pre-exclude gate discards)."""
    labels = {label for _, label in cells}
    todo = [(c, CLEANUP_SAMPLES_PER_CELL) for c in base_g["cells"] if cell_label(base_g, c) not in labels]
    sample, _ = concretize(base, base_g, todo, f"{req_id}/approved-space", "probe", "probe", "-", {})
    results, _, _ = gate(template, base, sample, [], classify=False)
    cleaned, tally = set(), {"invalid": 0, "invalid_excluded": 0, "valid": 0, "valid_excluded": 0}
    for c, r in zip(sample, results):
        excluded = not all(holds(k, c["values"]) for k in added)
        kind = "valid" if r["valid"] else "invalid"
        tally[kind] += 1
        tally[f"{kind}_excluded"] += excluded
        if excluded and not r["valid"]:
            cleaned.add(c["cell_label"])
    return {"cells": len(todo), "cells_cleaned": len(cleaned), "sampled": len(sample), **tally}


# --- commands -------------------------------------------------------------------------------
def cmd_classify(req_id, base_file):
    req = load_request(req_id)
    family = req["family"]
    base, sc = parse_base(base_logical(family, base_file)), scenario_of(Path("families", family, "logical.osc"))[1]
    cls, diff = classify_models(base, sc)
    bad = cover_policy(base, sc)
    path = Path("requests", req_id, "report.json")
    report = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"id": req_id, "family": family}
    report.update({"class": cls, "diff": diff, "policy_violations": bad})
    if bad:
        report.update({"status": "needs_human", "exit_code": 2})
    elif "attempt" not in report:  # no run yet: drop a status left by an earlier failing classify
        report.pop("status", None)
        report.pop("exit_code", None)
    write_json(path, report)
    print(json.dumps({"class": cls, "diff": diff, "policy_violations": bad}, ensure_ascii=False))
    return 2 if bad else 0


def cmd_run(req_id, base_file):
    req_dir = Path("requests", req_id)
    att_path = req_dir / "attempts.json"
    history = json.loads(att_path.read_text(encoding="utf-8")) if att_path.exists() else []
    if len(history) >= MAX_ATTEMPTS:
        print(json.dumps({"id": req_id, "status": "needs_human", "exit_code": 2,
                          "reason": f"試行上限 {MAX_ATTEMPTS} 回に達しました。人間の判断を仰いでください。"},
                         ensure_ascii=False))
        return 2
    req = load_request(req_id)
    report, man, cov_after, attempts = execute(req_id, base_logical(req["family"], base_file), req_dir,
                                               len(history) + 1, history)
    write_json(att_path, attempts)
    if report["exit_code"] == 0:
        write_json(Path("families", req["family"], "coverage.json"), {"family": req["family"], **cov_after})
    print(json.dumps({"id": req_id, "status": report["status"], "exit_code": report["exit_code"],
                      "class": report["class"], "counts": report["counts"], "verdict": report["verdict"],
                      "policy_violations": report["policy_violations"], "report": str(req_dir / "report.md"),
                      "timing_s": man["timing_s"]}, ensure_ascii=False))
    return report["exit_code"]


def verify_one(req_id, base_file):
    req_dir = Path("requests", req_id)
    committed = json.loads((req_dir / "evidence" / "manifest.json").read_text(encoding="utf-8"))
    req = load_request(req_id)
    problems = []
    for rel, h in committed["outputs"].items():
        if rel.startswith("concrete/") and sha256_bytes((req_dir / rel).read_bytes()) != h:
            problems.append(f"{rel}: コミット内容が manifest と不一致")
    committed_concretes = {f"concrete/{p.name}" for p in (req_dir / "concrete").glob("*.osc")}
    if committed_concretes != {k for k in committed["outputs"] if k.startswith("concrete/")}:
        problems.append("concrete/ のファイル集合が manifest と不一致")
    cov_path = Path("families", req["family"], "coverage.json")
    cov = json.loads(cov_path.read_text(encoding="utf-8")) if cov_path.exists() else {}
    cov.pop("family", None)
    if sha256_json(cov) != committed["outputs"].get("coverage"):
        problems.append(f"{cov_path}: manifest の coverage と不一致")
    with tempfile.TemporaryDirectory(prefix="verify-") as tmp:
        history = json.loads((req_dir / "attempts.json").read_text(encoding="utf-8"))
        report, man, _, _ = execute(req_id, base_logical(req["family"], base_file), Path(tmp), len(history),
                                    history[:-1])
    if report["exit_code"] != 0:
        problems.append(f"再実行が exit {report['exit_code']} ({report['status']}): {report['policy_violations'] or report['counts']}")
    for k in sorted(set(man["outputs"]) | set(committed["outputs"])):
        if man["outputs"].get(k) != committed["outputs"].get(k):
            problems.append(f"出力ハッシュ不一致: {k}")
    print(json.dumps({"id": req_id, "ok": not problems, "problems": problems,
                      "verdict": report["verdict"], "class": report["class"]}, ensure_ascii=False))
    return 0 if not problems else 1


def changed_requests():
    ref = os.environ.get("FACTORY_BASE_REF", "origin/main")

    def git(*args):
        return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout.split()

    paths = git("diff", "--name-only", f"{ref}...HEAD") + git("ls-files", "--others", "--exclude-standard")
    reqs = sorted({p.split("/")[1] for p in paths if p.startswith("requests/") and p.count("/") >= 2})
    families = sorted(p for p in paths if p.startswith("families/"))
    return reqs, families


def cmd_verify(req_id, all_changed, base_file):
    if not all_changed:
        return verify_one(req_id, base_file)
    reqs, families = changed_requests()
    if families and not reqs:
        print(json.dumps({"ok": False, "problems": [f"requests/ を伴わない families/ の変更: {families}"]},
                         ensure_ascii=False))
        return 1
    codes = [verify_one(r, base_file) for r in reqs]
    return max(codes, default=0)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m factory")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("classify", "run", "verify"):
        p = sub.add_parser(name)
        p.add_argument("req", nargs="?" if name == "verify" else None)
        p.add_argument("--base", help="approved logical.osc file (default: git show $FACTORY_BASE_REF)")
        if name == "verify":
            p.add_argument("--all-changed", action="store_true")
    p = sub.add_parser("publish")
    p.add_argument("req")
    p.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    if args.cmd == "verify" and not (args.req or args.all_changed):
        ap.error("verify needs REQ-n or --all-changed")
    try:
        if args.cmd == "classify":
            return cmd_classify(args.req, args.base)
        if args.cmd == "run":
            return cmd_run(args.req, args.base)
        if args.cmd == "verify":
            return cmd_verify(args.req, args.all_changed, args.base)
        from .publish import publish
        return publish(args.req, args.dry_run)
    except (InputError, ProfileError, miniyaml.YamlError) as e:
        print(json.dumps({"status": "input_error", "exit_code": 3, "error": str(e)}, ensure_ascii=False))
        return 3


if __name__ == "__main__":
    sys.exit(main())
