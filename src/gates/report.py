"""report.md (Japanese, for the agent and reviewers) from report.json; port of factory/report.py plus the L0–L6 table."""
from src.gates.classes import CLASS_EXPECTATION

STATUS_JA = {"ok": "合格", "gate_rejected": "ゲート不合格", "needs_human": "要人間判断 (needs_human)",
             "disagreement": "L3/L5 不一致（要人間判断）"}
VERDICT_JA = {"REGRESSION_SUSPECTED": "回帰の疑いあり", "NO_REGRESSION": "回帰なし", "INSUFFICIENT": "データ不足"}
LEVEL_JA = {"L0": "構文（A社プロファイル + ANTLR）", "L1": "接地・区間演算・事前 F チェック", "L2": "XML 生成 + XSD 検証",
            "L3": "passive 走行の意図チェック", "L4": "反実仮想（割り込みなし）", "L5": "鳥瞰図の視覚監査",
            "L6": "ライブラリ整合性・カバレッジ差分"}
NEXT_JA = {
    0: "ゲート合格。`python -m src publish {id}` で PR を作成できます。",
    1: "棄却された具体シナリオの物理的な不成立理由を読み、論理空間 (DSL) にその不成立を事前に除外する"
       "実現可能性制約 keep(...) を追加して再実行してください。要求セルの範囲を狭める変更はポリシー違反 (exit 2) です。",
    2: "ポリシー違反のため自動修正を止め、人間の判断を仰いでください (needs_human)。",
    4: "L3（軌跡の決定的判定）と L5（鳥瞰図の視覚監査）が食い違いました。人間が鳥瞰図と L3 の判定を確認してください (needs_human)。",
}


def _f(v: float | None, fmt: str = "{:.1f}") -> str:
    return "—" if v is None else fmt.format(v)


def summary(r: dict) -> list[str]:
    """The 5-line summary block at the top of report.md."""
    c = r["counts"]
    reg = r.get("regression")
    verdict = (f"**{r['verdict']}**（{VERDICT_JA[r['verdict']]}、{reg['baseline']} → {reg['candidate']}）" if r.get("verdict")
               else f"—（{STATUS_JA[r['status']]}のため SUT 未評価）")
    cells = [x for x in (reg or {}).get("cells", []) if "baseline" in x]
    if cells:
        fb, fc = sum(x["baseline"]["fail"] for x in cells), sum(x["candidate"]["fail"] for x in cells)
        by = {k: (sum(x["baseline"]["fail_by_class"][k] for x in cells), sum(x["candidate"]["fail_by_class"][k] for x in cells))
              for k in cells[0]["baseline"]["fail_by_class"]}
        fail = f"{reg['baseline']} {fb} 件 → {reg['candidate']} {fc} 件（" + ", ".join(
            f"{k} {b}→{n}" for k, (b, n) in by.items()) + "）"
    else:
        fail = "—"
    cov = r.get("coverage")
    line5 = "5. カバレッジ: —（ポリシー違反のため要求セルを評価していません）"
    if cov and cov["requested"]:
        before = {x["label"]: x for x in cov["before"]}
        req = [x for x in cov["after"] if x["label"] in cov["requested"]]
        hb = sum(before[x["label"]]["hits"] for x in req if x["label"] in before and before[x["label"]]["in_space"])
        ha, tgt = sum(x["hits"] for x in req), sum(x["target"] for x in req)
        line5 = (f"5. カバレッジ（要求 {len(req)} セル）: 有効 {hb} → {ha} 件 / 目標 {tgt} 件、重み付き "
                 f"{cov['weighted_before'] * 100:.1f}% → {cov['weighted_after'] * 100:.1f}%")
    return ["## サマリー",
            f"1. 回帰判定: {verdict}",
            f"2. 分類: **{r['class']}** / 結果: {STATUS_JA[r['status']]}（exit {r['exit_code']}、試行 {r['attempt']}/{r['max_attempts']}）",
            f"3. 件数: 生成 {c['generated']} / 棄却 {c['rejected']}（うちシミュレーション前 {c['discarded_pre_sim']}）/ 有効 {c['valid']}",
            f"4. 期待値違反 (FAIL): {fail}",
            line5]


def _levels(r: dict) -> list[str]:
    out = ["", "## ゲート L0–L6", "| レベル | 内容 | 判定数 | 不合格 | 警告 | 状態 | 備考 |", "|---|---|---|---|---|---|---|"]
    for lv in r["levels"]:
        out.append(f"| {lv['level']} | {LEVEL_JA[lv['level']]} | {lv['checked']} | {lv['failed']} | {lv['warnings']} | "
                   f"{lv['status']} | {lv['note'] or '—'} |")
    return out


