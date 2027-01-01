"""Request validation, in_range/out_of_range classification and the needs_human policies (exit 2).

Port of demo-baseline factory/cli.py (load_request, classify_models, requested_cells) and coverage.py
(cover_policy). Policies:
- no narrowing: the logical space may only grow (no parameter range shrinks vs the approved base, no
  single-axis keep() on a requested axis, requested cells inside the head space);
- cover metric ownership: existing cover() entries belong to the safety team (only bucket edges may be added;
  a new cover() may not carry `target:`);
- attempts cap: policy.max_attempts runs per request;
- the request may not edit profile/gates.yaml or the family's testcases (library/<family>/tests/);
- requested_cells are frozen after the first attempt; fill_coverage/refresh may not change the logical file;
- range provenance (input error, exit 3): a changed or new independent-parameter range needs a provenance entry in
  manifest.yaml that the approved manifest does not have (kind, ref, clause) and that lists the parameter.
"""
import subprocess
import tempfile
from pathlib import Path

from src.common.paths import ROOT, library_dir, logical_path, manifest_path, request_dir, rel
from src.common.units import UNITS
from src.common.yamlio import load, loads
from src.parser.profile import EPS, independent, load_logical

SOURCE_TYPES = ("ai_engineer", "regulation", "field_issue_ismr", "safety_analysis", "exploration", "freshness")
KINDS = ("extend_space", "fill_coverage", "refresh", "new_family")
FROZEN_LOGICAL_KINDS = ("fill_coverage", "refresh")
REQUIRED = ("id", "issue", "source_type", "family", "kind", "summary", "requested_cells")
GATES_FILE = "profile/gates.yaml"
CASES_FILE = "safety_case/cases.yaml"


class InputError(Exception):
    """Malformed request or unavailable input: exit 3, not counted as an attempt."""


# --- request.yaml ------------------------------------------------------------------------------
def case_ids() -> set[str]:
    cases = load(ROOT / CASES_FILE)
    ids = {row["id"] for key in ("claims", "topics", "scenarios") for row in cases.get(key, [])}
    for rows in (cases.get("other") or {}).values():
        ids |= {r["id"] if isinstance(r, dict) else str(r) for r in rows}
    return ids


def _check_cells(path: str, cells: object) -> None:
    if not isinstance(cells, list) or not cells or not all(isinstance(c, dict) and c for c in cells):
        raise InputError(f"{path}: requested_cells は {{軸: [下限, 上限]}} のリスト")
    for c in cells:
        for k, v in c.items():
            if not (isinstance(v, list) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v) and v[0] < v[1]):
                raise InputError(f"{path}: requested_cells の {k}: {v} は [下限, 上限] の数値ペアではありません")


def load_request(req_id: str) -> dict:
    p = request_dir(req_id) / "request.yaml"
    path = rel(p)
    if not p.exists():
        raise InputError(f"{path} がありません")
    try:
        req = load(p)
    except Exception as e:  # noqa: BLE001 - any YAML error is an input error
        raise InputError(f"{path}: YAML として読めません: {e}") from None
    if not isinstance(req, dict):
        raise InputError(f"{path}: マッピングではありません")
    for key in REQUIRED:
        if req.get(key) in (None, ""):
            raise InputError(f"{path}: '{key}' がありません")
    if req["id"] != req_id:
        raise InputError(f"{path}: id '{req['id']}' がディレクトリ名 {req_id} と一致しません")
    if req["source_type"] not in SOURCE_TYPES:
        raise InputError(f"{path}: source_type は {SOURCE_TYPES} のいずれか")
    if req["kind"] not in KINDS:
        raise InputError(f"{path}: kind は {KINDS} のいずれか")
    if not logical_path(req["family"]).exists():
        raise InputError(f"{path}: family '{req['family']}' の論理シナリオ {rel(logical_path(req['family']))} がありません")
    _check_cells(path, req["requested_cells"])
    for key in ("logical_changes", "safety_case", "duplicates_of"):
        req.setdefault(key, [])
        if not isinstance(req[key], list):
            raise InputError(f"{path}: {key} はリスト")
    unknown = sorted(set(req["safety_case"]) - case_ids())
    if unknown:
        raise InputError(f"{path}: safety_case {unknown} は {CASES_FILE} にありません")
    rc = req.get("regression_check")
    if not isinstance(rc, dict):
        raise InputError(f"{path}: regression_check: {{baseline, candidate}} がありません")
    for role in ("baseline", "candidate"):
        if not (ROOT / "sut" / f"{rc.get(role)}.yaml").exists():
            raise InputError(f"{path}: regression_check.{role} の sut/{rc.get(role)}.yaml がありません")
    return req


# --- base (approved) logical scenario --------------------------------------------------------------
def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def base_text(family: str, ref: str) -> str | None:
    """Logical file at git `ref`, or None if the family does not exist there (new family)."""
    try:
        return git("show", f"{ref}:{rel(logical_path(family))}")
    except subprocess.CalledProcessError as e:
        if "exists on disk, but not in" in e.stderr or "does not exist in" in e.stderr:
            return None
        raise InputError(f"承認済みの論理シナリオを {ref} から取得できません（--base で指定可）: {e.stderr.strip()}") from None
    except OSError as e:
        raise InputError(f"git を実行できません: {e}") from None


