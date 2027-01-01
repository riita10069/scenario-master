"""Factory stages of one scenario request. Deterministic code only where it is family-independent.

run       policy -> L0 (profile + ANTLR) -> L1 (map grounding, constraint reachability, duplicates) ->
          seeded concretize -> L2 (IR -> OpenSCENARIO XML 1.3 + XSD) -> esmini via MCP: passive Ego and the
          reference driver -> L3 (simulator health) -> birdseye PNG -> facts.json
          ... the AI runs/inspects and writes validity.yaml (is each concrete a meaningful test?) ...
evaluate  validity.yaml complete? enough meaningful concretes per requested cell? -> SUT baseline and
          candidate runs of the meaningful concretes -> birdseye PNGs -> sut_facts.json (freezes validity)
          ... the AI writes verdict.yaml (pass/fail per SUT, regression) ...
finalize  validity unchanged since evaluate, verdict.yaml complete -> L4 (library consistency) -> library,
          coverage, report.json

The factory never judges meaning or pass/fail; the AI does, with the facts produced here, and a human
approves the PR. Every simulation goes through the esmini_mcp stdio server (src.mcp_clients). The stages
write into `out` (the request's evidence directory, or a scratch directory for verify) and, with
`write_library`, into library/<family>/concrete/. Exit codes: src/common/exits.py.
"""
import json
import os
import shutil
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.adapters.base import get_adapter
from src.adapters.ir import ScenarioIR, build_ir, ir_to_json, with_controller
from src.adapters.xosc_esmini import load_sut
from src.adapters.xsd import l2_rows
from src.common import exits
from src.common.hashing import sha256_bytes, sha256_file, sha256_json
from src.common.paths import ROOT, concrete_dir, family_name, logical_path, manifest_path, rel
from src.common.yamlio import gate, load
from src.coverage import engine as cov
from src.gates import judgement, policy
from src.gates.library import coverage_rows, duplicate_rows as library_duplicates, manifest_rows
from src.grounding.ground import GroundingError, ground
from src.grounding.l1 import duplicate_rows, l1_space, quantised
from src.grounding.sampling import BASELINE, concrete_id, concretize, seed_of
from src.mcp_clients import get_client
from src.mcp_clients.base import SimulatorClient
from src.parser.l0 import run_l0
from src.parser.profile import load_logical

GATES_FILE = "profile/gates.yaml"
ADAPTER = "xosc_esmini"
SIMULATOR = "esmini"
RUNS_DIR = ".cache/runs"
STAGING_DIR = ".cache/staging"
REFERENCE_SUT = "reference"
PASSIVE = "passive"
FACTS, SUT_FACTS = "facts.json", "sut_facts.json"
LEVELS = ("L0", "L1", "L2", "L3", "L4")
STATUS = {exits.OK: "ok", exits.GATE_REJECTED: "rejected", exits.NEEDS_HUMAN: "needs_human",
          exits.AI_ESCALATED: "ai_escalated"}
LIBRARY_INPUTS = ("profile/gates.yaml", "sut/registry.yaml", "taxonomy/odd.yaml", "taxonomy/tags.yaml",
                  "safety_case/cases.yaml")
SUMMARY_KEYS = ("collision", "contact_time_s", "impact_speed_mps", "min_gap_m", "min_ttc_s", "min_thw_s",
                "max_decel_mps2", "aeb", "lead_entry_time_s")
HEALTH_SOURCE = "R171-01 Annex 5 §3.4.8.2.1(b); R157-01 Annex 5 §1.1 Correctness (simulator sanity)"


def load_gates() -> dict:
    return load(ROOT / GATES_FILE)


def class_names(gates: dict) -> list[str]:
    return sorted(gate(gates, "coverage.classes"))


def generator_key(req: dict) -> str:
    """Sampling key: the family baseline for new_family, else the request id (seed and concrete ids)."""
    return BASELINE if req["kind"] == "new_family" else req["id"]


def own_prefix(family: str, key: str) -> str:
    """Id prefix of every concrete one generator key produces (e.g. `cut_in_lht-REQ-9-c`)."""
    return concrete_id(family, key, 0)[:-3]


def generator_of(family: str, cid: str) -> str:
    """Inverse of sampling.concrete_id: the generator key (BASELINE or request id) of a concrete id."""
    rest = cid[len(family_name(family)) + 1:]
    return BASELINE if rest.startswith("b") and rest[1:].isdigit() else rest.rsplit("-c", 1)[0]


def _parallel(fn: Callable, items: list) -> list:
    with ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as ex:
        return list(ex.map(fn, items))


