"""Safety-case catalogue ↔ factory linkage.

`extract()` turns every ID'd table row of safety_case/CATALOGUE.md (plus the §7.1 【未確認】 list) into
the safety_case/cases.yaml schema. `build()` merges it with the hand-maintained defaults in
safety_case/factory_status.yaml, the §6.1 backlog (planned + priority) and the library manifests'
`safety_case:` lists (implemented). `check()` is the CI guard that cases.yaml equals `build()` and that
every ID appears exactly once; `report()` writes coverage/safety_case.md (Japanese).
"""
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from src.common import exits, yamlio

CATALOGUE = "safety_case/CATALOGUE.md"
CASES = "safety_case/cases.yaml"
FACTORY_STATUS = "safety_case/factory_status.yaml"
REPORT = "coverage/safety_case.md"
GATES = "profile/gates.yaml"
EVIDENCE_INDEX = "evidence/index.jsonl"

STATUSES = ("implemented", "planned", "design_only", "out_of_scope")
DEFAULT_STATUSES = ("design_only", "out_of_scope")
ESTIMATE = "【推定】"
SEP = " ／ "
DITTO = "同上"  # catalogue cell meaning "same as the row above" (resolved within a table)

_ID = re.compile(r"^(?:G\d+|(?:S-[A-Z]{2}|P|UL|RD|T|ODD|EX|BC|W|AP|CV|TC|B|C)-\d+[a-z]?)$")
_CELL_SPLIT = re.compile(r"(?<!\\)\|")
_HEADING = re.compile(r"^(#+)\s+(.*)$")
_SECTION_NO = re.compile(r"^[\d.]+\s+")
_UNVERIFIED_CATEGORY = re.compile(r"^\*\*(.+)\*\*$")
_UNVERIFIED_ITEM = re.compile(r"^(\d+)\.\s+(.*)$")
_PRIORITY = re.compile(r"P(\d+)")


class CatalogueError(ValueError):
    """CATALOGUE.md or factory_status.yaml cannot be turned into cases.yaml."""


@dataclass(frozen=True)
class Spec:
    """How one catalogue table (identified by its exact header row) maps onto cases.yaml."""

    section: str  # claims | topics | scenarios | other.<key>
    headers: tuple[str, ...]
    fields: dict[str, str] = field(default_factory=dict)  # output key -> header
    title: tuple[str, ...] = ()  # scenarios/topics: headers joined into the title
    joined: dict[str, tuple[str, ...]] = field(default_factory=dict)  # output key -> labelled headers
    source_ids: dict[str, str] = field(default_factory=dict)  # scenarios: source key -> header
    parent: str | None = None  # topics: parent topic id of a sub-row table


_T_FULL = ("ID", "論点", "求められる内容", "証拠", "出典", "#", "L2", "L3", "E2E", "A社注記")
_HW_IDS = {"natm": "NATM", "pegasus": "PG", "r157": "R157", "r171": "R171", "safety_pool": "SP"}

