"""The two files the AI writes after looking at the simulations, and their completeness checks.

The factory checks only form and completeness (every concrete judged, a reason, the evidence files it looked
at exist, values from the allowed vocabularies). It never second-guesses the content: whether a concrete is a
meaningful test and whether a SUT passed are the AI's decisions; the human approves them in the PR.

evidence/requests/REQ-n/validity.yaml (after `run`, before any SUT result exists):
  concretes:
    <concrete id>:                 # every healthy concrete of facts.json
      meaningful: true | false     # the run shows the hazard the family is about
      reason: <Japanese, what was seen>
      looked_at: [birdseye/<id>.passive.png, kpis/<id>.passive.json, ...]   # request-relative
      expectation: <class>         # meaningful only: a key of gates.yaml coverage.classes
      expectation_reason: <why>    # meaningful only (reference-driver run, regulation clause)

evidence/requests/REQ-n/verdict.yaml (after `evaluate`, validity.yaml frozen):
  results:
    <concrete id>:                 # every evaluated (meaningful) concrete
      <baseline sut>: {result: pass | fail, reason: ...}
      <candidate sut>: {result: pass | fail, reason: ...}
  regression:
    verdict: REGRESSION_SUSPECTED | NO_REGRESSION | INSUFFICIENT
    reason: ...
    cells: {<requested cell label>: {verdict: ..., reason: ...}}
  confidence: high | medium | low
  needs_human: false               # true -> exit 4, a human decides
  looked_at: [...]
"""
from pathlib import Path
from typing import Any

import yaml

from src.common.paths import rel
from src.gates.policy import InputError

VALIDITY = "validity.yaml"
VERDICT = "verdict.yaml"
RESULTS = ("pass", "fail")
REGRESSION_VERDICTS = ("REGRESSION_SUSPECTED", "NO_REGRESSION", "INSUFFICIENT")
CONFIDENCE = ("high", "medium", "low")


def load(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise InputError(f"{rel(path)} がありません（AI が書くファイルです）")
    try:
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        raise InputError(f"{rel(path)}: YAML として読めません: {e}") from None
    if not isinstance(doc, dict):
        raise InputError(f"{rel(path)}: マッピングではありません")
    return doc


def _text(v: object) -> bool:
    return isinstance(v, str) and bool(v.strip())


def _looked_at(where: str, paths: object, req_dir: Path) -> list[str]:
    if not isinstance(paths, list) or not paths or not all(isinstance(p, str) for p in paths):
        return [f"{where}: looked_at に、見た証拠ファイル（依頼ディレクトリからの相対パス）を 1 つ以上書いてください"]
    return [f"{where}: looked_at の {p} がありません" for p in paths
            if ".." in Path(p).parts or Path(p).is_absolute() or not (req_dir / p).is_file()]


def check_validity(doc: dict, healthy: list[str], classes: list[str], req_dir: Path) -> list[str]:
    """Problems (Japanese) of validity.yaml against the healthy concretes of facts.json."""
    items = doc.get("concretes")
    if not isinstance(items, dict):
        return ["concretes: {<concrete id>: {...}} のマッピングがありません"]
    problems = [f"{i}: facts.json の健全な具体シナリオではありません" for i in sorted(set(items) - set(healthy))]
    problems += [f"{i}: 判定がありません" for i in healthy if i not in items]
    for cid in healthy:
        j = items.get(cid)
        if j is None:
            continue
        if not isinstance(j, dict):
            problems.append(f"{cid}: マッピングではありません")
            continue
        if not isinstance(j.get("meaningful"), bool):
            problems.append(f"{cid}: meaningful は true / false")
        if not _text(j.get("reason")):
            problems.append(f"{cid}: reason（何を見てどう判断したか）がありません")
        problems += _looked_at(cid, j.get("looked_at"), req_dir)
        if j.get("meaningful") is True:
            if j.get("expectation") not in classes:
                problems.append(f"{cid}: expectation は {classes} のいずれか")
            if not _text(j.get("expectation_reason")):
                problems.append(f"{cid}: expectation_reason（期待クラスの根拠）がありません")
    return problems


def meaningful(doc: dict) -> dict[str, str]:
    """{concrete id: expectation class} of the concretes the AI judged meaningful."""
    return {cid: j["expectation"] for cid, j in sorted(doc["concretes"].items()) if j["meaningful"]}


def check_verdict(doc: dict, evaluated: list[str], suts: list[str], cells: list[str], req_dir: Path) -> list[str]:
    """Problems (Japanese) of verdict.yaml against the evaluated concretes, the two SUTs and the requested cells."""
    problems = []
    results = doc.get("results")
    if not isinstance(results, dict):
        problems.append("results: {<concrete id>: {<sut>: {result, reason}}} のマッピングがありません")
        results = {}
    problems += [f"results.{i}: 評価した具体シナリオではありません" for i in sorted(set(results) - set(evaluated))]
    for cid in evaluated:
        per = results.get(cid)
        if not isinstance(per, dict):
            problems.append(f"results.{cid}: SUT ごとの判定がありません")
            continue
        for s in suts:
            r = per.get(s)
            if not isinstance(r, dict) or r.get("result") not in RESULTS or not _text(r.get("reason")):
                problems.append(f"results.{cid}.{s}: {{result: pass | fail, reason: ...}} がありません")
    reg = doc.get("regression")
    if not isinstance(reg, dict) or reg.get("verdict") not in REGRESSION_VERDICTS or not _text(reg.get("reason")):
        problems.append(f"regression: {{verdict: {' | '.join(REGRESSION_VERDICTS)}, reason, cells}} がありません")
    else:
        by_cell = reg.get("cells") if isinstance(reg.get("cells"), dict) else {}
        for label in cells:
            c = by_cell.get(label)
            if not isinstance(c, dict) or c.get("verdict") not in REGRESSION_VERDICTS or not _text(c.get("reason")):
                problems.append(f"regression.cells[{label}]: {{verdict, reason}} がありません")
    if doc.get("confidence") not in CONFIDENCE:
        problems.append(f"confidence は {CONFIDENCE} のいずれか")
    if not isinstance(doc.get("needs_human"), bool):
        problems.append("needs_human は true / false")
    problems += _looked_at("verdict", doc.get("looked_at"), req_dir)
    return problems
