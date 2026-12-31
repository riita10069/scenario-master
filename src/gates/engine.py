"""Gate engine: one scenario request end to end.

policy -> L0 (profile + ANTLR) -> L1 (grounding, intervals, pre-sim F-checks) -> L2 (xosc_esmini + XSD) ->
L3 (passive-Ego run, intent checks) -> L4 (counterfactual run) -> L5 (birdseye visual audit) -> L6 (library)
-> R157 classes (reference driver) -> SUT runs -> regression -> coverage -> evidence -> report.

Every simulation goes through the esmini_mcp stdio server (src.mcp_clients). `execute` is pure with respect
to the library when `write_library` is False (used by verify, which re-executes into a scratch directory).
Exit codes: src/common/exits.py.
"""
import json
import os
import shutil
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from src.adapters.base import get_adapter
from src.adapters.ir import ScenarioIR, build_ir, ir_to_json, vehicle_geometry, with_controller
from src.adapters.xsd import l2_rows
from src.common import exits
from src.common.hashing import sha256_bytes, sha256_json
from src.common.paths import ROOT, concrete_dir, family_name, logical_path, manifest_path, rel
from src.common.yamlio import gate, load
from src.coverage import engine as cov
from src.gates import l3_intent, l5_visual, policy
from src.gates.classes import REFERENCE_SUT, classify, r157_conditions
from src.gates.l4_counterfactual import l4_row
from src.gates.l6_library import coverage_rows, duplicate_rows, manifest_rows
from src.gates.regression import regress
from src.gates.sut_eval import load_sut, verdict
from src.grounding.ground import GroundingError, ground
from src.grounding.l1 import kinematics, l1_concrete, l1_space, quantised
from src.grounding.sampling import BASELINE, concrete_id, concretize, seed_of
from src.grounding.xodr import load as load_xodr
from src.mcp_clients import get_client
from src.mcp_clients.base import SimulatorClient
from src.mcp_servers.esmini_mcp.kpis import load_trajectory
from src.parser.l0 import run_l0
from src.parser.profile import load_logical

GATES_FILE = "profile/gates.yaml"
ADAPTER = "xosc_esmini"
SIMULATOR = "esmini"
RUNS_DIR = ".cache/runs"
STAGING_DIR = ".cache/staging"
PASSIVE, COUNTERFACTUAL = "passive", "counterfactual"
LEVELS = ("L0", "L1", "L2", "L3", "L4", "L5", "L6")
STATUS = {exits.OK: "ok", exits.GATE_REJECTED: "gate_rejected", exits.NEEDS_HUMAN: "needs_human",
          exits.DISAGREEMENT: "disagreement"}
LIBRARY_INPUTS = ("profile/gates.yaml", "sut/registry.yaml", "taxonomy/odd.yaml", "taxonomy/tags.yaml",
                  "safety_case/cases.yaml")


def load_gates() -> dict:
    return load(ROOT / GATES_FILE)


def generator_key(req: dict) -> str:
    """Sampling key: the family baseline for new_family, else the request id (seed and concrete ids)."""
    return BASELINE if req["kind"] == "new_family" else req["id"]


def own_prefix(family: str, key: str) -> str:
    """Id prefix of every concrete one generator key produces (e.g. `cut_in_lht-REQ-9-c`)."""
    return concrete_id(family, key, 0)[:-3]


@dataclass
class Run:
    """Per-request context shared by the stages."""
    req: dict
    gates: dict
    sc: dict
    g: dict
    out: Path
    runs: Path
    client: SimulatorClient
    testcase: str
    xodr: str = ""
    grounding: Any = None
    net: Any = None
    geo: dict = field(default_factory=vehicle_geometry)
    esmini_version: str = "unknown"
    timing: dict = field(default_factory=dict)
    _t0: float = field(default_factory=time.monotonic)

    def lap(self, stage: str) -> None:
        now = time.monotonic()
        self.timing[stage] = round(now - self._t0, 2)
        self._t0 = now


def _parallel(fn: Callable, items: list) -> list:
    with ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as ex:
        return list(ex.map(fn, items))


