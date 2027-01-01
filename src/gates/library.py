"""L4 (family-independent): library consistency of a family after the run.

- manifest.yaml: required fields, referenced files exist, provenance entries complete, every independent parameter
  of the logical scenario named by a provenance entry (`parameters`) and no unknown name there, tags/ODD values exist
  in taxonomy/, safety_case ids exist in safety_case/cases.yaml, gates_profile exists in gates.yaml profiles;
- duplicates: equal quantised parameter key (src.grounding.l1.quantised) anywhere in the library -> fail;
- near-duplicates: normalised L∞ distance < l4.near_duplicate_eps between a new concrete and any other -> warning;
- coverage diff vs base: a cell that met its target before may not drop below it, unless the logical space
  changed and the request is out_of_range (then a warning; the safety approver sees it in the PR).
"""
from itertools import combinations

from src.common.paths import ROOT
from src.common.yamlio import gate, load
from src.parser.profile import independent

REQUIRED = ("id", "version", "family", "title", "functional", "logical", "tests", "owners", "gates_profile",
            "provenance", "tags", "odd", "exposure", "map_requirements", "safety_case")
# regulation / industry / standard: an external document; field: an in-service or development finding (the Issue and
# its log); assumption: an A-sha design decision (【仮定】, the safety approver accepts it in the PR)
PROVENANCE_KINDS = ("regulation", "industry", "standard", "field", "assumption")
SRC_MANIFEST = "profile/PROFILE.md (library manifest schema)"
SRC_TAXONOMY = "ISO 34504:2024 §4.4 (tags); ISO 34503:2023 (ODD)"
SRC_SAFETY = "safety_case/cases.yaml"
SRC_COVERAGE = "ISO 34505 (coverage); no-narrowing policy (profile/PROFILE.md)"


def _row(check: str, cid: str | None, passed: bool, detail: str, source: str, warning: bool = False) -> dict:
    verdict = "pass" if passed and not warning else ("warning" if passed else "fail")
    return {"level": "L4", "check": check, "concrete_id": cid, "passed": passed, "verdict": verdict,
            "detail": detail, "source": source}


def manifest_rows(family: str, manifest: dict, gates: dict, case_ids: set[str], sc: dict) -> list[dict]:
    missing = [k for k in REQUIRED if manifest.get(k) in (None, "", [])]
    rows = [_row("manifest:required_fields", None, not missing,
                 f"必須項目がありません: {missing}" if missing else "必須項目あり", SRC_MANIFEST)]
    if manifest.get("family") != family:
        rows.append(_row("manifest:family", None, False, f"family '{manifest.get('family')}' ≠ {family}", SRC_MANIFEST))
    files = [manifest.get("functional"), manifest.get("logical"), *(manifest.get("tests") or []),
             (manifest.get("map_requirements") or {}).get("map")]
    absent = sorted(str(f) for f in files if not f or not (ROOT / f).exists())
    rows.append(_row("manifest:files_exist", None, not absent,
                     f"参照ファイルがありません: {absent}" if absent else "参照ファイルはすべて存在", SRC_MANIFEST))
    prov = manifest.get("provenance") or []
    bad_prov = [i for i, p in enumerate(prov)
                if not isinstance(p, dict) or p.get("kind") not in PROVENANCE_KINDS or not p.get("ref") or not p.get("clause")
                or not isinstance(p.get("parameters", []), list) or not all(isinstance(n, str) for n in p.get("parameters", []))]
    rows.append(_row("manifest:provenance", None, not bad_prov,
                     f"provenance {bad_prov} 番目に kind ({'/'.join(PROVENANCE_KINDS)})・ref・clause がないか、"
                     "parameters がパラメータ名のリストではありません"
                     if bad_prov else f"provenance {len(prov)} 件（kind・ref・clause あり）",
                     SRC_MANIFEST))
    named = {n for p in prov if isinstance(p, dict) and isinstance(p.get("parameters"), list)
             for n in p["parameters"] if isinstance(n, str)}
    unnamed = [n for n in independent(sc) if n not in named]
    unknown = sorted(named - set(sc["parameters"]))
    problems = []
    if unnamed:
        problems.append(f"どの provenance の parameters にもない独立パラメータ: {unnamed}")
    if unknown:
        problems.append(f"論理シナリオにないパラメータ名: {unknown}")
    rows.append(_row("manifest:parameter_provenance", None, not problems,
                     "; ".join(problems) or f"独立パラメータ {len(independent(sc))} 個すべてに出所あり", SRC_MANIFEST))
    tags = load(ROOT / "taxonomy" / "tags.yaml")["tags"]
    unknown_tags = sorted(t for t in manifest.get("tags") or [] if t not in tags)
    rows.append(_row("taxonomy:tags", None, not unknown_tags,
                     f"taxonomy/tags.yaml にないタグ: {unknown_tags}" if unknown_tags else "タグはすべて taxonomy に存在",
                     SRC_TAXONOMY))
    attrs = load(ROOT / "taxonomy" / "odd.yaml")["attributes"]
    unknown_odd = sorted(f"{o.get('attribute')}={o.get('value')}" for o in manifest.get("odd") or []
                         if o.get("attribute") not in attrs or o.get("value") not in attrs[o["attribute"]]["values"])
    rows.append(_row("taxonomy:odd", None, not unknown_odd,
                     f"taxonomy/odd.yaml にない ODD 値: {unknown_odd}" if unknown_odd else "ODD 値はすべて taxonomy に存在",
                     SRC_TAXONOMY))
    unknown_cases = sorted(set(manifest.get("safety_case") or []) - case_ids)
    rows.append(_row("safety_case:ids", None, not unknown_cases,
                     f"safety_case/cases.yaml にない ID: {unknown_cases}" if unknown_cases else "safety_case ID はすべて存在",
                     SRC_SAFETY))
    profile = manifest.get("gates_profile")
    ok = profile in (gates.get("profiles") or {})
    rows.append(_row("manifest:gates_profile", None, ok,
                     f"gates_profile '{profile}' は gates.yaml profiles に{'あり' if ok else 'ありません'}", SRC_MANIFEST))
    return rows


