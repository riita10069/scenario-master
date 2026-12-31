"""`python -m src <cmd>` from the repository root (contract: CLI).

Exit codes (src/common/exits.py): 0 ok, 1 gate rejected / verify problems, 2 needs_human (policy),
3 input error (not counted as an attempt), 4 L3/L5 disagreement, 5 publish credential stale.
"""
import argparse
import json
import os
import shutil
import sys
import tempfile
from datetime import date
from pathlib import Path

from src.common import exits
from src.common.hashing import sha256_bytes, sha256_file, sha256_json
from src.common.paths import ROOT, concrete_dir, logical_path, manifest_path, rel, request_dir
from src.common.yamlio import dump, gate, load
from src.gates import engine, l5_visual, policy
from src.gates.policy import InputError
from src.parser.profile import ProfileError

BASE_ENV = "SF_BASE_REF"
DEFAULT_BASE = "origin/main"
COMPARED_GATES = ("L0", "L1", "L2", "L3", "L4", "L6")
COMPARED_REPORT_KEYS = ("class", "exit_code", "counts", "concretes", "regression", "verdict", "policy_violations",
                        "generated_ids")


def _print(obj: object) -> None:
    print(json.dumps(obj, ensure_ascii=False, sort_keys=True))


def _base_ref(arg: str | None) -> str:
    return arg or os.environ.get(BASE_ENV, DEFAULT_BASE)


def _history(req_id: str) -> list[dict]:
    p = request_dir(req_id) / "attempts.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def _base_and_protected(req: dict, ref: str) -> tuple[str | None, list[str]]:
    text = policy.base_text(req["family"], ref)
    protected = [] if req["kind"] == "new_family" or text is None else policy.protected_changes(req["family"], ref)
    return text, protected


# --- l0 / classify / run ------------------------------------------------------------------------------
def cmd_l0(paths: list[str]) -> int:
    from src.parser.l0 import run_l0
    rows = run_l0([Path(p) for p in paths])
    _print(rows)
    return exits.GATE_REJECTED if any(r["verdict"] == "fail" for r in rows) else exits.OK


def cmd_classify(req_id: str, base: str | None) -> int:
    req = policy.load_request(req_id)
    text, protected = _base_and_protected(req, _base_ref(base))
    from src.parser.profile import load_logical
    _, sc = load_logical(logical_path(req["family"]))
    base_sc = policy.parse_text(text, req["family"]) if text is not None else sc
    cls, diff = policy.classify_models(base_sc, sc)
    bad = policy.cover_policy(base_sc, sc) + policy.narrowing(base_sc, sc)
    bad += [f"{p} は安全チームの管理対象で、要求からは変更できません" for p in protected]
    if req["kind"] in policy.FROZEN_LOGICAL_KINDS and cls != "in_range":
        bad.append(f"kind: {req['kind']} では論理シナリオを変更できません")
    _print({"id": req_id, "class": cls, "diff": diff, "policy_violations": bad})
    return exits.NEEDS_HUMAN if bad else exits.OK


def cmd_run(req_id: str, base: str | None, no_l5: bool) -> int:
    history = _history(req_id)
    gates = engine.load_gates()
    cap = gate(gates, "policy.max_attempts")
    if len(history) >= cap:
        _print({"id": req_id, "status": "needs_human", "exit_code": int(exits.NEEDS_HUMAN),
                "reason": f"試行上限 {cap} 回に達しました。人間の判断を仰いでください。"})
        return exits.NEEDS_HUMAN
    req = policy.load_request(req_id)
    text, protected = _base_and_protected(req, _base_ref(base))
    result = engine.execute(req_id, base_text=text, protected=protected, history=history, out=request_dir(req_id),
                            write_library=True, l5_factory=None if no_l5 else l5_visual.openai_client)
    engine.write_evidence(req_id, result, text)
    rep = result["report"]
    _print({"id": req_id, "status": rep["status"], "exit_code": rep["exit_code"], "class": rep["class"],
            "counts": rep["counts"], "verdict": rep["verdict"], "policy_violations": rep["policy_violations"],
            "l5": rep["l5"]["status"], "weighted_coverage": [rep["coverage"]["weighted_before"],
                                                             rep["coverage"]["weighted_after"]],
            "report": rel(request_dir(req_id) / "report.md"), "timing_s": result["timing"]})
    return rep["exit_code"]


