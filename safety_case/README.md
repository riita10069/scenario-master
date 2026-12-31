# safety_case/ — 安全論証カタログと Scenario Factory の接続

このディレクトリは安全部門の管理対象です（CODEOWNERS で承認を強制）。

| ファイル | 役割 | 誰が書くか |
|---|---|---|
| `CATALOGUE.md` | A社の safety case が網羅すべき論点とシナリオ空間のカタログ（正本）。G・T・S-*・ODD・BC・W・AP・CV・TC・B・RD・C・EX・P・UL の各 ID 行と §7.1 の【未確認】一覧 | 安全部門（人） |
| `factory_status.yaml` | シナリオ行ごとの Factory の既定状態（`design_only` / `out_of_scope`）と理由 | 安全部門（人） |
| `cases.yaml` | 機械可読の行一覧。`CATALOGUE.md` から抽出し、既定状態・バックログ・ライブラリの紐付けを合成したもの | `src`（生成物。手で編集しない） |

## つながり

```
CATALOGUE.md ──extract()──┐
factory_status.yaml ──────┼─ build() ─→ cases.yaml ──→ L6（manifest の safety_case: の ID 検査）
CATALOGUE.md §6.1 B-xx ───┤                 │
library/**/manifest.yaml ─┘                 └─ report() ─→ coverage/safety_case.md
  safety_case: [S-HW-03, …]                       ↑
  gates_profile: a-sha-highway-v0 ─→ profile/gates.yaml profiles.<名前>.levels（適用ゲート）
evidence/index.jsonl（ファミリーの最新の実行記録）──┘
```

- **カタログ → cases.yaml。** `src/coverage/safety_case.py` の `extract()` は、表の見出し行で表の種類を判定し、ID 行をすべて取り出します。「同上」のセルは同じ表の直前の行の値に置き換えます。【推定】を含む行は `certainty: estimate` になります。見出しの分からない表に ID 行があるとき、同じ ID が 2 回出るとき、バックログの「対象行」が読めないときはエラーです。
- **Factory の状態**（`scenarios[].factory.status`）は、次の順で決まります。
  1. `implemented`: ライブラリのファミリーの `manifest.yaml` の `safety_case:` が参照している行。手で書くことはできません（`factory_status.yaml` に書くとエラー）。
  2. `planned`: 既定が `design_only` で、§6.1 のバックログ（B-01〜B-20）が対象とする行。`priority` はバックログの最も高い優先度です。
  3. `design_only` / `out_of_scope`: `factory_status.yaml` の既定値。`out_of_scope` の行はバックログにあっても `out_of_scope` のままです（バックログ ID と優先度は記録されます）。
- **既定値の根拠**は §5.2（シナリオ行 → 試験手段）、§6.3（esmini で扱えないケース）、§6.5（Factory では証明できないこと）です。esmini は交通流レベル（知覚は理想）の実行器なので、S-PD はセンサシミュレーション、S-VM は車両運動モデルとトラック、S-FL は HIL・故障注入、S-HM は運転者・HMI（トラック、ドライビングシミュレータ）、プロセス系の行は解析・監査・規制手続きが要り、`out_of_scope` です。
- **適用ゲート**は、manifest の `gates_profile` を `profile/gates.yaml` の `profiles` で引いた `levels` です。
- **証拠**は `evidence/index.jsonl` のファミリーごとの最新記録（seq 最大）です。記録があれば covered、なければ partial と表示します。

## コマンド

```sh
python -m src safety-case generate   # cases.yaml を再生成する
python -m src safety-case check      # CI: cases.yaml が生成結果と一致し、全 ID がちょうど 1 回ずつあること
python -m src safety-case report     # coverage/safety_case.md を書く
```

CI（gate ワークフロー）は `check` を実行します。`CATALOGUE.md`、`factory_status.yaml`、manifest の `safety_case:` のどれかを変えたら、同じ PR で `generate` と `report` の結果をコミットしてください。

## ファミリーを追加するとき

1. 対象とするシナリオ行を `CATALOGUE.md` §3 から選びます。§6.1 のバックログ（B-xx）に沿うのが原則です。`out_of_scope` の行（§6.3）は esmini では証拠にならないので選びません。
2. `library/<domain>/<family>/manifest.yaml` に `safety_case: [S-HW-xx, …]` と `gates_profile:` を書きます。ID は `cases.yaml` にあるものだけです（L6 が検査します）。
3. 新しいゲート構成が要るなら `profile/gates.yaml` の `profiles` に追加します（安全部門の承認が要ります）。
4. `python -m src safety-case generate` と `python -m src safety-case report` を実行し、`cases.yaml` と `coverage/safety_case.md` をコミットします。対象行は `implemented` になり、最初の実行記録が `evidence/index.jsonl` に入ると covered になります。
5. カタログ自体に行を足すときは `CATALOGUE.md` を編集し、新しいグループなら `factory_status.yaml` の `groups` に既定値を、例外の行は `rows` に理由付きで書きます。