SPECS: tuple[Spec, ...] = (
    Spec("other.products", ("ID", "製品", "規制ルート", "拘束条項の要点", "ODD の要点", "出典"),
         {"product": "製品", "route": "規制ルート", "clauses": "拘束条項の要点", "odd": "ODD の要点", "sources": "出典"}),
    Spec("claims", ("ID", "Claim", "サブクレーム", "必要な証拠", "出典"),
         {"claim": "Claim", "subclaims": "サブクレーム", "evidence": "必要な証拠", "sources": "出典"}),
    Spec("other.ul4600", ("ID", "要求", "区分", "A社での書き方", "出典"),
         {"requirement": "要求", "category": "区分", "application": "A社での書き方", "sources": "出典"}),
    Spec("other.reference_drivers", ("ID", "基準", "定義・数値", "使う場所", "出典"),
         {"criterion": "基準", "definition": "定義・数値", "usage": "使う場所", "sources": "出典"}),
    Spec("topics", _T_FULL,
         {"required": "求められる内容", "evidence": "証拠", "sources": "出典", "matrix_row": "#", "note": "A社注記"},
         title=("論点",)),
    Spec("topics", ("ID", "論点", "求められる内容", "出典"),
         {"required": "求められる内容", "sources": "出典"}, title=("論点",)),
    Spec("topics", ("ID", "X（前提）", "Y（増えるリスク）", "Y の出典"),
         {"required": "Y（増えるリスク）", "sources": "Y の出典"}, title=("X（前提）",), parent="T-43"),
    Spec("other.odd", ("ID", "属性（OpenODD パス）", "日本の自専道での値域・事実", "A社案", "要論証", "関係行", "出典"),
         {"attribute": "属性（OpenODD パス）", "values": "日本の自専道での値域・事実", "proposal": "A社案",
          "exclusion_argument": "要論証", "related": "関係行", "sources": "出典"}),
    Spec("scenarios", ("ID", "JAMA", "機能シナリオ", "PG", "NATM", "R157", "R171", "SP", "パラメータ・予見可能範囲",
                       "期待値クラス規則", "指標", "出典"),
         {"parameters": "パラメータ・予見可能範囲", "expectation": "期待値クラス規則", "metrics": "指標", "sources": "出典"},
         title=("機能シナリオ",), source_ids={"jama": "JAMA", **_HW_IDS}),
    Spec("scenarios", ("ID", "機能シナリオ", "PG", "NATM", "R157", "R171", "SP", "パラメータ・範囲", "期待値クラス規則",
                       "指標", "出典"),
         {"parameters": "パラメータ・範囲", "expectation": "期待値クラス規則", "metrics": "指標", "sources": "出典"},
         title=("機能シナリオ",), source_ids=_HW_IDS),
    Spec("other.exclusions", ("ID", "JAMA セル", "内容", "除外理由", "残す論証（除外がリスクを生まないこと）", "出典"),
         {"jama_cells": "JAMA セル", "content": "内容", "reason": "除外理由",
          "retained_argument": "残す論証（除外がリスクを生まないこと）", "sources": "出典"}),
    Spec("scenarios", ("ID", "記号", "要因（JAMA 原文）", "R", "L", "C", "影響の例（原文があるもの）", "21448", "ODD 属性",
                       "出典"),
         {"parameters": "ODD 属性", "sources": "出典"}, title=("記号", "要因（JAMA 原文）"),
         source_ids={"iso21448": "21448"}),
    Spec("scenarios", ("ID", "入力", "要素", "自専道の要件・値", "期待挙動・判定", "ODD 宣言", "出典"),
         {"parameters": "自専道の要件・値", "expectation": "期待挙動・判定", "sources": "出典"}, title=("入力", "要素")),
    Spec("scenarios", ("ID", "故障・縮退", "分類（R157 §2.11 / UL4600 §6.2.1.1）", "R171 の期待挙動", "R157 の期待挙動",
                       "R185 の期待挙動", "試験手段", "出典"),
         {"sources": "出典"}, title=("故障・縮退",),
         joined={"expectation": ("R171 の期待挙動", "R157 の期待挙動", "R185 の期待挙動")}),
    Spec("scenarios", ("ID", "対象", "シナリオ", "要件・タイミング", "出典"),
         {"expectation": "要件・タイミング", "sources": "出典"}, title=("対象", "シナリオ")),
    Spec("scenarios", ("ID", "境界事象", "計画/計画外", "R171（L2+）", "R157（L3）", "R185", "出典"),
         {"sources": "出典"}, title=("境界事象",),
         joined={"expectation": ("R171（L2+）", "R157（L3）", "R185")}),
    Spec("other.competencies", ("ID", "Objects", "Events / interactions", "自専道", "対応行"),
         {"objects": "Objects", "event": "Events / interactions", "highway": "自専道", "related": "対応行"}),
    Spec("other.competencies", ("ID", "Event", "Response", "対応行"),
         {"event": "Event", "response": "Response", "related": "対応行"}),
    Spec("other.waymo47", ("#", "項目（原文）", "自専道", "対応行"),
         {"item": "項目（原文）", "highway": "自専道", "related": "対応行"}),
    Spec("scenarios", ("ID", "JAMA", "自車", "周辺車両の動作 × 方向", "記号", "出典"),
         {"sources": "出典"}, title=("自車", "周辺車両の動作 × 方向"), source_ids={"jama": "JAMA"}),
    Spec("scenarios", ("ID", "道路環境", "自車", "歩行者", "出典"), {"sources": "出典"},
         title=("道路環境", "自車", "歩行者")),
    Spec("scenarios", ("ID", "動き", "出典"), {"sources": "出典"}, title=("動き",)),
    Spec("scenarios", ("ID", "ケース", "内容", "出典"), {"sources": "出典"}, title=("ケース",)),
    Spec("scenarios", ("ID", "ケース", "求められる扱い", "出典"), {"expectation": "求められる扱い", "sources": "出典"},
         title=("ケース",)),
    Spec("other.coverage_metrics", ("ID", "指標", "定義", "主張できること・できないこと", "出典"),
         {"metric": "指標", "definition": "定義", "claims": "主張できること・できないこと", "sources": "出典"}),
    Spec("other.argument_patterns", ("ID", "論証パターン", "主張できること", "主張できないこと", "証拠", "出典"),
         {"pattern": "論証パターン", "can_claim": "主張できること", "cannot_claim": "主張できないこと", "evidence": "証拠",
          "sources": "出典"}),
    Spec("other.toolchain_checks", ("ID", "要求", "出典"), {"requirement": "要求", "sources": "出典"}),
    Spec("other.backlog", ("ID", "ファミリー", "対象行", "優先度", "露出の根拠", "重大度・クリティカリティの根拠", "規制の根拠"),
         {"family": "ファミリー", "rows": "対象行", "priority": "優先度", "exposure": "露出の根拠",
          "severity": "重大度・クリティカリティの根拠", "regulation": "規制の根拠"}),
    Spec("other.conflicts", ("ID", "不一致", "処理"), {"conflict": "不一致", "resolution": "処理"}),
)
_SPEC_BY_HEADERS = {s.headers: s for s in SPECS}
_SCENARIO_KEYS = ("expectation", "metrics", "parameters", "sources")
_TOPIC_KEYS = ("evidence", "matrix_row", "note", "required", "sources")
_OTHER_KEYS = sorted({s.section.split(".", 1)[1] for s in SPECS if s.section.startswith("other.")} | {"unverified"})


