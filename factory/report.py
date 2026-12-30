"""report.json (machine-readable, deterministic) and report.md (Japanese, for the agent and reviewers)."""
import json
from pathlib import Path

from .gate import CLASS_EXPECTATION

STATUS_JA = {"ok": "合格", "gate_rejected": "ゲート不合格", "needs_human": "要人間判断 (needs_human)"}
VERDICT_JA = {"REGRESSION_SUSPECTED": "回帰の疑いあり", "NO_REGRESSION": "回帰なし", "INSUFFICIENT": "データ不足"}
NEXT_JA = {
    0: "ゲート合格。`python -m factory publish {id}` で PR を作成できます。",
    1: "棄却された具体シナリオの物理的な不成立理由を読み、論理空間 (DSL) にその不成立を事前に除外する"
       "実現可能性制約 keep(...) を追加して再実行してください。要求セルの範囲を狭める変更はポリシー違反 (exit 2) です。",
    2: "ポリシー違反のため自動修正を止め、人間の判断を仰いでください (needs_human)。",
}


def _f(v, fmt="{:.1f}"):
    return "—" if v is None else fmt.format(v)


def write_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def markdown(r):
    out = [f"# シナリオ生成レポート {r['id']}", "",
           f"- 依頼: Issue #{r['issue']} / 種別: `{r['kind']}` / 分類: **{r['class']}**",
           f"- 結果: **{STATUS_JA[r['status']]}（exit {r['exit_code']}）** / 試行 {r['attempt']}/{r['max_attempts']}",
           f"- 要約: {r['summary']}"]
    if r.get("verdict"):
        out.append(f"- 回帰判定 ({r['regression']['baseline']} → {r['regression']['candidate']}): "
                   f"**{r['verdict']}**（{VERDICT_JA[r['verdict']]}）")
    out += ["", "## 論理空間の変更（承認済み base との差分）"]
    out += [f"- {d}" for d in r["diff"]] or ["- 変更なし（承認済み空間の範囲内）"]
    if r["policy_violations"]:
        out += ["", "## ポリシー違反"] + [f"- {v}" for v in r["policy_violations"]]
    if r["cells"]:
        c = r["counts"]
        out += ["", "## 生成と判定",
                f"生成 {c['generated']} 件（DSL 制約で事前除外 {c['excluded_by_constraint']} 件）→ ゲート事前判定で棄却 "
                f"{c['discarded_pre_sim']} 件 → passive シミュレーション {c['simulated']} 件 → 棄却合計 {c['rejected']} 件 / "
                f"有効 {c['valid']} 件", "",
                "| 要求セル | 必要数 | 生成 | 制約で事前除外 | 棄却 | 有効 | DSL 上到達可能な範囲（セル 4 分割） |",
                "|---|---|---|---|---|---|---|"]
        for s in r["cells"]:
            span = "; ".join(f"{k}: {v}" for k, v in s["reachable_span"].items())
            out.append(f"| {s['label']} | {s['wanted']} | {s['generated']} | {s['excluded_by_constraint']} | "
                       f"{s['rejected']} | {s['valid']} | {span} |")
    if r["rejected"]:
        out += ["", "## ゲートで棄却された具体シナリオ（DISCARD、カバレッジに計上しない）",
                "| ID | パラメータ | 不合格チェック | 物理的な詳細 |", "|---|---|---|---|"]
        for x in r["rejected"]:
            params = ", ".join(f"{k}={v}" for k, v in x["params"].items())
            out.append(f"| {x['id']} | {params} | {', '.join(x['failed'])} | {'<br>'.join(x['details'])} |")
    if r["concretes"]:
        out += ["", "## 有効な具体シナリオと期待値クラス（R157 §5.2.5.2 (a)(b)(c) と基準ドライバー）",
                "| ID | パラメータ | 導出値 | クラス | (b) 可視時間 | (c) TTC_LaneIntrusion | 基準ドライバー |",
                "|---|---|---|---|---|---|---|"]
        for x in r["concretes"]:
            params = ", ".join(f"{k}={v}" for k, v in x["params"].items())
            derived = ", ".join(f"{k}={v}" for k, v in x["derived"].items())
            ref = x["reference"]
            ref_txt = (f"衝突 (相対 {ref['impact_speed_mps'] * 3.6:.1f} km/h)" if ref["collision"]
                       else f"回避 (最小車間 {_f(ref['min_gap_m'])} m)")
            out.append(f"| {x['id']} | {params} | {derived} | `{x['class']}` | {x['r157']['b']} | {x['r157']['c']} | {ref_txt} |")
        out += ["", "| クラス | 期待値 | 根拠 |", "|---|---|---|"]
        out += [f"| `{k}` | {exp} | {src} |" for k, (exp, src) in CLASS_EXPECTATION.items()]
    reg = r.get("regression")
    if reg:
        b, c = reg["baseline"], reg["candidate"]
        out += ["", f"## 回帰判定（{b} → {c}、要求セルごと・最悪値）",
                f"| セル | 件数 | クラス内訳 r157/cc/unprev | FAIL ({b} → {c}) | 判定 | 最小車間 m | 最小車間時間 s | "
                f"最小 TTC s | 理由 |", "|---|---|---|---|---|---|---|---|---|"]
        for x in reg["cells"]:
            k = x["classes"]
            mix = f"{k['preventable_r157']}/{k['cc_driver']}/{k['unpreventable']}"
            if x["verdict"] == "INSUFFICIENT":
                out.append(f"| {x['cell']} | {x['n']} | {mix} | — | {x['verdict']} | — | — | — | {'; '.join(x['reasons'])} |")
                continue
            bb, cc = x["baseline"], x["candidate"]
            out.append(f"| {x['cell']} | {x['n']} | {mix} | {bb['fail']} → {cc['fail']} | **{x['verdict']}** | "
                       f"{_f(bb['min_gap_m'])} → {_f(cc['min_gap_m'])} | "
                       f"{_f(bb['min_thw_s'], '{:.2f}')} → {_f(cc['min_thw_s'], '{:.2f}')} | "
                       f"{_f(bb['min_ttc_s'], '{:.2f}')} → {_f(cc['min_ttc_s'], '{:.2f}')} | "
                       f"{'; '.join(x['reasons']) or '—'} |")
        out += ["", "FAIL = クラスの期待値違反（preventable_r157 / cc_driver で衝突、unpreventable で衝突速度が基準ドライバー超過）。"
                "最小 TTC の「—」は割り込み後に Ego が接近しなかった（先に減速した）ことを示します。"]
        arts = sum(x.get(s, {}).get("artefacts", 0) for x in reg["cells"] for s in ("baseline", "candidate"))
        if arts:
            out.append(f"注意: SUT 実行でシミュレータ異常 (F11) を {arts} 件検出（判定には使わずフラグのみ）。")
    cov = r.get("coverage")
    if cov:
        before = {x["label"]: x["hits"] for x in cov["before"]}
        out += ["", "## カバレッジ（有効な具体シナリオのみ計上）", "| セル | 変更前 | 変更後 | 目標 | 要求 |",
                "|---|---|---|---|---|"]
        for x in cov["after"]:
            mark = "●" if x["label"] in cov["requested"] else ""
            out.append(f"| {x['label']} | {before.get(x['label'], '範囲外')} | {x['hits']} | {x['target']} | {mark} |")
    space = r.get("approved_space")
    if space:
        out += ["", "## 承認済み空間への影響"]
        cl = space.get("cleanup")
        if cl:
            out.append(f"- 追加された制約は、要求セル以外の既存承認空間 {cl['cells']} セル中 **{cl['cells_cleaned']} セル**で、"
                       f"これまで隠れていた不成立の組合せも事前に除外します（承認空間から抽出した {cl['sampled']} 件のうち "
                       f"ゲート不合格 {cl['invalid']} 件中 {cl['invalid_excluded']} 件を除外、合格 {cl['valid']} 件中 "
                       f"{cl['valid_excluded']} 件も除外）。")
        ex = space["existing_outside"]
        out.append(f"- 既存の承認済み具体シナリオ {ex['total']} 件中 {len(ex['ids'])} 件が新しい論理空間の制約外です"
                   + (f"（{', '.join(ex['ids'])}）。" if ex["ids"] else "。"))
    out += ["", "## 次のアクション", NEXT_JA[r["exit_code"]].format(id=r["id"])]
    if r["evidence"]:
        out += ["", "## エビデンス"] + [f"- `evidence/{e}`" for e in r["evidence"]]
    out += ["", "## 試行履歴", "| 試行 | exit | 状態 |", "|---|---|---|"]
    out += [f"| {a['attempt']} | {a['exit_code']} | {STATUS_JA[a['status']]} |" for a in r["attempts"]]
    return "\n".join(out) + "\n"