def duplicate_rows(sc: dict, concretes: list[dict], new_ids: set[str], keys: dict[str, tuple], gates: dict) -> list[dict]:
    """concretes: the whole library after the run [{id, values}]; keys: id -> quantised key."""
    eps = gate(gates, "l4.near_duplicate_eps")
    spans = {n: sc["parameters"][n]["max_si"] - sc["parameters"][n]["min_si"] for n in independent(sc)}
    rows, seen = [], {}
    for c in sorted(concretes, key=lambda c: c["id"]):
        k = keys[c["id"]]
        if k in seen:
            rows.append(_row("duplicate", c["id"], False, f"量子化パラメータが {seen[k]} と同一",
                             gates["l4"]["near_duplicate_eps"]["source"]))
        seen.setdefault(k, c["id"])
    for a, b in combinations(sorted(concretes, key=lambda c: c["id"]), 2):
        if not ({a["id"], b["id"]} & new_ids) or keys[a["id"]] == keys[b["id"]]:
            continue
        dist = max((abs(a["values"][n] - b["values"][n]) / s for n, s in spans.items() if s > 0), default=0.0)
        if dist < eps:
            new = a["id"] if a["id"] in new_ids else b["id"]
            other = b["id"] if new == a["id"] else a["id"]
            rows.append(_row("near_duplicate", new, True, f"{other} と正規化 L∞ 距離 {dist:.4f}（< {eps:g}）",
                             gates["l4"]["near_duplicate_eps"]["source"], warning=True))
    if not rows:
        rows.append(_row("duplicate", None, True, f"ライブラリ {len(concretes)} 件に重複なし", SRC_COVERAGE))
    return rows


def coverage_rows(before: list[dict], after: list[dict], logical_changed: bool) -> list[dict]:
    """before: base-space cells of the approved library; after: head cells after the run (same labels)."""
    now = {c["label"]: c for c in after}
    rows = []
    for c in before:
        if not c["in_space"] or c["hits"] < c["target"]:
            continue
        a = now.get(c["label"])
        hits = a["hits"] if a else 0
        if hits >= c["target"]:
            continue
        allowed = logical_changed
        rows.append(_row(f"coverage_drop:{c['label']}", None, allowed,
                         f"目標達成セル {c['label']} が {c['hits']} → {hits} 件（目標 {c['target']}）"
                         + ("：論理空間の変更 (out_of_range) による。安全承認者が確認" if allowed else "：範囲内の要求では不可"),
                         SRC_COVERAGE, warning=allowed))
    if not rows:
        rows.append(_row("coverage_diff", None, True, "目標達成済みセルの低下なし", SRC_COVERAGE))
    return rows