# ---------------------------------------------------------------- catalogue extraction

def _cells(line: str) -> list[str]:
    body = line.strip()[1:-1] if line.strip().endswith("|") else line.strip()[1:]
    return [c.strip().replace("\\|", "|") for c in _CELL_SPLIT.split(body)]


def _tables(md: str) -> list[tuple[str, int, tuple[str, ...], list[tuple[int, list[str]]]]]:
    """(section heading, header line no, headers, [(line no, cells)]) for every Markdown table."""
    out: list[tuple[str, int, tuple[str, ...], list[tuple[int, list[str]]]]] = []
    heading = ""
    in_table = False
    for no, line in enumerate(md.split("\n"), 1):
        m = _HEADING.match(line)
        if m:
            heading = _SECTION_NO.sub("", m.group(2)).strip()
        if not line.startswith("|"):
            in_table = False
            continue
        cells = _cells(line)
        if not in_table:
            out.append((heading, no, tuple(cells), []))
            in_table = True
        elif not all(set(c) <= set("-: ") for c in cells):
            out[-1][3].append((no, cells))
    return out


def _labelled(row: dict[str, str], headers: tuple[str, ...]) -> str:
    return SEP.join(f"{h}: {row[h]}" for h in headers)


def _certainty(cells: list[str]) -> str:
    return "estimate" if any(ESTIMATE in c for c in cells) else "fact"


def _applicability(row: dict[str, str]) -> dict[str, bool] | None:
    """◎/○/△ apply (fully, required, partly); — does not. None when the table has no such columns."""
    if "L2" not in row:
        return None
    return {key: row[col] != "—" for key, col in (("l2plus", "L2"), ("l3", "L3"), ("e2e", "E2E"))}