def _write_json(path: Path, obj: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _sorted_rows(rows: list[dict]) -> list[dict]:
    return sorted(rows, key=lambda r: (r["concrete_id"] or "", r["check"]))


# --- simulation through esmini_mcp -------------------------------------------------------------------
def _ir(r: Run, c: dict, sut: str | None) -> ScenarioIR:
    ir = build_ir(r.sc, c["values"], r.grounding.as_dict(), None, family=r.req["family"], concrete_id=c["id"],
                  seed=c["seed"])
    return ir if sut is None else with_controller(ir, sut)


def _simulate(r: Run, cid: str, variant: str, xosc: bytes | None = None, ir_json: Path | None = None) -> dict:
    """Run one variant (xosc bytes, or the counterfactual of ir_json) and extract its KPIs."""
    out = r.runs / cid / variant
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    if ir_json is not None:
        res = r.client.run_counterfactual(rel(ir_json), rel(out))
    else:
        src = out / "input.xosc"
        src.write_bytes(xosc)
        res = r.client.run_scenario(rel(src), rel(out))
    if not res["ok"]:
        return {"ok": False, "detail": res["stdout_tail"]}
    r.esmini_version = res["esmini_version"]
    kpis = r.client.extract_kpis(res["trajectory_csv"], r.testcase, r.xodr)
    _write_json(r.out / "kpis" / f"{cid}.{variant}.json", kpis)
    return {"ok": True, "csv": res["trajectory_csv"], "kpis": kpis}


def _validity_run(r: Run, c: dict) -> dict:
    """Passive run + L3; counterfactual run + L4 for L3-valid concretes."""
    passive = _simulate(r, c["id"], PASSIVE, xosc=c["xosc"])
    if not passive["ok"]:
        row = {"level": "L3", "check": "F11:simulator_run", "concrete_id": c["id"], "passed": False,
               "verdict": "discard", "detail": f"esmini 実行失敗: {passive['detail']}",
               "source": "R157 Annex 5 §1.1 Correctness"}
        return {"l3": [row], "l4": [], "passive": None, "booleans": None}
    rows = load_trajectory(ROOT / passive["csv"])
    l3 = l3_intent.l3_rows(c["id"], rows, passive["kpis"], r.net, r.gates)
    out = {"l3": l3, "l4": [], "passive": passive,
           "booleans": l3_intent.booleans(rows, passive["kpis"], r.net, r.geo)}
    if all(x["passed"] for x in l3):
        cf = _simulate(r, c["id"], COUNTERFACTUAL, ir_json=c["ir_json"])
        out["l4"] = [l4_row(c["id"], cf["kpis"], r.gates) if cf["ok"] else
                     {"level": "L4", "check": "counterfactual:no_lane_change", "concrete_id": c["id"], "passed": False,
                      "verdict": "discard", "detail": f"esmini 実行失敗: {cf['detail']}",
                      "source": r.gates["l4"]["min_ttc_without_cut_in_s"]["source"]}]
    return out


def _sut_run(r: Run, c: dict, sut: str) -> dict:
    res = _simulate(r, c["id"], sut, xosc=get_adapter(ADAPTER).emit(_ir(r, c, sut)))
    if not res["ok"]:
        raise RuntimeError(f"{c['id']} の {sut} 実行に失敗しました: {res['detail']}")
    return res["kpis"]


# --- the pipeline ------------------------------------------------------------------------------------
def execute(req_id: str, *, base_text: str | None, protected: list[str], history: list[dict], out: Path,
            write_library: bool, l5_factory: l5_visual.ClientFactory | None,
            approved_ids: set[str] | None = None) -> dict:
    """Run every stage into `out` (the evidence directory of the request) and return report.json.

    base_text: the approved logical file (None = new family); protected: gates.yaml/testcase paths changed by
    the request; history: earlier attempts; approved_ids: restrict the approved library (verify).
    """
    gates = load_gates()
    req = policy.load_request(req_id)
    family = req["family"]
    manifest = load(manifest_path(family))
    _, sc = load_logical(rel(logical_path(family)))  # repo-relative: `where` texts end up in hashed rows
    base = policy.parse_text(base_text, family) if base_text is not None else sc
    for sub in ("gates", "kpis", "birdseye", "l5"):
        shutil.rmtree(out / sub, ignore_errors=True)
    runs = ROOT / RUNS_DIR / req_id
    shutil.rmtree(runs, ignore_errors=True)
    with get_client(SIMULATOR) as client:
        r = Run(req=req, gates=gates, sc=sc, g={}, out=out, runs=runs, client=client,
                testcase=manifest["tests"][0])
        report = _pipeline(r, base, manifest, protected, history, write_library, l5_factory, approved_ids)
    return report


def _pipeline(r: Run, base: dict, manifest: dict, protected: list[str], history: list[dict], write_library: bool,
              l5_factory: l5_visual.ClientFactory | None, approved_ids: set[str] | None) -> dict:
    req, gates, sc, family = r.req, r.gates, r.sc, r.req["family"]
    key = generator_key(req)
    rows: dict[str, list[dict]] = {lv: [] for lv in LEVELS}

    # policy and classification
    bad = policy.cover_policy(base, sc)
    r.g = cov.grid(base if bad else sc)
    cls, diff = policy.classify_models(base, sc)
    bad += policy.narrowing(base, sc)
    if req["kind"] in policy.FROZEN_LOGICAL_KINDS and cls != "in_range":
        bad.append(f"kind: {req['kind']} では論理シナリオを変更できません")
    bad += [f"{p} は安全チームの管理対象で、要求からは変更できません" for p in protected]
    if history and history[0]["requested_cells_sha256"] != sha256_json(req["requested_cells"]):
        bad.append("requested_cells が初回試行から変更されています")
    cells, more, filters, filter_labels = policy.requested_cells(req, sc, r.g, cov.cell_label)
    bad += more

    # L0 on the logical and testcase files
    rows["L0"] += run_l0([Path(rel(logical_path(family))), *(Path(t) for t in manifest["tests"])])
    space_ok = all(x["verdict"] != "fail" for x in rows["L0"])

    # L1 space level
    try:
        r.grounding = ground(sc, ROOT / manifest["map_requirements"]["map"], gates)
        r.xodr = r.grounding.xodr_path
        r.net = load_xodr(ROOT / r.xodr)
        space = l1_space(sc, r.g, r.grounding, gates, cells=[c for c, _ in cells], filters=filters)
    except GroundingError as e:
        space = [{"level": "L1", "check": "grounding", "concrete_id": None, "passed": False, "verdict": "fail",
                  "detail": str(e), "source": "profile/PROFILE.md (grounding)"}]
    rows["L1"] += space
    bad += [f"要求セルが DSL 制約の下で到達不能: {x['detail']}" for x in space
            if x["check"].startswith("cell_reachable:") and not x["passed"]]
    space_ok = space_ok and all(x["passed"] for x in space if not x["check"].startswith("cell_reachable:"))
    r.lap("policy_l0_l1space")

    # approved library and wanted counts
    prefix = own_prefix(family, key)
    approved = cov.committed_concretes(family, sc, exclude_prefix=prefix, only=approved_ids)
    inside = [a for a in approved if a["inside"]]
    hits_now = {c["label"]: c["hits"] for c in cov.table(r.g, inside, sc)["cells"]}
    holes = {cov.cell_label(r.g, {**h["cell"]}): h["n"] for h in (manifest.get("baseline") or {}).get("holes", [])} \
        if req["kind"] == "new_family" else {}
    wanted = [] if req["kind"] == "refresh" else [
        (cell, min(r.g["target"], holes.get(label, r.g["target"])) - hits_now[label])
        for cell, label in cells if hits_now[label] < min(r.g["target"], holes.get(label, r.g["target"]))]

    baseline = req["kind"] == "new_family"
    factor = gate(gates, "policy.baseline_oversample") if baseline else 1
    concretes, stats = ([], []) if bad or not space_ok else concretize(
        sc, r.g, [(cell, n * factor) for cell, n in wanted], family, key, filters, gates)
    quota = {cov.cell_label(r.g, cell): n for cell, n in wanted}
    for s in stats:
        s["wanted"], s["reachable"] = quota[s["label"]], s["generated"] >= quota[s["label"]]
    bad += [f"要求セル {s['label']} は DSL 制約の下で到達不能（必要 {s['wanted']} 件中 {s['generated']} 件のみ生成）"
            for s in stats if not s["reachable"]]
    if bad:
        concretes = []
    for c in concretes:
        c["seed"] = seed_of(family, key)
    paths = _stage(req["id"], family, concretes)
    r.lap("concretize")

    # L0 / L1 / L2 per concrete
    if concretes:
        rows["L0"] += [x for x in run_l0([Path(rel(p)) for p in paths.values()]) if x["concrete_id"] in paths]
    failed = _failed(rows["L0"])
    live = [c for c in concretes if c["id"] not in failed]
    known = {quantised(sc, a["values"], gates) for a in approved}
    rows["L1"] += l1_concrete(sc, r.grounding, r.geo, live, known, gates) if live else []
    failed = _failed(rows["L0"] + rows["L1"])
    live = [c for c in concretes if c["id"] not in failed]
    adapter = get_adapter(ADAPTER)
    for c in live:
        ir = _ir(r, c, None)
        c["xosc"] = adapter.emit(ir)
        c["ir_json"] = r.runs / c["id"] / "ir.json"
        c["ir_json"].parent.mkdir(parents=True, exist_ok=True)
        c["ir_json"].write_bytes(ir_to_json(ir))
        rows["L2"] += l2_rows(c["id"], c["xosc"], adapter)
    failed = _failed(rows["L0"] + rows["L1"] + rows["L2"])
    sim = [c for c in concretes if c["id"] not in failed]
    r.lap("l0_l1_l2")

    # L3 / L4
    results = dict(zip([c["id"] for c in sim], _parallel(lambda c: _validity_run(r, c), sim)))
    for res in results.values():
        rows["L3"] += res["l3"]
        rows["L4"] += res["l4"]
    failed = _failed([x for lv in ("L0", "L1", "L2", "L3", "L4") for x in rows[lv]])
    valid = [c for c in concretes if c["id"] not in failed]
    rejected = [c for c in concretes if c["id"] in failed]
    surplus: list[dict] = []
    if baseline:  # keep the first `quota` gate-valid concretes per cell (id order); discards are topped up
        kept: dict[str, int] = {}
        for c in sorted(valid, key=lambda c: c["id"]):
            kept[c["cell_label"]] = kept.get(c["cell_label"], 0) + 1
            if kept[c["cell_label"]] > quota[c["cell_label"]]:
                surplus.append(c)
        valid = [c for c in valid if c not in surplus]
    short = [f"{label}: 有効 {sum(c['cell_label'] == label for c in valid)}/{n} 件" for label, n in quota.items()
             if sum(c["cell_label"] == label for c in valid) < n]
    blocking = short if baseline else [c["id"] for c in rejected]
    r.lap("l3_l4")

    # L5
    l5 = _l5(r, concretes, results, l5_factory, write_library)
    rows["L5"] += l5.pop("rows")
    r.lap("l5")

    # classes, SUT, regression (only when every gate passed)
    clean = not bad and space_ok and not blocking and not l5["disagreements"]
    rc = req["regression_check"]
    requested = [c for c, _ in cells]
    refreshed = [a | {"cell": cov.cell_of(r.g, a["values"]), "seed": seed_of(family, generator_of(family, a["id"]))}
                 for a in inside if cov.cell_of(r.g, a["values"]) in requested] if req["kind"] == "refresh" else []
    eval_set = valid + refreshed
    classes, r157, reference, sut_kpis, reg = {}, {}, {}, {}, None
    if clean and eval_set:
        suts = [REFERENCE_SUT, rc["baseline"], rc["candidate"]]
        for s in suts:
            load_sut(s)
        jobs = [(c, s) for s in suts for c in eval_set]
        kp = _parallel(lambda j: _sut_run(r, j[0], j[1]), jobs)
        by = {(c["id"], s): k for (c, s), k in zip(jobs, kp)}
        for c in eval_set:
            kin = kinematics(sc, c["values"], r.grounding, r.geo, gates)
            r157[c["id"]] = r157_conditions(c["values"], kin, gates)
            reference[c["id"]] = by[(c["id"], REFERENCE_SUT)]
            classes[c["id"]] = classify(r157[c["id"]], reference[c["id"]])
        for s in (rc["baseline"], rc["candidate"]):
            sut_kpis[s] = {c["id"]: {**by[(c["id"], s)],
                                     "verdict": verdict(classes[c["id"]], by[(c["id"], s)], reference[c["id"]], gates)}
                           for c in eval_set}
        reg = regress(cells, eval_set, classes, sut_kpis, rc["baseline"], rc["candidate"], gates)
    r.lap("sut_regression")

    # L6 and coverage
    library = inside + valid
    keys = {c["id"]: quantised(sc, c["values"], gates) for c in library}
    rows["L6"] += manifest_rows(family, manifest, gates, policy.case_ids())
    rows["L6"] += duplicate_rows(sc, library, {c["id"] for c in valid}, keys, gates)
    before_tab = cov.table(r.g, approved, base)
    after_tab = cov.table(r.g, library, sc)
    cov_rows = coverage_rows(before_tab["cells"], after_tab["cells"], cls == "out_of_range")
    rows["L6"] += cov_rows
    bad += [x["detail"] for x in cov_rows if not x["passed"]]
    known_classes = {i: k for ev in cov.evaluations(family) for i, k in ev["concretes"].items()} | classes
    exposure, weights = manifest["exposure"], gate(gates, "coverage.class_weights")
    w_before = cov.weighted(before_tab["cells"], exposure, known_classes, weights)
    w_after = cov.weighted(after_tab["cells"], exposure, known_classes, weights)
    l6_failed = [x for x in rows["L6"] if not x["passed"] and not x["check"].startswith("coverage_drop:")]
    r.lap("l6_coverage")

    # exit code
    if bad:
        code = exits.NEEDS_HUMAN
    elif l5["disagreements"]:
        code = exits.DISAGREEMENT
    elif blocking or not space_ok or l6_failed:
        code = exits.GATE_REJECTED
    else:
        code = exits.OK
    kept_ids = sorted(c["id"] for c in valid) if code == exits.OK else []
    if write_library:
        _publish(family, prefix, concretes, kept_ids)

    # evidence files
    for lv in LEVELS:
        _write_json(r.out / "gates" / f"{lv}.json", _sorted_rows(rows[lv]))
    attempt = len(history) + 1
    attempts = history + [{"attempt": attempt, "exit_code": int(code), "status": STATUS[code],
                           "logical_sha256": sha256_bytes(logical_path(family).read_bytes()),
                           "requested_cells_sha256": sha256_json(req["requested_cells"])}]
    by_id = {c["id"]: c for c in concretes}
    per_cell = []
    for s in stats:
        ids = [c["id"] for c in concretes if c["cell"] == s["cell"]]
        per_cell.append({**{k: s[k] for k in ("label", "wanted", "generated", "excluded_by_constraint")},
                         "rejected": sum(i in failed for i in ids), "valid": sum(i in kept_ids for i in ids)})
    gate_rows = [x for lv in LEVELS for x in rows[lv]]
    report = {
        "id": req["id"], "issue": req["issue"], "family": family, "kind": req["kind"], "summary": req["summary"],
        "source_type": req["source_type"], "safety_case": req["safety_case"],
        "class": cls, "diff": diff, "exit_code": int(code), "status": STATUS[code],
        "attempt": attempt, "max_attempts": gate(gates, "policy.max_attempts"), "attempts": attempts,
        "policy_violations": bad, "filters": filter_labels,
        "counts": {"generated": len(concretes), "excluded_by_constraint": sum(s["excluded_by_constraint"] for s in stats),
                   "discarded_pre_sim": len(concretes) - len(sim), "simulated": len(sim),
                   "rejected": len(rejected), "surplus_dropped": len(surplus), "valid": len(valid)},
        "shortfall": short if baseline else [],
        "cells": per_cell,
        "levels": _level_summary(rows, l5),
        "gate_failures": _sorted_rows([x for x in gate_rows if x["verdict"] not in ("pass", "reachable", "always", "maybe")]),
        "rejected": [{"id": c["id"], "cell": c["cell_label"], "params": c["display"],
                      "failed": sorted({x["check"] for x in gate_rows if x["concrete_id"] == c["id"] and not x["passed"]}),
                      "details": [f"{x['check']}: {x['detail']}" for x in _sorted_rows(gate_rows)
                                  if x["concrete_id"] == c["id"] and not x["passed"]]} for c in rejected],
        "concretes": [{"id": c["id"], "cell": cov.cell_label(r.g, c["cell"]),
                       "params": by_id[c["id"]]["display"] if c["id"] in by_id else {},
                       "derived": by_id[c["id"]]["derived"] if c["id"] in by_id else {}, "class": classes[c["id"]],
                       "r157": {k: x["detail"] + (" ✓" if x["ok"] else " ✗") for k, x in r157[c["id"]].items()},
                       "reference": reference[c["id"]]} for c in eval_set if c["id"] in classes],
        "sut": sut_kpis, "regression": reg, "verdict": reg["verdict"] if reg else None,
        "coverage": {"before": before_tab["cells"], "after": after_tab["cells"], "requested": [lb for _, lb in cells],
                     "weighted_before": w_before["weighted"], "weighted_after": w_after["weighted"],
                     "summary_after": w_after},
        "l5": l5,
        "approved": sorted(a["id"] for a in approved),
        "generated_ids": kept_ids,
    }
    return {"report": report, "timing": r.timing, "esmini_version": r.esmini_version,
            "concretes": {c["id"]: c["text"] for c in concretes}}


def _failed(rows: list[dict]) -> set[str]:
    return {x["concrete_id"] for x in rows if x["concrete_id"] and not x["passed"] and x["verdict"] != "limitation"}


def _stage(req_id: str, family: str, concretes: list[dict]) -> dict[str, Path]:
    """Write the generated concretes next to a copy of the logical file under .cache/staging/<req>/<family>/
    (same relative import as in the library), so run and verify judge identical files at identical paths."""
    d = ROOT / STAGING_DIR / req_id / family_name(family)
    shutil.rmtree(d, ignore_errors=True)
    (d / "concrete").mkdir(parents=True)
    shutil.copyfile(logical_path(family), d / logical_path(family).name)
    for c in concretes:
        (d / "concrete" / f"{c['id']}.osc").write_text(c["text"], encoding="utf-8")
    return {c["id"]: d / "concrete" / f"{c['id']}.osc" for c in concretes}


def _publish(family: str, prefix: str, concretes: list[dict], kept_ids: list[str]) -> None:
    """Replace the request's concretes in the library by the kept (gate-valid) ones."""
    d = concrete_dir(family)
    for p in d.glob(f"{prefix}*.osc"):
        p.unlink()
    d.mkdir(parents=True, exist_ok=True)
    for c in concretes:
        if c["id"] in kept_ids:
            (d / f"{c['id']}.osc").write_text(c["text"], encoding="utf-8")


def _l5(r: Run, concretes: list[dict], results: dict,
        factory: l5_visual.ClientFactory | None, write_library: bool) -> dict:
    cands = [{"id": c["id"], "cell_label": c["cell_label"], "l3_passed": all(x["passed"] for x in results[c["id"]]["l3"])}
             for c in concretes if c["id"] in results and results[c["id"]]["passive"]]
    selected = l5_visual.select(cands, gate(r.gates, "l5.sample"))
    items = []
    if write_library:  # verify does not re-render; it checks the committed L5 records instead
        by_id = {c["id"]: c for c in concretes}
        for cid in selected:
            png = r.out / "birdseye" / f"{cid}.png"
            png.parent.mkdir(parents=True, exist_ok=True)
            title = f"{cid} ({by_id[cid]['cell_label']})"
            r.client.render_birdseye(results[cid]["passive"]["csv"], r.xodr, rel(png), title)
            items.append({"id": cid, "png": png, "title": title, "l3": results[cid]["booleans"]})
        res = l5_visual.audit(items, r.gates, factory)
    else:
        res = {"status": "skipped:verify", "records": {}, "rows": []}
    for cid, rec in res["records"].items():
        _write_json(r.out / "l5" / f"{cid}.json", rec)
    rows = res["rows"] or [{"level": "L5", "check": "visual_audit", "concrete_id": None, "passed": True,
                            "verdict": res["status"], "detail": f"L5 未実行（{res['status']}）",
                            "source": r.gates["l5"]["model"]["source"]}]
    return {"status": res["status"], "selected": selected, "rows": rows,
            "booleans": {cid: results[cid]["booleans"] for cid in selected},
            "disagreements": sorted(cid for cid, rec in res["records"].items() if not rec["agree"])}


def _level_summary(rows: dict[str, list[dict]], l5: dict) -> list[dict]:
    out = []
    for lv in LEVELS:
        rs = rows[lv]
        fails = [x for x in rs if not x["passed"] and x["verdict"] != "limitation"]
        warns = [x for x in rs if x["verdict"] in ("warning", "limitation", "maybe")]
        if lv == "L5" and l5["status"] != "done":
            status, note = l5["status"], "L5 記録なし（out_of_range は CI で不合格）"
        else:
            status = "不合格あり" if fails else ("未実行" if not rs else "合格")
            note = ""
        out.append({"level": lv, "checked": len(rs), "failed": len(fails), "warnings": len(warns), "status": status,
                    "note": note})
    return out


# --- evidence ----------------------------------------------------------------------------------------
def write_evidence(req_id: str, result: dict, base_text: str | None) -> dict:
    """report.json/md, attempts.json, base_logical.osc and manifest.json; on exit 0 also the ledger record,
    the coverage snapshot and coverage/safety_case.md. Returns the manifest."""
    from src.coverage import safety_case, snapshot
    from src.evidence import bundle, ledger
    from src.gates.report import markdown

    report = result["report"]
    out = ROOT / "evidence" / "requests" / req_id
    family = report["family"]
    (out / "base_logical.osc").write_text(base_text if base_text is not None else
                                          logical_path(family).read_text(encoding="utf-8"), encoding="utf-8")
    _write_json(out / "attempts.json", report["attempts"])
    own = [concrete_dir(family) / f"{i}.osc" for i in report["generated_ids"]]
    report["evidence"] = sorted({*(rel(p) for p in bundle.request_outputs(req_id)), *(rel(p) for p in own),
                                 rel(out / "report.json"), rel(out / "report.md"), rel(out / "manifest.json")})
    _write_json(out / "report.json", report)
    (out / "report.md").write_text(markdown(report), encoding="utf-8")
    manifest = load(manifest_path(family))
    rc = report_sut_ids(report)
    inputs = [logical_path(family), manifest_path(family), ROOT / manifest["map_requirements"]["map"],
              *(ROOT / t for t in manifest["tests"]), *(ROOT / p for p in LIBRARY_INPUTS),
              *(ROOT / "sut" / f"{s}.yaml" for s in rc.values()),
              *(concrete_dir(family) / f"{i}.osc" for i in report["approved"]),
              *(p for p in (out / "request.yaml", out / "rationale.md") if p.exists())]
    meta = {"family": family, "kind": report["kind"], "class": report["class"], "exit_code": report["exit_code"],
            "seed": seed_of(family, generator_key({"kind": report["kind"], "id": req_id})),
            "esmini_version": result["esmini_version"], "adapter": ADAPTER,
            "osc_version": get_adapter(ADAPTER).osc_version, "sut": rc, "l5_status": report["l5"]["status"],
            "base_logical_sha256": sha256_bytes((out / "base_logical.osc").read_bytes())}
    man = bundle.build(req_id, meta, inputs, [*bundle.request_outputs(req_id), *own])
    bundle.write(req_id, man)
    if report["exit_code"] == exits.OK:
        ledger.append(req_id, family)
        snapshot.write(load_gates())
        safety_case.report(ROOT)
    return man


def report_sut_ids(report: dict) -> dict[str, str]:
    req = policy.load_request(report["id"])
    return {"reference": REFERENCE_SUT, **req["regression_check"]}


def generator_of(family: str, cid: str) -> str:
    """Inverse of sampling.concrete_id: the generator key (BASELINE or request id) of a concrete id."""
    rest = cid[len(family_name(family)) + 1:]
    return BASELINE if rest.startswith("b") and rest[1:].isdigit() else rest.rsplit("-c", 1)[0]