def parse_text(text: str, family: str) -> dict:
    """Parse logical-file text as if it lived at the family's logical path (so relative imports resolve)."""
    d = library_dir(family)
    with tempfile.NamedTemporaryFile("w", suffix=".osc", dir=d, delete=False, encoding="utf-8") as f:
        f.write(text)
    try:
        return load_logical(f.name)[1]
    finally:
        Path(f.name).unlink()


def protected_changes(family: str, ref: str) -> list[str]:
    """Paths under gates.yaml / the family testcases that differ from `ref` (tracked diff + untracked files)."""
    paths = [GATES_FILE, rel(library_dir(family) / "tests")]
    changed = git("diff", "--name-only", ref, "--", *paths).split()
    changed += git("ls-files", "--others", "--exclude-standard", "--", *paths).split()
    return sorted(set(changed))


def base_manifest(family: str, ref: str) -> dict | None:
    """manifest.yaml at git `ref`, or None if the family does not exist there (new family)."""
    try:
        return loads(git("show", f"{ref}:{rel(manifest_path(family))}"))
    except subprocess.CalledProcessError as e:
        if "exists on disk, but not in" in e.stderr or "does not exist in" in e.stderr:
            return None
        raise InputError(f"承認済みの manifest.yaml を {ref} から取得できません（--base で指定可）: {e.stderr.strip()}") from None


# --- classification ------------------------------------------------------------------------------
def _do_shape(node: object) -> object:
    if isinstance(node, dict):
        return {k: _do_shape(v) for k, v in node.items() if k not in ("line", "where")}
    if isinstance(node, list):
        return [_do_shape(v) for v in node]
    return node


def _cover_src(c: dict) -> str:
    def show(v: dict) -> str:
        if v["kind"] == "list":
            return "[" + ", ".join(show(x) for x in v["items"]) + "]"
        if v["kind"] == "number":
            return f"{v['value']:g}"
        return v.get("name") or v.get("src") or f'"{v.get("value")}"'

    return ", ".join(f"{k}: {show(v)}" for k, v in c.items() if k != "name")


def classify_models(base: dict, sc: dict) -> tuple[str, list[str]]:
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


def cover_policy(base: dict, head: dict) -> list[str]:
    """Violations of the coverage-metric policy (existing covers belong to the safety team)."""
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


def narrowing(base: dict, sc: dict) -> list[str]:
    """Parameter ranges of the approved base that the head space no longer contains."""
    bad = []
    for name, b in base["parameters"].items():
        if "min_si" not in b:
            continue
        n = sc["parameters"].get(name)
        if n is None or "min_si" not in n or n["min_si"] > b["min_si"] + EPS or n["max_si"] < b["max_si"] - EPS:
            bad.append(f"{name} の範囲 {b['src']} -> {n.get('src') if n else '（削除）'} は承認済み空間の縮小です")
    return bad


def changed_ranges(base: dict, sc: dict) -> list[str]:
    """Independent parameters of the head space that are new or whose range differs from the approved base."""
    return [n for n in independent(sc)
            if n not in base["parameters"] or n in base["derived"]
            or base["parameters"][n].get("src") != sc["parameters"][n].get("src")]


def _basis(p: dict) -> tuple[str, str, str]:
    return str(p.get("kind")), str(p.get("ref")), str(p.get("clause"))


def unsourced_range_changes(base: dict, sc: dict, base_manifest: dict, manifest: dict) -> list[str]:
    """Changed ranges that no NEW provenance entry names. The reason for a range change is recorded as a manifest
    provenance entry whose (kind, ref, clause) the approved manifest does not have and whose `parameters` list it."""
    known = {_basis(p) for p in base_manifest.get("provenance") or [] if isinstance(p, dict)}
    named = {n for p in manifest.get("provenance") or [] if isinstance(p, dict) and _basis(p) not in known
             for n in (p.get("parameters") if isinstance(p.get("parameters"), list) else [])}
    return [n for n in changed_ranges(base, sc) if n not in named]


def provenance_message(names: list[str]) -> str:
    return (f"範囲を変えた独立パラメータ {names} の出所が manifest.yaml にありません。provenance に承認済みの版にない項目"
            "（kind: regulation | industry | standard | field | assumption、ref、clause、parameters: [変えたパラメータ]）"
            "を足し、変更の根拠（法規・標準の条項、または依頼の Issue と評価ログ）を書いてください")


def requested_cells(req: dict, sc: dict, g: dict, cell_label) -> tuple[list[tuple[dict, str]], list[str], dict, dict]:
    """Map requested_cells onto primary cells (port of factory/cli.py).

    Axes that are not primary cover axes are FILTERS for generation (targets stay per primary cell).
    Returns (cells [(cell, label)], violations, filters {name: (lo_si, hi_si)}, filter labels).
    """
    dims = {d["name"]: d for d in g["dims"]}
    units = {d["name"]: d["unit"] for d in g["secondary"]}
    out: list[tuple[dict, str]] = []
    bad: list[str] = []
    filters: dict[str, tuple[float, float]] = {}
    labels: dict[str, str] = {}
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