def _row_record(spec: Spec, area: str, rid: str, row: dict[str, str], cells: list[str]) -> dict[str, Any]:
    rec: dict[str, Any] = {"id": rid, "certainty": _certainty(cells)}
    rec.update({k: row[h] for k, h in spec.fields.items()})
    rec.update({k: _labelled(row, hs) for k, hs in spec.joined.items()})
    used = {spec.headers[0], *spec.fields.values(), *spec.title, *spec.source_ids.values(),
            *(h for hs in spec.joined.values() for h in hs)}
    if spec.section == "scenarios":
        rec["group"] = rid.rsplit("-", 1)[0]
        rec["title"] = SEP.join(row[h] for h in spec.title)
        rec["source_ids"] = {k: row[h] for k, h in spec.source_ids.items()}
        rec["details"] = {h: row[h] for h in spec.headers if h not in used}
        for k in _SCENARIO_KEYS:
            rec.setdefault(k, "")
    elif spec.section == "topics":
        rec["area"] = area
        rec["title"] = SEP.join(row[h] for h in spec.title)
        rec["applicability"] = _applicability(row)
        rec["parent"] = spec.parent
        for k in _TOPIC_KEYS:
            rec.setdefault(k, "")
    elif spec.section == "other.competencies":
        for k in ("event", "highway", "objects", "related", "response"):
            rec.setdefault(k, "")
    return rec


def _unverified(md: str) -> list[dict[str, str]]:
    """Numbered items of §7.1 (【未確認】の統合一覧), ids U-01…, with their bold category heading."""
    items: list[dict[str, str]] = []
    in_section = False
    category = ""
    for line in md.split("\n"):
        m = _HEADING.match(line)
        if m:
            in_section = _SECTION_NO.sub("", m.group(2)).startswith("【未確認】の統合一覧")
            continue
        if not in_section:
            continue
        if c := _UNVERIFIED_CATEGORY.match(line.strip()):
            category = c.group(1)
        elif i := _UNVERIFIED_ITEM.match(line.strip()):
            items.append({"id": f"U-{int(i.group(1)):02d}", "category": category, "text": i.group(2)})
    if not items:
        raise CatalogueError("§7.1 【未確認】の統合一覧 has no numbered items")
    return items


def _expand_targets(text: str, scenario_ids: list[str]) -> list[str]:
    """Row references of a backlog '対象行' cell: 'S-HW-03, 11', 'S-HW-05〜08', 'S-PD 全般', 'B-01〜B-05 …'."""
    out: list[str] = []
    prefix = ""
    for token in (t.strip() for t in re.split(r"[,、]", text) if t.strip()):
        if m := re.match(r"^(S-[A-Z]{2}) 全般$", token):
            group = [i for i in scenario_ids if i.startswith(m.group(1) + "-")]
            if not group:
                raise CatalogueError(f"backlog target '{token}' names an empty group")
            out.extend(group)
            continue
        m = re.match(r"^(?:((?:S-[A-Z]{2}|B))-)?(\d+)(?:〜(?:(?:S-[A-Z]{2}|B)-)?(\d+))?(?: の.*)?$", token)
        if not m or not (m.group(1) or prefix):
            raise CatalogueError(f"cannot parse backlog target '{token}' in '{text}'")
        prefix = m.group(1) or prefix
        lo = int(m.group(2))
        hi = int(m.group(3) or lo)
        out.extend(f"{prefix}-{n:02d}" for n in range(lo, hi + 1))
    return out


