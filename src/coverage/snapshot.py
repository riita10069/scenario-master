"""Deterministic snapshots coverage/<family>.json and coverage/SUMMARY.md (Japanese) from committed data.

The freshness reference date is derived from committed data (coverage.freshness.as_of_from), never the wall
clock, so CI can regenerate the snapshot byte for byte.
"""
import json
from datetime import date
from pathlib import Path

from src.common.paths import ROOT, family_name
from src.coverage import engine, freshness
from src.coverage.holes import holes

COVERAGE_DIR = "coverage"


def family_snapshot(family: str, gates: dict, as_of: date | None = None) -> dict:
    tab = engine.family_coverage(family, gates)
    evals = engine.evaluations(family)
    reg = freshness.registry()
    day = as_of or freshness.as_of_from(evals, reg)
    fresh = freshness.cell_freshness(tab["cells"], evals, reg, day, gates)
    return {"family": family, **tab, "as_of": day.isoformat(), "freshness": fresh, "holes": holes(tab["cells"]),
            "stale_cells": sum(f["stale"] for f in fresh)}


def _summary_md(snaps: list[dict]) -> str:
    out = ["# カバレッジ サマリー", "",
           "有効な具体シナリオ（AI が試験として意味ありと判定し、人が承認したもの）のみ計上。重み = 暴露重み（manifest.yaml exposure、【仮定】の合成値）"
           "× 危険度重み（AI が付けた期待クラスの構成、gates.yaml coverage.classes、【仮定】）。", ""]
    for s in snaps:
        sm = s["summary"]
        fresh = {f["label"]: f for f in s["freshness"]}
        out += [f"## {s['family']}（主指標 `{s['cover']}`、目標 {s['target']} 件/セル、基準日 {s['as_of']}）", "",
                f"- 重み付きカバレッジ **{sm['weighted'] * 100:.1f}%**（重みなし {sm['unweighted'] * 100:.1f}%、"
                f"目標達成 {sm['cells_full']}/{sm['cells']} セル）",
                f"- 鮮度: 陳腐化セル {s['stale_cells']} 件（最新ビルド {s['freshness'][0]['latest_build'] if s['freshness'] else '—'}）",
                f"- 暴露重みの前提: {s['exposure_assumption']}", "",
                "| セル | 有効 | 目標 | 重み | 最終評価ビルド | 評価日 | 陳腐化 |", "|---|---|---|---|---|---|---|"]
        for c in s["cells"]:
            f = fresh[c["label"]]
            hits = c["hits"] if c["in_space"] else "範囲外"
            out.append(f"| {c['label']} | {hits} | {c['target']} | {c['weight']:.3g} | "
                       f"{f['last_evaluated_build'] or '—'} | {f['last_evaluated_at'] or '—'} | {'はい' if f['stale'] else '—'} |")
        out += ["", "### 穴（重み × 不足件数の降順）", ""]
        out += [f"{i}. {h['label']}: {h['hits']}/{h['target']}（不足 {h['missing']}、優先度 {h['priority']:g}）"
                for i, h in enumerate(s["holes"], start=1)] or ["- なし"]
        out.append("")
    return "\n".join(out)


def write(gates: dict) -> list[Path]:
    """Write every family snapshot and SUMMARY.md; returns the written paths."""
    d = ROOT / COVERAGE_DIR
    d.mkdir(exist_ok=True)
    snaps = [family_snapshot(f, gates) for f in engine.families()]
    paths = []
    for s in snaps:
        p = d / f"{family_name(s['family'])}.json"
        p.write_text(json.dumps(s, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        paths.append(p)
    md = d / "SUMMARY.md"
    md.write_text(_summary_md(snaps), encoding="utf-8")
    return [*paths, md]