def cmd_baseline(family: str, no_l5: bool) -> int:
    """Generate the family baseline as request `manifest.baseline.request_id` (kind new_family)."""
    manifest = load(manifest_path(family))
    req_id = manifest["baseline"]["request_id"]
    from src.coverage.engine import grid
    from src.coverage.freshness import registry
    from src.parser.profile import load_logical
    _, sc = load_logical(logical_path(family))
    g = grid(sc)
    reg = registry()
    builds = [b["id"] for b in reg["builds"]]
    req = {"id": req_id, "issue": 0, "source_type": "safety_analysis", "family": family, "kind": "new_family",
           "summary": f"{manifest['title']} のベースライン（各主セル目標 {g['target']} 件、意図的な穴を含む）",
           "requested_cells": [{d["name"]: [d["edges"][0], d["edges"][-1]] for d in g["dims"]}],
           "logical_changes": [], "safety_case": manifest["safety_case"],
           "regression_check": {"baseline": builds[-2], "candidate": reg["latest"]}, "duplicates_of": []}
    d = request_dir(req_id)
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    (d / "request.yaml").write_text("# generated by `python -m src baseline` (not LLM-written)\n" + dump(req),
                                    encoding="utf-8")
    return cmd_run(req_id, None, no_l5)


# --- verify ---------------------------------------------------------------------------------------------
def _l5_problems(rep: dict, regenerated: dict | None, allow_missing: bool) -> list[str]:
    """L5 records exist and match the audited images (and the re-executed L3 booleans when replayed)."""
    l5, out = rep["l5"], []
    if l5["status"] != "done":
        if rep["class"] == "out_of_range" and not allow_missing:
            out.append(f"L5 記録がありません（{l5['status']}）: out_of_range の要求には L5 が必須です")
        return out
    d = request_dir(rep["id"])
    for cid in l5["selected"]:
        rec_p, png = d / "l5" / f"{cid}.json", d / "birdseye" / f"{cid}.png"
        if not rec_p.exists() or not png.exists():
            out.append(f"L5 記録 {cid} がありません")
            continue
        rec = json.loads(rec_p.read_text(encoding="utf-8"))
        if rec["image_sha256"] != sha256_file(png):
            out.append(f"L5 {cid}: 監査した画像の sha256 が birdseye/{cid}.png と一致しません")
        if regenerated is not None and rec["l3"] != regenerated["l5"]["booleans"].get(cid):
            out.append(f"L5 {cid}: 記録された L3 判定が再実行と一致しません")
        if not rec["agree"]:
            out.append(f"L5 {cid}: L3/L5 不一致のまま")
    return out


def verify_one(req_id: str, base: str | None, allow_missing_l5: bool, replay_required: bool) -> tuple[list[str], list[str]]:
    """(problems, notes). Replays the run when its inputs are unchanged; a request whose inputs were superseded
    by later merges (e.g. the logical file) is checked for integrity only, unless replay_required (CI)."""
    from src.evidence import bundle, ledger
    d = request_dir(req_id)
    if not (d / "manifest.json").exists():
        return [f"{rel(d / 'manifest.json')} がありません"]
    man = bundle.load(req_id)
    rep = json.loads((d / "report.json").read_text(encoding="utf-8"))
    problems = bundle.verify_files(man, ("outputs",))
    if rep["status"] != "ok":
        problems.append(f"report.json の状態が ok ではありません（{rep['status']}）")
    rec = ledger.latest_records().get(req_id)
    if rec is None or rec["manifest_sha256"] != sha256_file(d / "manifest.json"):
        problems.append("evidence/index.jsonl に現在の manifest.json の記録がありません")
    changed = sorted(p for p, h in man["inputs"].items() if not (ROOT / p).exists() or sha256_file(ROOT / p) != h)
    if changed:
        if replay_required:
            return problems + [f"実行後に入力が変更されています（再実行が必要）: {changed}"], []
        return problems + _l5_problems(rep, None, allow_missing_l5), [
            f"入力が実行後に更新されたため再実行比較を省略（完全性・台帳・L5 記録のみ検証）: {changed}"]
    req = policy.load_request(req_id)
    if base:
        text, protected = _base_and_protected(req, base)
    else:
        text, protected = (d / "base_logical.osc").read_text(encoding="utf-8"), []
        if req["kind"] == "new_family":
            text = None
    history = _history(req_id)[:-1]
    tmp = Path(tempfile.mkdtemp(prefix=f"verify-{req_id}-", dir=ROOT / ".cache"))
    try:
        result = engine.execute(req_id, base_text=text, protected=protected, history=history, out=tmp,
                                write_library=False, l5_factory=None, approved_ids=set(rep["approved"]))
        new = result["report"]
        for key in COMPARED_REPORT_KEYS:
            if sha256_json(new[key]) != sha256_json(rep[key]):
                problems.append(f"再実行で report.json の {key} が一致しません")
        for cov_key in ("before", "after", "weighted_after"):
            if sha256_json(new["coverage"][cov_key]) != sha256_json(rep["coverage"][cov_key]):
                problems.append(f"再実行でカバレッジ {cov_key} が一致しません")
        for cid in rep["generated_ids"]:
            p = concrete_dir(rep["family"]) / f"{cid}.osc"
            if not p.exists() or p.read_text(encoding="utf-8") != result["concretes"].get(cid):
                problems.append(f"{rel(p)}: 再生成した具体シナリオと一致しません")
        for lv in COMPARED_GATES:
            a, b = d / "gates" / f"{lv}.json", tmp / "gates" / f"{lv}.json"
            if not a.exists() or sha256_file(a) != sha256_file(b):
                problems.append(f"gates/{lv}.json が再実行と一致しません")
        old_k = {p.name: sha256_file(p) for p in (d / "kpis").glob("*.json")}
        new_k = {p.name: sha256_file(p) for p in (tmp / "kpis").glob("*.json")}
        problems += [f"kpis/{k} が再実行と一致しません" for k in sorted(set(old_k) | set(new_k)) if old_k.get(k) != new_k.get(k)]
        problems += _l5_problems(rep, new, allow_missing_l5)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return problems, []