def extract(catalogue_md: str) -> dict[str, Any]:
    """Every ID'd catalogue row in the cases.yaml schema, without `factory` (see build())."""
    result: dict[str, Any] = {"version": 1, "source": CATALOGUE, "claims": [], "topics": [], "scenarios": [],
                              "other": {k: [] for k in _OTHER_KEYS}}
    seen: dict[str, int] = {}
    for area, header_no, headers, rows in _tables(catalogue_md):
        id_rows = [r for r in rows if _ID.match(r[1][0])]
        spec = _SPEC_BY_HEADERS.get(headers)
        if spec is None:
            if id_rows:
                raise CatalogueError(f"line {header_no}: table with ID rows has unknown header {headers}")
            continue
        previous: list[str] = []
        for no, cells in rows:
            if not _ID.match(cells[0]):
                raise CatalogueError(f"line {no}: '{cells[0]}' is not a row ID")
            if len(cells) != len(headers):
                raise CatalogueError(f"line {no}: {len(cells)} cells, header has {len(headers)}")
            if cells[0] in seen:
                raise CatalogueError(f"line {no}: duplicate ID {cells[0]} (first on line {seen[cells[0]]})")
            seen[cells[0]] = no
            if previous:
                cells = [p if c == DITTO else c for c, p in zip(cells, previous)]
            previous = cells
            rec = _row_record(spec, area, cells[0], dict(zip(headers, cells)), cells)
            if spec.section.startswith("other."):
                result["other"][spec.section.split(".", 1)[1]].append(rec)
            else:
                result[spec.section].append(rec)
    result["other"]["unverified"] = _unverified(catalogue_md)
    scenario_ids = sorted(r["id"] for r in result["scenarios"])
    known = set(seen)
    for b in result["other"]["backlog"]:
        b["targets"] = sorted(set(_expand_targets(b["rows"], scenario_ids)))
        unknown = [t for t in b["targets"] if t not in known]
        if unknown:
            raise CatalogueError(f"{b['id']} targets unknown rows {unknown}")
    for key in ("claims", "topics", "scenarios"):
        result[key].sort(key=lambda r: r["id"])
    for key in _OTHER_KEYS:
        result["other"][key].sort(key=lambda r: r["id"])
    return result


# ---------------------------------------------------------------- factory linkage

def _priority_rank(priority: str) -> int:
    m = _PRIORITY.search(priority)
    if not m:
        raise CatalogueError(f"backlog priority '{priority}' has no P<n>")
    return int(m.group(1))


def manifests(root: Path) -> dict[str, dict[str, Any]]:
    """Library family path (e.g. 'highway/cut_in_lht') -> manifest.yaml content."""
    lib = root / "library"
    return {p.parent.relative_to(lib).as_posix(): yamlio.load(p) for p in sorted(lib.glob("**/manifest.yaml"))}


def links(root: Path) -> dict[str, list[str]]:
    """Scenario id -> sorted families whose manifest lists it under `safety_case:`."""
    out: dict[str, list[str]] = {}
    for family, manifest in manifests(root).items():
        for sid in manifest.get("safety_case") or []:
            out.setdefault(sid, []).append(family)
    return {k: sorted(v) for k, v in sorted(out.items())}


def _defaults(status_cfg: dict[str, Any], scenarios: list[dict[str, Any]]) -> dict[str, dict[str, str]]:
    reasons: dict[str, str] = status_cfg["reasons"]
    groups: dict[str, dict[str, str]] = status_cfg["groups"]
    rows: dict[str, dict[str, str]] = status_cfg.get("rows") or {}
    ids = {s["id"] for s in scenarios}
    if unknown := sorted(set(rows) - ids):
        raise CatalogueError(f"{FACTORY_STATUS}: rows for unknown scenario ids {unknown}")
    if missing := sorted({s["group"] for s in scenarios} - set(groups)):
        raise CatalogueError(f"{FACTORY_STATUS}: no group default for {missing}")
    out: dict[str, dict[str, str]] = {}
    for s in scenarios:
        entry = rows.get(s["id"]) or groups[s["group"]]
        if entry["status"] not in DEFAULT_STATUSES:
            raise CatalogueError(f"{FACTORY_STATUS}: {s['id']} default status must be one of {DEFAULT_STATUSES}"
                                 " (implemented is derived from library manifests, planned from the §6.1 backlog)")
        if entry["reason"] not in reasons:
            raise CatalogueError(f"{FACTORY_STATUS}: {s['id']} uses unknown reason key '{entry['reason']}'")
        out[s["id"]] = {"status": entry["status"], "reason_key": entry["reason"], "reason": reasons[entry["reason"]]}
    return out


