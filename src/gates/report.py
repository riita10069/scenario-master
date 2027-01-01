"""report.md (Japanese, for the agent and reviewers) from report.json."""
STATUS_JA = {"ok": "合格", "rejected": "汎用ゲート不合格（AI が修正）", "needs_human": "要人間判断（ポリシー）",
             "ai_escalated": "要人間判断（AI が自信なし）"}
VERDICT_JA = {"REGRESSION_SUSPECTED": "回帰の疑いあり", "NO_REGRESSION": "回帰なし", "INSUFFICIENT": "データ不足"}
LEVEL_JA = {"L0": "構文（A社プロファイル + ANTLR）", "L1": "空間（地図への配置・到達可能性・重複）",
            "L2": "XML 生成 + XSD 検証", "L3": "実行の健全性（シミュレータ・物理）", "L4": "ライブラリ整合・カバレッジ差分"}
RESULT_JA = {"pass": "合格", "fail": "**不合格**"}
CONFIDENCE_JA = {"high": "高", "medium": "中", "low": "低"}


def _f(v: float | None, fmt: str = "{:.1f}") -> str:
    return "—" if v is None else fmt.format(v)


def summary(r: dict) -> list[str]:
    """The 5-line summary block at the top of report.md."""
    c, reg, ai = r["counts"], r["regression"], r["ai"]
    fb = sum(x["baseline"]["fail"] for x in reg["cells"])
    fc = sum(x["candidate"]["fail"] for x in reg["cells"])
    cov = r["coverage"]
    before = {x["label"]: x for x in cov["before"]}
    after = {x["label"]: x for x in cov["after"]}
    req = [after[label] for label in cov["requested"] if label in after]
    return ["## サマリー",
            f"1. 回帰判定（AI）: **{reg['verdict']}**（{VERDICT_JA[reg['verdict']]}、{reg['baseline']} → {reg['candidate']}）"
            f"／確信度 {CONFIDENCE_JA[ai['confidence']]}" + ("／**人の判断を求めています**" if ai["needs_human"] else ""),
            f"2. 分類: **{r['class']}** / 結果: {STATUS_JA[r['status']]}（exit {r['exit_code']}、試行 {r['attempt']}/{r['max_attempts']}）",
            f"3. 件数: 生成 {c['generated']} / 汎用ゲートで除外 {c['discarded_by_gates']} / AI が意味なしと判定 "
            f"{c['meaningless']} / SUT 評価 {c['evaluated']} / ライブラリ追加 {c['valid']}",
            f"4. SUT が期待に反した件数（AI 判定）: {reg['baseline']} {fb} 件 → {reg['candidate']} {fc} 件",
            f"5. カバレッジ（要求 {len(req)} セル）: 有効 {sum(before.get(x['label'], {}).get('hits', 0) for x in req)} → "
            f"{sum(x['hits'] for x in req)} 件 / 目標 {sum(x['target'] for x in req)} 件、重み付き "
            f"{cov['weighted_before'] * 100:.1f}% → {cov['weighted_after'] * 100:.1f}%"]