def changed_requests(ref: str) -> tuple[list[str], list[str]]:
    paths = policy.git("diff", "--name-only", f"{ref}...HEAD").split()
    paths += policy.git("ls-files", "--others", "--exclude-standard").split()
    reqs = sorted({p.split("/")[2] for p in paths if p.startswith("evidence/requests/") and p.count("/") >= 3})
    concretes = sorted(p for p in paths if p.startswith("library/") and "/concrete/" in p)
    return reqs, concretes


def cmd_verify(req_id: str | None, all_changed: bool, base: str | None, allow_missing_l5: bool) -> int:
    from src.evidence import ledger
    chain = ledger.verify_chain()
    if all_changed:
        reqs, concretes = changed_requests(_base_ref(base))
        if concretes and not reqs:
            _print({"ok": False, "problems": [f"evidence/requests/ を伴わない具体シナリオの変更: {concretes}"]})
            return exits.GATE_REJECTED
    else:
        reqs = [req_id]
    results = {r: verify_one(r, base, allow_missing_l5, all_changed) for r in reqs}
    ok = not chain and not any(p for p, _ in results.values())
    _print({"ok": ok, "chain_problems": chain, "l5_missing_allowed": allow_missing_l5,
            "requests": {r: {"ok": not p, "problems": p, "notes": n} for r, (p, n) in results.items()}})
    return exits.OK if ok else exits.GATE_REJECTED


# --- coverage / dist / misc -------------------------------------------------------------------------------
def cmd_coverage(what: str) -> int:
    from src.coverage import engine as cov
    from src.coverage import safety_case, snapshot
    gates = engine.load_gates()
    if what == "snapshot":
        paths = snapshot.write(gates)
        safety_case.report(ROOT)
        _print({"written": [rel(p) for p in paths] + ["coverage/safety_case.md"]})
        return exits.OK
    out = {}
    for fam in cov.families():
        snap = snapshot.family_snapshot(fam, gates, as_of=date.today() if what == "freshness" else None)
        out[fam] = ({"as_of": snap["as_of"], "stale": [f for f in snap["freshness"] if f["stale"]],
                     "cells": snap["freshness"]} if what == "freshness" else snap["holes"])
    _print(out)
    return exits.OK