def merge(cases: dict[str, Any], status_cfg: dict[str, Any], linked: dict[str, list[str]]) -> dict[str, Any]:
    """Attach `factory` to every scenario: manifest link > §6.1 backlog (design_only rows) > default."""
    ids = {s["id"] for s in cases["scenarios"]}
    if unknown := sorted(set(linked) - ids):
        raise CatalogueError(f"library manifests reference unknown scenario ids {unknown}")
    defaults = _defaults(status_cfg, cases["scenarios"])
    backlog: dict[str, list[dict[str, Any]]] = {}
    for b in cases["other"]["backlog"]:
        for t in b["targets"]:
            backlog.setdefault(t, []).append(b)
    for s in cases["scenarios"]:
        d = defaults[s["id"]]
        items = backlog.get(s["id"], [])
        best = min((_priority_rank(b["priority"]) for b in items), default=None)
        status = d["status"]
        if s["id"] in linked:
            status = "implemented"
        elif status == "design_only" and items:
            status = "planned"
        s["factory"] = {"status": status, "families": linked.get(s["id"], []), "reason": d["reason"],
                        "reason_key": d["reason_key"], "backlog": [b["id"] for b in items],
                        "priority": f"P{best}" if best is not None else None}
    return cases


def build(root: Path) -> dict[str, Any]:
    """The cases.yaml content that CI expects for the repository at `root`."""
    cases = extract((root / CATALOGUE).read_text(encoding="utf-8"))
    return merge(cases, yamlio.load(root / FACTORY_STATUS), links(root))


def generate(root: Path) -> Path:
    """Regenerate safety_case/cases.yaml from the catalogue, the defaults and the manifests."""
    path = root / CASES
    yamlio.dump_file(path, build(root))
    return path


def _ids(cases: dict[str, Any]) -> list[str]:
    rows = [*cases.get("claims", []), *cases.get("topics", []), *cases.get("scenarios", [])]
    rows += [r for v in (cases.get("other") or {}).values() for r in v]
    return [r["id"] for r in rows]


def check(root: Path) -> list[str]:
    """Problems (empty = OK): duplicate/missing/unknown IDs in cases.yaml, or cases.yaml != build(root)."""
    expected = build(root)
    actual = yamlio.load(root / CASES)
    problems: list[str] = []
    ids = _ids(actual)
    counts: dict[str, int] = {}
    for i in ids:
        counts[i] = counts.get(i, 0) + 1
    problems += [f"{CASES}: ID {i} appears {n} times" for i, n in sorted(counts.items()) if n > 1]
    want = set(_ids(expected))
    problems += [f"{CASES}: ID {i} from {CATALOGUE} is missing" for i in sorted(want - set(counts))]
    problems += [f"{CASES}: ID {i} is not in {CATALOGUE}" for i in sorted(set(counts) - want)]
    if actual != expected:
        problems.append(f"{CASES} is not the generated content; run `python -m src safety-case generate`")
    return problems


# ---------------------------------------------------------------- report

STATUS_JA = {"implemented": "実装済み", "planned": "計画中", "design_only": "設計のみ", "out_of_scope": "対象外"}