def markdown(r: dict) -> str:
    reg = r["regression"]
    out = [f"# シナリオ生成レポート {r['id']}", "", *summary(r), "",
           f"- 依頼: Issue #{r['issue']} / 種別: `{r['kind']}` / 起点: `{r['source_type']}` / 要約: {r['summary']}",
           f"- 安全論証: {', '.join(r['safety_case']) or '—'}"]
    if r["filters"]:
        out.append("- 要求の副次軸（生成フィルタ）: " + ", ".join(f"{k} {v}" for k, v in r["filters"].items()))
    if r["diff"]:
        out += ["", "## 論理空間の変更（承認済み base との差分）", *(f"- {d}" for d in r["diff"])]
    out += ["", "## 汎用ゲート（ファミリーによらない機械の検査）",
            "| レベル | 内容 | 判定数 | 不合格 | 警告 |", "|---|---|---|---|---|"]
    out += [f"| {x['level']} | {LEVEL_JA[x['level']]} | {x['checked']} | {x['failed']} | {x['warnings']} |" for x in r["levels"]]
    if r["gate_failures"]:
        out += ["", "| 具体 | 検査 | 内容 |", "|---|---|---|"]
        out += [f"| {x['concrete_id'] or '—'} | {x['level']} {x['check']} | {x['detail']} |" for x in r["gate_failures"]]
    out += ["", "## AI の判定 1: 試験として意味があるか（SUT の結果を見る前、validity.yaml）",
            "| 具体 | セル | パラメータ | 判定 | 期待クラス | 理由 | 基準ドライバー |", "|---|---|---|---|---|---|---|"]
    for j in r["judgements"]:
        ref = j["reference"]
        params = ", ".join(f"{k}={v}" for k, v in j["params"].items()) or "（承認済み）"
        out.append(f"| {j['id']} | {j['cell']} | {params} | {'意味あり' if j['meaningful'] else '**意味なし**'} | "
                   f"{('`' + j['class'] + '`') if j['class'] else '—'} | {j['reason']} | "
                   f"{'衝突' if ref['collision'] else '回避'}（最小車間 {_f(ref['min_gap_m'])} m） |")
    out += ["", "## AI の判定 2: SUT の合否（verdict.yaml）",
            f"| 具体 | 期待クラス | {reg['baseline']} | {reg['candidate']} | {reg['candidate']} の理由 |", "|---|---|---|---|---|"]
    classes = {c["id"]: c["class"] for c in r["concretes"]}
    for cid in sorted(classes):
        b, c = r["sut"][reg["baseline"]][cid], r["sut"][reg["candidate"]][cid]
        out.append(f"| {cid} | `{classes[cid]}` | {RESULT_JA[b['result']]}（{'衝突' if b['collision'] else '回避'}） | "
                   f"{RESULT_JA[c['result']]}（{'衝突' if c['collision'] else '回避'}） | {c['reason']} |")
    out += ["", f"## 回帰判定（AI、{reg['baseline']} → {reg['candidate']}）", f"- 全体: **{reg['verdict']}** — {reg['reason']}",
            "", "| セル | 件数 | 不合格 (基準 → 候補) | 最小車間 m | 最小 TTC s | AI の判定 |", "|---|---|---|---|---|---|"]
    for x in reg["cells"]:
        b, c, ai = x["baseline"], x["candidate"], x["ai"] or {}
        out.append(f"| {x['cell']} | {x['n']} | {b['fail']} → {c['fail']} | {_f(b['min_gap_m'])} → {_f(c['min_gap_m'])} | "
                   f"{_f(b['min_ttc_s'], '{:.2f}')} → {_f(c['min_ttc_s'], '{:.2f}')} | "
                   f"{ai.get('verdict', '—')}: {ai.get('reason', '')} |")
    cov = r["coverage"]
    before = {x["label"]: x for x in cov["before"]}
    out += ["", "## カバレッジ（意味ありと判定され、承認された具体シナリオのみ計上）",
            "| セル | 前 | 後 | 目標 |", "|---|---|---|---|"]
    out += [f"| {x['label']} | {before.get(x['label'], {}).get('hits', 0)} | {x['hits']} | {x['target']} |"
            for x in cov["after"] if x["label"] in cov["requested"]]
    out += ["", "## 証拠", "- AI が書いたファイル（sha256 は manifest.json の inputs）: `validity.yaml`、`verdict.yaml`、"
            "`request.yaml`、`rationale.md`",
            "- 機械が出した事実: `facts.json`、`sut_facts.json`、`gates/L0–L4.json`、`kpis/`、`birdseye/`",
            f"- AI が見たもの（verdict）: {', '.join(r['ai']['looked_at'])}"]
    return "\n".join(out) + "\n"