def cmd_dist(out_dir: str) -> int:
    """Adapter output of every committed concrete x registered adapter, plus build/dist/manifest.json."""
    from src.adapters.base import ADAPTERS
    from src.adapters.ir import build_ir
    from src.coverage import engine as cov
    from src.grounding.ground import ground
    from src.grounding.sampling import seed_of
    from src.parser.profile import load_logical
    gates = engine.load_gates()
    out = ROOT / out_dir
    shutil.rmtree(out, ignore_errors=True)
    files = {}
    for fam in cov.families():
        _, sc = load_logical(logical_path(fam))
        manifest = load(manifest_path(fam))
        g = ground(sc, ROOT / manifest["map_requirements"]["map"], gates).as_dict()
        for c in cov.committed_concretes(fam, sc):
            seed = seed_of(fam, engine.generator_of(fam, c["id"]))
            ir = build_ir(sc, c["values"], g, None, family=fam, concrete_id=c["id"], seed=seed)
            for name, adapter in sorted(ADAPTERS.items()):
                p = out / fam / f"{c['id']}.{name}.xosc"
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(adapter.emit(ir))
                files[p.relative_to(out).as_posix()] = sha256_bytes(p.read_bytes())
    man = {"adapters": {n: a.osc_version for n, a in sorted(ADAPTERS.items())}, "files": files,
           "library_sha256": sha256_json({rel(p): sha256_file(p) for p in sorted((ROOT / "library").rglob("*.osc"))})}
    (out / "manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                                       encoding="utf-8")
    _print({"out": rel(out), "files": len(files)})
    return exits.OK


def cmd_safety_case(what: str) -> int:
    from src.coverage import safety_case
    if what == "report":
        return safety_case.report(ROOT)
    if what == "generate":
        _print({"written": rel(safety_case.generate(ROOT))})
        return exits.OK
    problems = safety_case.check(ROOT)
    _print({"ok": not problems, "problems": problems})
    return exits.GATE_REJECTED if problems else exits.OK


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="python -m src")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("l0")
    p.add_argument("paths", nargs="+")
    for name in ("classify", "run", "verify"):
        p = sub.add_parser(name)
        p.add_argument("req", nargs="?" if name == "verify" else None)
        p.add_argument("--base", help=f"git ref of the approved base (default ${BASE_ENV} or {DEFAULT_BASE})")
        if name == "run":
            p.add_argument("--no-l5", action="store_true", help="skip the L5 visual audit (recorded in the report)")
        if name == "verify":
            p.add_argument("--all-changed", action="store_true")
            p.add_argument("--no-l5", action="store_true", help="local only: accept a missing L5 record")
    p = sub.add_parser("baseline")
    p.add_argument("family")
    p.add_argument("--no-l5", action="store_true")
    p = sub.add_parser("publish")
    p.add_argument("req")
    p.add_argument("--dry-run", action="store_true")
    p = sub.add_parser("coverage")
    p.add_argument("what", choices=("snapshot", "freshness", "holes"))
    p = sub.add_parser("safety-case")
    p.add_argument("what", choices=("report", "generate", "check"))
    p = sub.add_parser("dist")
    p.add_argument("what", choices=("build",))
    p.add_argument("--out", default="build/dist")
    p = sub.add_parser("map")
    p.add_argument("what", choices=("gen",))
    return ap


def main(argv: list[str] | None = None) -> int:
    ap = build_parser()
    args = ap.parse_args(argv)
    if args.cmd == "verify" and not (args.req or args.all_changed):
        ap.error("verify needs REQ-n or --all-changed")
    from src.coverage.safety_case import CatalogueError
    try:
        if args.cmd == "l0":
            return cmd_l0(args.paths)
        if args.cmd == "classify":
            return cmd_classify(args.req, args.base)
        if args.cmd == "run":
            return cmd_run(args.req, args.base, args.no_l5)
        if args.cmd == "verify":
            return cmd_verify(args.req, args.all_changed, args.base, args.no_l5)
        if args.cmd == "baseline":
            return cmd_baseline(args.family, args.no_l5)
        if args.cmd == "publish":
            from src.publish.github import publish
            return publish(args.req, args.dry_run)
        if args.cmd == "coverage":
            return cmd_coverage(args.what)
        if args.cmd == "safety-case":
            return cmd_safety_case(args.what)
        if args.cmd == "dist":
            return cmd_dist(args.out)
        from src.grounding import mapgen
        mapgen.write()
        _print({"written": "maps/highway_lht_2lane.xodr"})
        return exits.OK
    except (InputError, ProfileError, CatalogueError) as e:
        _print({"status": "input_error", "exit_code": int(exits.INPUT_ERROR), "error": str(e)})
        return exits.INPUT_ERROR


if __name__ == "__main__":
    sys.exit(main())