def _md(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def _latest_evidence(root: Path) -> dict[str, dict[str, Any]]:
    """Family -> its evidence/index.jsonl record with the highest seq."""
    path = root / EVIDENCE_INDEX
    latest: dict[str, dict[str, Any]] = {}
    if not path.exists():
        return latest
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rec = json.loads(line)
            if rec["family"] not in latest or rec["seq"] > latest[rec["family"]]["seq"]:
                latest[rec["family"]] = rec
    return latest


def gates_for(root: Path, families: list[str]) -> list[str]:
    """Gate levels that apply to the families: profile/gates.yaml profiles[<manifest gates_profile>].levels."""
    profiles = yamlio.load(root / GATES)["profiles"]
    mans = manifests(root)
    levels: set[str] = set()
    for f in families:
        name = mans[f]["gates_profile"]
        if name not in profiles:
            raise CatalogueError(f"{f}: gates_profile '{name}' is not in {GATES}")
        levels.update(profiles[name]["levels"])
    return sorted(levels)


def render(root: Path) -> str:
    cases = build(root)
    scenarios = cases["scenarios"]
    evidence = _latest_evidence(root)
    mans = manifests(root)
    lines = ["# Safety case カバレッジ（シナリオ行 × Scenario Factory）", "",
             f"`python -m src safety-case report` が `{CATALOGUE}`、`{FACTORY_STATUS}`、`library/**/manifest.yaml`、"
             f"`{GATES}`、`{EVIDENCE_INDEX}` から生成する。手で編集しない。", "",
             "状態: 実装済み = ライブラリの manifest の `safety_case:` が参照している行。計画中 = §6.1 のバックログにあり、"
             "esmini の交通流レベルで実装できる行。設計のみ = esmini で実装できるがファミリーもバックログもない行。"
             "対象外 = esmini（交通流・理想知覚）では証拠にならない行（センサシミュレーション、HIL、トラック、規制手続き）。", "",
             "## 1. グループ別の件数", "",
             "| グループ | " + " | ".join(STATUS_JA[s] for s in STATUSES) + " | 計 |",
             "|---|" + "---:|" * (len(STATUSES) + 1)]
    groups = sorted({s["group"] for s in scenarios})
    for g in [*groups, None]:
        rows = [s for s in scenarios if g is None or s["group"] == g]
        counts = [sum(1 for s in rows if s["factory"]["status"] == st) for st in STATUSES]
        label = g if g else "**計**"
        lines.append(f"| {label} | " + " | ".join(str(c) for c in counts) + f" | {len(rows)} |")

    lines += ["", "## 2. 実装済みの行", "",
              "証拠の状態: covered = ファミリーの実行記録が `evidence/index.jsonl` にある。partial = ファミリーはあるが実行記録がない。", "",
              "| ID | 機能シナリオ | ファミリー | ゲート | 証拠 | 最新の実行記録 |", "|---|---|---|---|---|---|"]
    implemented = [s for s in scenarios if s["factory"]["status"] == "implemented"]
    for s in implemented:
        fams = s["factory"]["families"]
        recs = [evidence[f] for f in fams if f in evidence]
        latest = ", ".join(f"{r['request_id']}（seq {r['seq']}、manifest {r['manifest_sha256'][:12]}）" for r in recs)
        profiles = ", ".join(sorted({mans[f]["gates_profile"] for f in fams}))
        lines.append(f"| {s['id']} | {_md(s['title'])} | {', '.join(fams)} | {profiles}: {', '.join(gates_for(root, fams))}"
                     f" | {'covered' if len(recs) == len(fams) else 'partial'} | {latest or '—'} |")
    if not implemented:
        lines.append("| — | — | — | — | — | — |")

    lines += ["", "## 3. 計画中の行（§6.1 バックログの優先度順）", "",
              "| 優先度 | バックログ | ID | 機能シナリオ |", "|---|---|---|---|"]
    planned = sorted((s for s in scenarios if s["factory"]["status"] == "planned"),
                     key=lambda s: (s["factory"]["priority"], s["factory"]["backlog"][0], s["id"]))
    for s in planned:
        lines.append(f"| {s['factory']['priority']} | {', '.join(s['factory']['backlog'])} | {s['id']} | {_md(s['title'])} |")

    for status, heading in (("design_only", "4. 設計のみの行（理由別）"), ("out_of_scope", "5. 対象外の行（理由別）")):
        lines += ["", f"## {heading}"]
        rows = [s for s in scenarios if s["factory"]["status"] == status]
        for key in sorted({s["factory"]["reason_key"] for s in rows}):
            sel = [s for s in rows if s["factory"]["reason_key"] == key]
            lines += ["", f"### {key}（{len(sel)} 行）", "", f"理由: {sel[0]['factory']['reason']}", "",
                      "| ID | 機能シナリオ | バックログ |", "|---|---|---|"]
            for s in sel:
                bl = ", ".join(s["factory"]["backlog"])
                lines.append(f"| {s['id']} | {_md(s['title'])} | {f'{bl}（{s['factory']['priority']}）' if bl else '—'} |")

    lines += ["", f"## 6. 【未確認】の項目（{CATALOGUE} §7.1）", "", "| ID | 区分 | 項目 |", "|---|---|---|"]
    for u in cases["other"]["unverified"]:
        lines.append(f"| {u['id']} | {_md(u['category'])} | {_md(u['text'])} |")
    return "\n".join(lines) + "\n"


def report(root: Path) -> int:
    """Write coverage/safety_case.md; returns the process exit code (0)."""
    path = root / REPORT
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render(root), encoding="utf-8")
    return int(exits.OK)