def write_json(path: Path, obj: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def read_json(path: Path) -> Any:
    if not path.exists():
        raise policy.InputError(f"{rel(path)} がありません（前の段階を先に実行してください）")
    return json.loads(path.read_text(encoding="utf-8"))


def _sorted_rows(rows: list[dict]) -> list[dict]:
    return sorted(rows, key=lambda r: (r["concrete_id"] or "", r["check"]))


def _failed(rows: list[dict]) -> set[str]:
    return {x["concrete_id"] for x in rows if x["concrete_id"] and not x["passed"] and x["verdict"] != "limitation"}


def _attempts(out: Path, code: int, stage: str, req: dict, history: list[dict] | None = None) -> list[dict]:
    """attempts.json: `run` (history given) opens an attempt; evaluate/finalize update its stage and exit code."""
    items = list(history) if history is not None else read_json(out / "attempts.json")
    entry = {"stage": stage, "exit_code": int(code), "status": STATUS.get(code, "input_error"),
             "logical_sha256": sha256_bytes(logical_path(req["family"]).read_bytes()),
             "requested_cells_sha256": sha256_json(req["requested_cells"])}
    if history is not None:
        items.append({"attempt": len(items) + 1, **entry})
    else:
        items[-1] = {**items[-1], **entry}
    write_json(out / "attempts.json", items)
    return items


# --- simulation through esmini_mcp -------------------------------------------------------------------
@dataclass
class Sim:
    """What every stage needs to run one variant of a concrete through esmini_mcp."""
    req: dict
    sc: dict
    grounding: Any
    client: SimulatorClient
    out: Path
    runs: Path
    testcase: str
    version: str = "unknown"

    def ir(self, c: dict, sut: str | None) -> ScenarioIR:
        ir = build_ir(self.sc, c["values"], self.grounding.as_dict(), None, family=self.req["family"],
                      concrete_id=c["id"], seed=c["seed"])
        return ir if sut is None else with_controller(ir, sut)

    def simulate(self, c: dict, variant: str, xosc: bytes) -> dict:
        """Run one variant and extract its KPIs into kpis/<id>.<variant>.json."""
        d = self.runs / c["id"] / variant
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
        (d / "input.xosc").write_bytes(xosc)
        res = self.client.run_scenario(rel(d / "input.xosc"), rel(d))
        if not res["ok"]:
            return {"ok": False, "detail": res["stdout_tail"]}
        self.version = res["esmini_version"]
        kpis = self.client.extract_kpis(res["trajectory_csv"], self.testcase, self.grounding.xodr_path)
        files = {"kpis": f"kpis/{c['id']}.{variant}.json", "trajectory": res["trajectory_csv"]}
        write_json(self.out / files["kpis"], kpis)
        return {"ok": True, "kpis": kpis, "files": files}

    def draw(self, c: dict, variant: str, run: dict) -> None:
        """Birdseye PNG of a finished run (serial: one MCP session renders at a time)."""
        run["files"]["birdseye"] = f"birdseye/{c['id']}.{variant}.png"
        (self.out / "birdseye").mkdir(parents=True, exist_ok=True)
        self.client.render_birdseye(run["files"]["trajectory"], self.grounding.xodr_path,
                                    rel(self.out / run["files"]["birdseye"]), f"{c['id']}  {variant}  ({c['cell_label']})")


def _summary(kpis: dict) -> dict:
    return {k: kpis[k] for k in SUMMARY_KEYS}


def health_rows(cid: str, run: dict) -> list[dict]:
    """L3: family-independent simulator/physics sanity of the passive run. A failure discards the concrete."""
    if not run["ok"]:
        return [{"level": "L3", "check": "simulator_run", "concrete_id": cid, "passed": False, "verdict": "discard",
                 "detail": f"esmini 実行失敗: {run['detail']}", "source": HEALTH_SOURCE}]
    k = run["kpis"]
    checks = (("simulator_run", True, "esmini 実行成功"),
              ("overlap_at_start", not k["overlap_at_start"], "開始時に車両が重なっている" if k["overlap_at_start"] else "開始時の重なりなし"),
              ("off_road", k["off_road"] is None, f"走行車線外: {k['off_road']}" if k["off_road"] else "常に走行車線上"),
              ("road_end", not k["road_end_reached"], "道路終端に到達" if k["road_end_reached"] else "道路終端に未到達"),
              ("artefact", k["artefact"] is None, f"シミュレータ異常: {k['artefact']}" if k["artefact"] else "速度・位置ジャンプなし"))
    return [{"level": "L3", "check": name, "concrete_id": cid, "passed": ok, "verdict": "pass" if ok else "discard",
             "detail": detail, "source": HEALTH_SOURCE} for name, ok, detail in checks]


def _stage(req_id: str, family: str, concretes: list[dict]) -> dict[str, Path]:
    """Write the generated concretes next to a copy of the logical file under .cache/staging/<req>/<family>/
    (same relative import as in the library), so every stage and verify read identical files."""
    d = ROOT / STAGING_DIR / req_id / family_name(family)
    shutil.rmtree(d, ignore_errors=True)
    (d / "concrete").mkdir(parents=True)
    shutil.copyfile(logical_path(family), d / logical_path(family).name)
    for c in concretes:
        (d / "concrete" / f"{c['id']}.osc").write_text(c["text"], encoding="utf-8")
    return {c["id"]: d / "concrete" / f"{c['id']}.osc" for c in concretes}


def _clean(out: Path, names: tuple[str, ...]) -> None:
    for name in names:
        p = out / name
        shutil.rmtree(p, ignore_errors=True) if p.is_dir() else p.unlink(missing_ok=True)


def _context(req_id: str, base_text: str | None) -> dict:
    gates = load_gates()
    req = policy.load_request(req_id)
    family = req["family"]
    manifest = load(manifest_path(family))
    _, sc = load_logical(rel(logical_path(family)))  # repo-relative: `where` texts end up in hashed rows
    base = policy.parse_text(base_text, family) if base_text is not None else sc
    return {"gates": gates, "req": req, "family": family, "manifest": manifest, "sc": sc, "base": base}


# --- stage 1: run ------------------------------------------------------------------------------------
def run_stage(req_id: str, *, base_text: str | None, protected: list[str], history: list[dict], out: Path,
              approved_ids: set[str] | None = None, base_manifest: dict | None = None) -> dict:
    """Generate and simulate (passive + reference); write gates/L0–L3.json, kpis, birdseye and facts.json.
    With `base_manifest` (the approved manifest.yaml), a changed range without a new provenance entry is an input error."""
    ctx = _context(req_id, base_text)
    gates, req, family, manifest, sc, base = (ctx[k] for k in ("gates", "req", "family", "manifest", "sc", "base"))
    if base_manifest is not None and req["kind"] != "new_family":
        unsourced = policy.unsourced_range_changes(base, sc, base_manifest, manifest)
        if unsourced:
            raise policy.InputError(policy.provenance_message(unsourced))
    _clean(out, ("gates", "kpis", "birdseye", FACTS, SUT_FACTS))
    rows: dict[str, list[dict]] = {lv: [] for lv in LEVELS[:4]}

    bad = policy.cover_policy(base, sc)
    g = cov.grid(base if bad else sc)
    cls, diff = policy.classify_models(base, sc)
    if req["kind"] == "new_family":
        cls = "new_family"
    bad += policy.narrowing(base, sc)
    if req["kind"] in policy.FROZEN_LOGICAL_KINDS and cls != "in_range":
        bad.append(f"kind: {req['kind']} では論理シナリオを変更できません")
    bad += [f"{p} は安全チームの管理対象で、要求からは変更できません" for p in protected]
    if history and history[0]["requested_cells_sha256"] != sha256_json(req["requested_cells"]):
        bad.append("requested_cells が初回試行から変更されています")
    cells, more, filters, filter_labels = policy.requested_cells(req, sc, g, cov.cell_label)
    bad += more

    rows["L0"] += run_l0([Path(rel(logical_path(family))), *(Path(t) for t in manifest["tests"])])
    space_ok = all(x["verdict"] != "fail" for x in rows["L0"])
    grounding = None
    try:
        grounding = ground(sc, ROOT / manifest["map_requirements"]["map"], gates)
        space = l1_space(sc, g, grounding, gates, cells=[c for c, _ in cells], filters=filters)
    except GroundingError as e:
        space = [{"level": "L1", "check": "grounding", "concrete_id": None, "passed": False, "verdict": "fail",
                  "detail": str(e), "source": "profile/PROFILE.md (grounding)"}]
    rows["L1"] += space
    bad += [f"要求セルが DSL 制約の下で到達不能: {x['detail']}" for x in space
            if x["check"].startswith("cell_reachable:") and not x["passed"]]
    space_ok = space_ok and all(x["passed"] for x in space if not x["check"].startswith("cell_reachable:"))

    key = generator_key(req)
    prefix = own_prefix(family, key)
    approved = cov.committed_concretes(family, sc, exclude_prefix=prefix, only=approved_ids)
    inside = [a for a in approved if a["inside"]]
    hits_now = {c["label"]: c["hits"] for c in cov.table(g, inside, sc)["cells"]}
    holes = ({cov.cell_label(g, h["cell"]): h["n"] for h in (manifest.get("baseline") or {}).get("holes", [])}
             if req["kind"] == "new_family" else {})
    wanted = [] if req["kind"] == "refresh" else [
        (cell, min(g["target"], holes.get(label, g["target"])) - hits_now[label])
        for cell, label in cells if hits_now[label] < min(g["target"], holes.get(label, g["target"]))]
    factor = gate(gates, "policy.baseline_oversample") if req["kind"] == "new_family" else 1
    concretes, stats = ([], []) if bad or not space_ok else concretize(
        sc, g, [(cell, n * factor) for cell, n in wanted], family, key, filters, gates)
    quota = {cov.cell_label(g, cell): n for cell, n in wanted}
    bad += [f"要求セル {s['label']} は DSL 制約の下で到達不能（必要 {quota[s['label']]} 件中 {s['generated']} 件のみ生成）"
            for s in stats if s["generated"] < quota[s["label"]]]
    if bad:
        concretes = []
    for c in concretes:
        c["seed"], c["source"] = seed_of(family, key), "generated"
    refreshed = [{**a, "cell": cov.cell_of(g, a["values"]), "cell_label": cov.cell_label(g, cov.cell_of(g, a["values"])),
                  "seed": seed_of(family, generator_of(family, a["id"])), "source": "approved",
                  "display": {}, "derived": {}}
                 for a in inside if req["kind"] == "refresh" and cov.cell_of(g, a["values"]) in [c for c, _ in cells]]
    paths = _stage(req_id, family, concretes)
    if concretes:
        rows["L0"] += [x for x in run_l0([Path(rel(p)) for p in paths.values()]) if x["concrete_id"] in paths]
    rows["L1"] += duplicate_rows(sc, [c for c in concretes if c["id"] not in _failed(rows["L0"])],
                                 {quantised(sc, a["values"], gates) for a in approved}, gates)

    runs = ROOT / RUNS_DIR / req_id
    shutil.rmtree(runs, ignore_errors=True)
    results: dict[str, dict] = {}
    with get_client(SIMULATOR) as client:
        sim = Sim(req=req, sc=sc, grounding=grounding, client=client, out=out, runs=runs, testcase=manifest["tests"][0])
        adapter = get_adapter(ADAPTER)
        live = [c for c in concretes if c["id"] not in _failed(rows["L0"] + rows["L1"])] + refreshed
        for c in live:
            ir = sim.ir(c, None)
            c["xosc"] = adapter.emit(ir)
            (runs / c["id"]).mkdir(parents=True, exist_ok=True)
            (runs / c["id"] / "ir.json").write_bytes(ir_to_json(ir))
            rows["L2"] += l2_rows(c["id"], c["xosc"], adapter)
        sims = [c for c in live if c["id"] not in _failed(rows["L2"])]
        passive = dict(zip([c["id"] for c in sims], _parallel(lambda c: sim.simulate(c, PASSIVE, c["xosc"]), sims)))
        for c in sims:
            rows["L3"] += health_rows(c["id"], passive[c["id"]])
        healthy = [c for c in sims if c["id"] not in _failed(rows["L3"])]
        load_sut(REFERENCE_SUT)
        reference = dict(zip([c["id"] for c in healthy], _parallel(
            lambda c: sim.simulate(c, REFERENCE_SUT, adapter.emit(sim.ir(c, REFERENCE_SUT))), healthy)))
        for c in healthy:
            if not reference[c["id"]]["ok"]:
                raise RuntimeError(f"{c['id']} の基準ドライバー実行に失敗しました: {reference[c['id']]['detail']}")
            sim.draw(c, PASSIVE, passive[c["id"]])
        results = {"passive": passive, "reference": reference}
        version = sim.version

    if bad:
        code = exits.NEEDS_HUMAN
    elif not space_ok or not healthy and (wanted or refreshed):
        code = exits.GATE_REJECTED
    else:
        code = exits.OK
    for lv in LEVELS[:4]:
        write_json(out / "gates" / f"{lv}.json", _sorted_rows(rows[lv]))
    attempts = _attempts(out, code, "run", req, history)
    failed_rows = [x for lv in LEVELS[:4] for x in rows[lv] if not x["passed"] and x["verdict"] != "limitation"]
    facts = {
        "id": req["id"], "family": family, "kind": req["kind"], "class": cls, "diff": diff,
        "attempt": attempts[-1]["attempt"], "exit_code": int(code), "status": "awaiting_validity" if code == exits.OK
        else STATUS[code], "policy_violations": bad, "filters": filter_labels, "esmini_version": version,
        "seed": seed_of(family, key), "requested": [label for _, label in cells],
        "cells": [{"label": label, "wanted": quota.get(label, 0),
                   "generated": next((s["generated"] for s in stats if s["label"] == label), 0),
                   "excluded_by_constraint": next((s["excluded_by_constraint"] for s in stats if s["label"] == label), 0)}
                  for _, label in cells],
        "classes": gate(gates, "coverage.classes"),
        "suts": {"reference": REFERENCE_SUT, **req["regression_check"]},
        "approved": sorted(a["id"] for a in approved),
        "gate_failures": _sorted_rows(failed_rows),
        "concretes": [_fact(c, rows, results) for c in sorted(concretes + refreshed, key=lambda c: c["id"])],
        "next": {exits.OK: "validity.yaml を書いてから `python -m src evaluate`",
                 exits.GATE_REJECTED: "gate_failures を読んで論理 DSL を直し、`python -m src run` をやり直す",
                 exits.NEEDS_HUMAN: "ポリシー違反。自動修正を止めて人に渡す（needs_human）"}[code],
    }
    write_json(out / FACTS, facts)
    return facts


def _fact(c: dict, rows: dict[str, list[dict]], results: dict) -> dict:
    cid = c["id"]
    mine = [x for lv in LEVELS[:4] for x in rows[lv] if x["concrete_id"] == cid and not x["passed"]
            and x["verdict"] != "limitation"]
    out = {"id": cid, "cell": c["cell_label"], "params": c["display"], "derived": c["derived"], "source": c["source"],
           "values": dict(sorted(c["values"].items())), "healthy": not mine,
           "problems": [f"{x['level']} {x['check']}: {x['detail']}" for x in mine]}
    p, ref = results.get("passive", {}).get(cid), results.get("reference", {}).get(cid)
    if p and p["ok"] and not mine:
        out["passive"] = {"summary": _summary(p["kpis"]), "lane_events": p["kpis"]["lane_events"], **p["files"]}
        out["reference"] = {"summary": _summary(ref["kpis"]), **ref["files"]}
    return out


# --- stage 2: evaluate --------------------------------------------------------------------------------
def evaluate_stage(req_id: str, *, base_text: str | None, out: Path) -> dict:
    """validity.yaml complete -> enough meaningful concretes -> SUT runs of them -> sut_facts.json."""
    ctx = _context(req_id, base_text)
    req, family, manifest, sc, gates = (ctx[k] for k in ("req", "family", "manifest", "sc", "gates"))
    facts = read_json(out / FACTS)
    if facts["exit_code"] != exits.OK:
        raise policy.InputError(f"run が exit {facts['exit_code']} で終わっています。先に `python -m src run` をやり直してください")
    vpath = out / judgement.VALIDITY
    validity = judgement.load(vpath)
    healthy = [c["id"] for c in facts["concretes"] if c["healthy"]]
    problems = judgement.check_validity(validity, healthy, class_names(gates), out)
    if problems:
        raise policy.InputError("validity.yaml: " + "; ".join(problems))
    _clean(out, (SUT_FACTS,))
    for p in (out / "kpis").glob("*.json"):
        if not p.name.endswith((f".{PASSIVE}.json", f".{REFERENCE_SUT}.json")):
            p.unlink()
    for p in (out / "birdseye").glob("*.png"):
        if not p.name.endswith(f".{PASSIVE}.png"):
            p.unlink()
    expect = judgement.meaningful(validity)
    by_id = {c["id"]: c for c in facts["concretes"]}
    evaluated, shortfall = [], []
    for cell in facts["cells"]:
        ids = [i for i in sorted(expect) if by_id[i]["cell"] == cell["label"] and by_id[i]["source"] == "generated"]
        if len(ids) < cell["wanted"]:
            shortfall.append(f"{cell['label']}: 意味のある具体シナリオ {len(ids)}/{cell['wanted']} 件")
        evaluated += ids[:cell["wanted"]] if req["kind"] == "new_family" else ids
    evaluated += [i for i in sorted(expect) if by_id[i]["source"] == "approved"]
    code = exits.GATE_REJECTED if shortfall else exits.OK
    suts = [req["regression_check"]["baseline"], req["regression_check"]["candidate"]]
    concretes: dict[str, dict] = {}
    version = facts["esmini_version"]
    if code == exits.OK:
        grounding = ground(sc, ROOT / manifest["map_requirements"]["map"], gates)
        adapter = get_adapter(ADAPTER)
        with get_client(SIMULATOR) as client:
            sim = Sim(req=req, sc=sc, grounding=grounding, client=client, out=out, runs=ROOT / RUNS_DIR / req_id,
                      testcase=manifest["tests"][0])
            items = [{**by_id[i], "values": by_id[i]["values"], "cell_label": by_id[i]["cell"],
                      "seed": facts["seed"] if by_id[i]["source"] == "generated"
                      else seed_of(family, generator_of(family, i))} for i in evaluated]
            for s in suts:
                load_sut(s)
            jobs = [(c, s) for s in suts for c in items]
            runs = _parallel(lambda j: sim.simulate(j[0], j[1], adapter.emit(sim.ir(j[0], j[1]))), jobs)
            for (c, s), res in zip(jobs, runs):
                if not res["ok"]:
                    raise RuntimeError(f"{c['id']} の {s} 実行に失敗しました: {res['detail']}")
                sim.draw(c, s, res)
                concretes.setdefault(c["id"], {"cell": c["cell"], "expectation": expect[c["id"]]})[s] = {
                    "summary": _summary(res["kpis"]), "lane_events": res["kpis"]["lane_events"],
                    "health": {k: res["kpis"][k] for k in ("off_road", "road_end_reached", "artefact")}, **res["files"]}
            version = sim.version
    _attempts(out, code, "evaluate", req)
    sut_facts = {"id": req_id, "exit_code": int(code), "status": "awaiting_verdict" if code == exits.OK else STATUS[code],
                 "validity_sha256": sha256_file(vpath), "suts": suts, "evaluated": evaluated, "shortfall": shortfall,
                 "esmini_version": version, "concretes": concretes,
                 "next": "verdict.yaml を書いてから `python -m src finalize`" if code == exits.OK else
                 "意味のある具体シナリオが足りません。論理 DSL を直して `python -m src run` からやり直す"}
    write_json(out / SUT_FACTS, sut_facts)
    return sut_facts


# --- stage 3: finalize --------------------------------------------------------------------------------
def finalize_stage(req_id: str, *, base_text: str | None, out: Path, write_library: bool) -> dict:
    """Check the AI files, L4, write the library and return report.json (+ concrete texts)."""
    ctx = _context(req_id, base_text)
    gates, req, family, manifest, sc, base = (ctx[k] for k in ("gates", "req", "family", "manifest", "sc", "base"))
    facts, sut_facts = read_json(out / FACTS), read_json(out / SUT_FACTS)
    if sut_facts["exit_code"] != exits.OK:
        raise policy.InputError(f"evaluate が exit {sut_facts['exit_code']} で終わっています")
    vpath, dpath = out / judgement.VALIDITY, out / judgement.VERDICT
    if sha256_file(vpath) != sut_facts["validity_sha256"]:
        raise policy.InputError("validity.yaml が evaluate の後に変更されています（SUT の結果を見た後に有効性は変えられません。"
                                "変えるなら `python -m src evaluate` からやり直してください）")
    validity, verdict = judgement.load(vpath), judgement.load(dpath)
    evaluated = sut_facts["evaluated"]
    by_id = {c["id"]: c for c in facts["concretes"]}
    requested = [label for label in facts["requested"] if any(by_id[i]["cell"] == label for i in evaluated)]
    problems = judgement.check_verdict(verdict, evaluated, sut_facts["suts"], requested, out)
    if problems:
        raise policy.InputError("verdict.yaml: " + "; ".join(problems))

    g = cov.grid(sc)
    key = generator_key(req)
    prefix = own_prefix(family, key)
    approved = cov.committed_concretes(family, sc, exclude_prefix=prefix, only=set(facts["approved"]))
    inside = [a for a in approved if a["inside"]]
    kept = [i for i in evaluated if by_id[i]["source"] == "generated"]
    new = [{"id": i, "values": by_id[i]["values"], "cell": cov.cell_of(g, by_id[i]["values"])} for i in kept]
    library = inside + new
    rows = manifest_rows(family, manifest, gates, policy.case_ids(), sc)
    rows += library_duplicates(sc, library, set(kept), {c["id"]: quantised(sc, c["values"], gates) for c in library}, gates)
    before_tab, after_tab = cov.table(g, approved, base), cov.table(g, library, sc)
    rows += coverage_rows(before_tab["cells"], after_tab["cells"], facts["class"] != "in_range")
    l4_failed = [x for x in rows if not x["passed"]]
    expect = judgement.meaningful(validity)
    known = {i: k for ev in cov.evaluations(family) for i, k in ev["concretes"].items()} | expect
    weights = {k: v["weight"] for k, v in gate(gates, "coverage.classes").items()}
    w_before = cov.weighted(before_tab["cells"], manifest["exposure"], known, weights)
    w_after = cov.weighted(after_tab["cells"], manifest["exposure"], known, weights)

    if l4_failed:
        code = exits.GATE_REJECTED
    elif verdict["needs_human"] or verdict["confidence"] == "low":
        code = exits.AI_ESCALATED
    else:
        code = exits.OK
    kept_ids = sorted(kept) if code == exits.OK else []
    texts = {i: (ROOT / STAGING_DIR / req_id / family_name(family) / "concrete" / f"{i}.osc").read_text(encoding="utf-8")
             for i in kept}
    if write_library:
        d = concrete_dir(family)
        for p in d.glob(f"{prefix}*.osc"):
            p.unlink()
        d.mkdir(parents=True, exist_ok=True)
        for i in kept_ids:
            (d / f"{i}.osc").write_text(texts[i], encoding="utf-8")
    write_json(out / "gates" / "L4.json", _sorted_rows(rows))
    attempts = _attempts(out, code, "finalize", req)
    report = _report(req, facts, sut_facts, validity, verdict, code, attempts, rows, before_tab, after_tab,
                     w_before, w_after, kept_ids, gates, vpath, dpath, out)
    return {"report": report, "esmini_version": sut_facts["esmini_version"], "concretes": texts}


def _report(req: dict, facts: dict, sut_facts: dict, validity: dict, verdict: dict, code: int, attempts: list[dict],
            l4: list[dict], before: dict, after: dict, w_before: dict, w_after: dict, kept_ids: list[str],
            gates: dict, vpath: Path, dpath: Path, out: Path) -> dict:
    by_id = {c["id"]: c for c in facts["concretes"]}
    v = validity["concretes"]
    base_sut, cand_sut = sut_facts["suts"]
    results = verdict["results"]
    rows = {lv: json.loads((out / "gates" / f"{lv}.json").read_text(encoding="utf-8")) for lv in LEVELS}
    cells = []
    for label in facts["requested"]:
        ids = [i for i in sut_facts["evaluated"] if by_id[i]["cell"] == label]
        row = {"cell": label, "n": len(ids), "concretes": ids,
               "ai": (verdict["regression"].get("cells") or {}).get(label)}
        for role, s in (("baseline", base_sut), ("candidate", cand_sut)):
            ms = [sut_facts["concretes"][i][s]["summary"] for i in ids]
            row[role] = {"fail": sum(results[i][s]["result"] == "fail" for i in ids),
                         "collision": sum(bool(m["collision"]) for m in ms),
                         "min_gap_m": min((m["min_gap_m"] for m in ms if m["min_gap_m"] is not None), default=None),
                         "min_ttc_s": min((m["min_ttc_s"] for m in ms if m["min_ttc_s"] is not None), default=None),
                         "min_thw_s": min((m["min_thw_s"] for m in ms if m["min_thw_s"] is not None), default=None)}
        cells.append(row)
    healthy = [c for c in facts["concretes"] if c["healthy"]]
    return {
        "id": req["id"], "issue": req["issue"], "family": req["family"], "kind": req["kind"], "summary": req["summary"],
        "source_type": req["source_type"], "safety_case": req["safety_case"], "class": facts["class"],
        "diff": facts["diff"], "exit_code": int(code), "status": STATUS[code], "attempt": attempts[-1]["attempt"],
        "max_attempts": gate(gates, "policy.max_attempts"), "attempts": attempts,
        "policy_violations": facts["policy_violations"], "filters": facts["filters"],
        "counts": {"generated": sum(c["source"] == "generated" for c in facts["concretes"]),
                   "excluded_by_constraint": sum(c["excluded_by_constraint"] for c in facts["cells"]),
                   "discarded_by_gates": sum(not c["healthy"] for c in facts["concretes"]), "healthy": len(healthy),
                   "meaningless": sum(not v[c["id"]]["meaningful"] for c in healthy),
                   "evaluated": len(sut_facts["evaluated"]), "valid": len(kept_ids)},
        "levels": [{"level": lv, "checked": len(rows[lv]),
                    "failed": sum(not x["passed"] and x["verdict"] != "limitation" for x in rows[lv]),
                    "warnings": sum(x["verdict"] in ("warning", "limitation", "maybe") for x in rows[lv])} for lv in LEVELS],
        "gate_failures": _sorted_rows([x for x in facts["gate_failures"] + l4 if not x["passed"]]),
        "judgements": [{"id": c["id"], "cell": c["cell"], "params": c["params"], "derived": c["derived"],
                        "meaningful": v[c["id"]]["meaningful"], "reason": v[c["id"]]["reason"],
                        "looked_at": v[c["id"]]["looked_at"], "class": v[c["id"]].get("expectation"),
                        "expectation_reason": v[c["id"]].get("expectation_reason"),
                        "reference": c["reference"]["summary"]} for c in healthy],
        "concretes": [{"id": i, "cell": by_id[i]["cell"], "class": sut_facts["concretes"][i]["expectation"]}
                      for i in sut_facts["evaluated"]],
        "sut": {s: {i: {**sut_facts["concretes"][i][s]["summary"], "result": results[i][s]["result"],
                        "reason": results[i][s]["reason"]} for i in sut_facts["evaluated"]} for s in (base_sut, cand_sut)},
        "regression": {"baseline": base_sut, "candidate": cand_sut, "verdict": verdict["regression"]["verdict"],
                       "reason": verdict["regression"]["reason"], "cells": cells},
        "verdict": verdict["regression"]["verdict"],
        "ai": {"confidence": verdict["confidence"], "needs_human": verdict["needs_human"],
               "looked_at": verdict["looked_at"], "validity_sha256": sha256_file(vpath),
               "verdict_sha256": sha256_file(dpath)},
        "coverage": {"before": before["cells"], "after": after["cells"], "requested": facts["requested"],
                     "weighted_before": w_before["weighted"], "weighted_after": w_after["weighted"],
                     "summary_after": w_after},
        "approved": facts["approved"],
        "generated_ids": kept_ids,
    }


# --- evidence ----------------------------------------------------------------------------------------
def write_evidence(req_id: str, result: dict, base_text: str | None) -> dict:
    """report.json/md, base_logical.osc and manifest.json; on exit 0 also the ledger record, the coverage
    snapshot and coverage/safety_case.md. Returns the manifest."""
    from src.coverage import safety_case, snapshot
    from src.evidence import bundle, ledger
    from src.gates.report import markdown

    report = result["report"]
    out = ROOT / "evidence" / "requests" / req_id
    family = report["family"]
    (out / "base_logical.osc").write_text(base_text if base_text is not None else
                                          logical_path(family).read_text(encoding="utf-8"), encoding="utf-8")
    own = [concrete_dir(family) / f"{i}.osc" for i in report["generated_ids"]]
    report["evidence"] = sorted({*(rel(p) for p in bundle.request_outputs(req_id)), *(rel(p) for p in own),
                                 rel(out / "report.json"), rel(out / "report.md"), rel(out / "manifest.json")})
    write_json(out / "report.json", report)
    (out / "report.md").write_text(markdown(report), encoding="utf-8")
    manifest = load(manifest_path(family))
    suts = {"reference": REFERENCE_SUT, "baseline": report["regression"]["baseline"],
            "candidate": report["regression"]["candidate"]}
    inputs = [logical_path(family), manifest_path(family), ROOT / manifest["map_requirements"]["map"],
              *(ROOT / t for t in manifest["tests"]), *(ROOT / p for p in LIBRARY_INPUTS),
              *(ROOT / "sut" / f"{s}.yaml" for s in suts.values()),
              *(concrete_dir(family) / f"{i}.osc" for i in report["approved"]),
              *(out / name for name in bundle.LLM_FILES if (out / name).exists())]
    meta = {"family": family, "kind": report["kind"], "class": report["class"], "exit_code": report["exit_code"],
            "seed": seed_of(family, generator_key({"kind": report["kind"], "id": req_id})),
            "esmini_version": result["esmini_version"], "adapter": ADAPTER,
            "osc_version": get_adapter(ADAPTER).osc_version, "sut": suts,
            "base_logical_sha256": sha256_bytes((out / "base_logical.osc").read_bytes())}
    man = bundle.build(req_id, meta, inputs, [*bundle.request_outputs(req_id), *own])
    bundle.write(req_id, man)
    if report["exit_code"] == exits.OK:
        ledger.append(req_id, family)
        snapshot.write(load_gates())
        safety_case.report(ROOT)
    return man