def _gate_failures(r: dict) -> list[str]:
    rows = [x for x in r["gate_failures"] if x["concrete_id"] is None]
    if not rows:
        return []
    out = ["", "## 空間・ライブラリ単位の不合格 / 警告", "| レベル | チェック | 判定 | 詳細 | 根拠 |", "|---|---|---|---|---|"]
    out += [f"| {x['level']} | {x['check']} | {x['verdict']} | {x['detail']} | {x['source']} |" for x in rows]
    return out


def markdown(r: dict) -> str:
    out = [f"# シナリオ生成レポート {r['id']}", "", *summary(r), "",
           f"- 依頼: Issue #{r['issue']} / 種別: `{r['kind']}` / 起点: `{r['source_type']}` / 要約: {r['summary']}"]
    if r["filters"]:
        out.append("- 要求の副次軸（生成時のフィルタ。目標とカバレッジは主指標セルに射影）: "
                   + ", ".join(f"{k} {v}" for k, v in r["filters"].items()))
    if r["safety_case"]:
        out.append(f"- 安全論証: {', '.join(r['safety_case'])}")
    out += ["", "## 論理空間の変更（承認済み base との差分）"]
    out += [f"- {d}" for d in r["diff"]] or ["- 変更なし（承認済み空間の範囲内）"]
    if r["policy_violations"]:
        out += ["", "## ポリシー違反"] + [f"- {v}" for v in r["policy_violations"]]
    out += _levels(r)
    out += _gate_failures(r)
    if r["cells"]:
        c = r["counts"]
        out += ["", "## 生成と判定",
                f"生成 {c['generated']} 件（DSL 制約で事前除外 {c['excluded_by_constraint']} 件）→ シミュレーション前に棄却 "
                f"{c['discarded_pre_sim']} 件 → passive シミュレーション {c['simulated']} 件 → 棄却合計 {c['rejected']} 件 / "
                f"有効 {c['valid']} 件", "",
                "| 要求セル | 必要数 | 生成 | 制約で事前除外 | 棄却 | 有効 |", "|---|---|---|---|---|---|"]
        out += [f"| {s['label']} | {s['wanted']} | {s['generated']} | {s['excluded_by_constraint']} | {s['rejected']} | {s['valid']} |"
                for s in r["cells"]]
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
            ref_txt = (f"衝突 (相対 {(ref['impact_speed_mps'] or 0.0) * 3.6:.1f} km/h)" if ref["collision"]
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
        before = {x["label"]: x for x in cov["before"]}
        out += ["", "## カバレッジ（有効な具体シナリオのみ計上、主指標 1 行 = 1 セル）",
                f"重み付きカバレッジ {cov['weighted_before'] * 100:.1f}% → {cov['weighted_after'] * 100:.1f}%"
                "（重み = 暴露【仮定】× 危険度、coverage/SUMMARY.md 参照）", "",
                "| セル | 変更前 | 変更後 | 目標 | 重み | 要求 |", "|---|---|---|---|---|---|"]
        for x in cov["after"]:
            mark = "●" if x["label"] in cov["requested"] else ""
            b = before.get(x["label"])
            prev = b["hits"] if b and b["in_space"] else "範囲外"
            out.append(f"| {x['label']} | {prev} | {x['hits']} | {x['target']} | {x['weight']:.3g} | {mark} |")
        out.append("変更前は承認済み base の具体シナリオを現在のセルに再分類した値。「範囲外」は base の論理空間の外のセル。")
    l5 = r["l5"]
    out += ["", "## L5 視覚監査",
            f"- 状態: `{l5['status']}`（対象 {len(l5['selected'])} 件: {', '.join(l5['selected']) or '—'}）"]
    if l5["status"] != "done":
        out.append("- L5 は実行されていません。out_of_range の要求では CI の verify が L5 記録の欠落を不合格にします。")
    if l5["disagreements"]:
        out.append(f"- **L3/L5 不一致**: {', '.join(l5['disagreements'])}")
    out += ["", "## 次のアクション", NEXT_JA[r["exit_code"]].format(id=r["id"])]
    out += ["", "## エビデンス"] + [f"- `{e}`" for e in r["evidence"]]
    out += ["", "## 試行履歴", "| 試行 | exit | 状態 |", "|---|---|---|"]
    out += [f"| {a['attempt']} | {a['exit_code']} | {STATUS_JA[a['status']]} |" for a in r["attempts"]]
    return "\n".join(out) + "\n"
