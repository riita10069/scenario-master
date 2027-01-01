# A社 DSL プロファイル v0（ASAM OpenSCENARIO DSL 2.2 サブセット）

本書は Scenario Factory が受け付けるシナリオ記述言語の仕様です。正本は ASAM OpenSCENARIO DSL 2.2 で、
A社プロファイル v0 はその **厳格なサブセット** です。プロファイル内のファイルは DSL 2.2 として妥当であり、
さらに `src/parser/profile.py` が決定的に解釈・検証できます。プロファイル外の構文は L0 で
`ProfileError`（`ファイル:行: 理由`）として棄却されます。

- 所有者: @a-sha/safety（CODEOWNERS）。本書と `profile/gates.yaml` の変更は安全チームの承認が必要です。
- 実装: `src/parser/profile.py`（プロファイル解析）、`src/parser/l0.py`（L0: プロファイル + ANTLR 文法 2 種）。
- DSL 2.2 の条項番号は、確認できたものだけ「DSL 2.2 §」で示します。番号未確認のものは章名で示し【未確認】と付けます。

## 1. 役割分担（なぜサブセットか）

| 担い手 | 役割 |
|---|---|
| AI | 曖昧な要求を構造化し、DSL（論理シナリオの差分）を起草する。**XML は書かない** |
| 決定的コード（ファミリーによらない汎用部だけ） | 解析（L0）、地図への配置・区間演算・重複（L1）、具体化、IR 変換・XML 生成と XSD（L2）、シミュレーションの健全性（L3）、ライブラリ整合（L4）、証拠 |
| AI（判断） | esmini を MCP 経由で走らせ、鳥瞰図と KPI を見て、試験として意味があるか（`validity.yaml`）と SUT の合否・回帰（`verdict.yaml`）を判断する。足りなければ DSL を直す |
| AI（独立審査） | 別の評価モデル（Agents API outcome）が同じ証拠ファイルだけを見て判断を審査する |
| 人 | 承認する。GitHub の権限（CODEOWNERS・ルールセット）が強制する |

コードが 100 % 決定的に解釈できる範囲に言語を絞ることで、AI の起草物を機械的に検査できます。

## 2. ファイル種別

| 種別 | 置き場所 | 内容 | 所有者 |
|---|---|---|---|
| 論理（logical） | `library/<domain>/<family>/<family>.osc` | `scenario` 1 つ: アクター、ルート要件、パラメータ範囲、交差制約、導出パラメータ、`do serial:` 木、`cover()` | @a-sha/safety |
| 具体（concrete） | `library/<domain>/<family>/concrete/<ID>.osc` | `import "../<family>.osc"` + `extend <family>:` に独立パラメータの `keep(p == v)` ピン。ヘッダコメントに導出値・seed・生成器バージョン | `src` が生成（手書き禁止） |
| 試験（testcase） | `library/<domain>/<family>/tests/<name>.osc` | `import "../<family>.osc"` + `extend <family>:` に固定値の評価パラメータと `record()` KPI | @a-sha/safety |

`import "<相対パス>"` は取り込む側のファイルのディレクトリ基準で解決します。`import osc.standard.all` と
`namespace <名前> use std, stdtypes` は DSL 2.2 の標準ライブラリ取り込みとして記述しますが、プロファイル解析は意味を持たせません。

## 3. 字句規則

- インデントは空白 4 の倍数。タブ禁止（DSL 2.2 は字下げで構造を表す。言語構文の章【未確認】）。
- 1 文 1 物理行。行継続（`\`）、行をまたぐ括弧は禁止。
- `#` 以降はコメント（文字列内を除く）。
- 物理量リテラルは `<数値><単位>`（例 `80kph`、`3.5m`、`1.55mps`）。

## 4. 論理シナリオで許す構文

```
scenario <name>:
    <actor>: vehicle
    <route>: road with:
        keep(it.<attr> <op> <value>)            # 例 it.min_lanes >= 2, it.length >= 1000m
    <param>: length|time|speed|acceleration with:
        keep(it in [<lo>..<hi>])                # 範囲（独立パラメータ）
        keep(it == <算術式>)                    # 導出パラメータ（範囲なしの場合）
        keep(it <op> <算術式>)                  # 追加制約
    keep(<算術式> <op> <算術式>)                # 交差制約
    do serial: ...                              # §5
    cover(...)                                  # §7
```

- 型: アクターは `vehicle`、ルートは `road`、パラメータは物理型 `length` / `time` / `speed` / `acceleration` のみ。
- **算術制約**: `keep()` の本体は比較 1 つ（`< <= > >= == !=`）。両辺は `+ - * /`、単項マイナス、数値、物理量リテラル、
  宣言済みパラメータ名だけからなる式。リテラルは SI に換算してから AST ホワイトリストで検査し、AST を辿って評価します（`eval()` は使いません）。
  区間演算（L1）のため、各制約は JSON 式木 `expr` も持ちます。
- **導出パラメータ**: 範囲を持たないパラメータ `x` に対する `keep(x == 式)` は `x` の定義です。依存順に計算し、循環・自己参照・未束縛は L0 で棄却します。
  範囲も定義もないパラメータは棄却します。導出パラメータに追加の `keep(it >= ..)` を付けると、それは空間の制約になります（例 `cut_in_speed >= 50kph`）。
- 具体シナリオがピンできるのは独立パラメータだけです。導出値はピンできません。

## 5. 振る舞い（`do` 木）

振る舞いは DSL の `do serial:` 木だけで決まります。手書きの XML テンプレートはありません。v0 で許す形は次の通りです。

```
do serial:
    <phase>: parallel(duration: <time パラメータ | time リテラル>):
        <actor>.drive()
        <actor>.drive() with:
            <modifier>
```

- 最上位は `do serial:` 1 つ。その直下はラベル付きの `parallel(duration: ..)` フェーズのみ（ラベルは一意）。
- フェーズの開始時刻は先行フェーズの長さの和、シナリオ長は全フェーズの和です（`phases()` / `phase_duration()`）。
- アクションは `<actor>.drive()`（引数なし）のみ。
- 修飾子（DSL 2.2 movement modifiers）は次の 6 形だけ:

| 修飾子 | 意味 | IR |
|---|---|---|
| `along(route: <road>)` | 宣言したルート上を走る | 接地（L1） |
| `speed(speed: <speed>, at: start)` | 初期速度 | `init.speed_mps` |
| `speed(speed: <speed>)` | フェーズ中の一定速度 | `keep_speed` |
| `lane(side_of: <actor>, side: left\|right, at: start)` | 初期車線を相手の左右の車線に置く | `init.lane_id` |
| `position(distance: <length>, ahead_of: <actor>, at: start)` | 初期縦位置（バンパー間距離） | `init.s` |
| `lane(same_as: <actor>, at: end)` | フェーズ終了時に相手と同じ車線（車線変更） | `lane_change`（sinusoidal、時間 = フェーズ長） |

引数の参照先は型検査します（`route` は宣言済み road、`side_of` / `ahead_of` / `same_as` は宣言済みアクター、
`speed` は speed 型、`distance` は length 型）。

## 6. 試験ファイル（testcase）

```
extend <family>:
    <criterion>: time|length|speed|acceleration with:
        keep(it == <物理量リテラル>)
    record(<kpi>, unit: <単位>, text: "<説明>")
    record(<kpi>, text: "<説明>")              # 無次元（例 collision）
```

解析結果は `{scenario, criteria: {名前: SI 値}, kpis: [{name, unit, text}]}` です。評価パラメータは論理シナリオのパラメータ名と重複できません。
`record()` は DSL 2.2 のカバレッジ節の構文です（`cover()` と同じ引数形）。同じ `extend` にピンと試験要素を混在させることはできません。
試験基準の数値は `profile/gates.yaml` と一致させ、リクエストが試験ファイルを変更した場合は exit 2（needs_human）です。

## 7. カバレッジ指標の所有（cover-metric ownership）

- `cover(<param>, unit: <u>, buckets: [..])` は単軸の副次指標です。
- `cover(<name>, items: [p1, p2], target: N, text: "..")` のうち **`target` を持つ交差 cover は主カバレッジ指標** で、ファミリーに 1 つだけ。
  所有者は安全チームです。主セル = 各軸の bucket の直積、各セルの目標件数 = `target`。
- リクエスト（AI）ができること: 既存の軸に bucket 境界を **追加** すること、`target` なしの新しい cover を追加すること。
- できないこと（exit 2, needs_human）: 既存 cover の削除・置換、`target`・`items`・`unit` の変更、bucket 境界の削除、新しい cover への `target` 付与。

## 8. 無縮小方針（no-narrowing）

承認済みの論理空間は縮められません。パラメータ範囲を狭める・制約を厳しくする・ルート要件を強める変更は、
安全チームが承認した被覆範囲を黙って減らすため、policy 違反（exit 2）です。範囲の拡張（out_of_range リクエスト）は
L1 の到達可能性検査と汎用ゲートを通り、AI が意味のある試験と判断した上で、人が承認します。

## 9. 単位と SI

内部表現はすべて SI です（`src/common/units.py`）。

| 単位 | 型 | SI 係数 |
|---|---|---|
| `m` / `km` / `cm` | length | 1 / 1000 / 0.01 |
| `s` / `ms` / `min` | time | 1 / 0.001 / 60 |
| `mps` / `kph` / `kmph` | speed | 1 / 1/3.6 / 1/3.6 |
| `mpsps` | acceleration | 1 |

範囲の上下限は宣言型と同じ物理型でなければなりません。範囲の単位（下限の単位）は cover とサンプリング格子の単位になります。

## 10. 除外する構文と理由

| 除外 | 理由 |
|---|---|
| `actor` / `struct` / `enum` / `type` / `unit` 宣言、`global` | ドメインモデルは標準ライブラリ固定。独自型は IR に写像できない |
| `change_lane()`, `follow_lane()`, `assign_*` などの他アクション | v0 の IR は `keep_speed` と sinusoidal `lane_change` のみ。カットインは `lane(same_as:, at: end)` で表す |
| `one_of`, `wait`, `emit`, `on`, `until`, `call`, イベント | 非決定性・イベント駆動は具体化・IR 変換で決定的に扱えない |
| 分布（`normal()` 等）、`keep(default ..)`, `keep(soft ..)` | サンプリングは `src` が seed から決定的に行う |
| 関数呼び出し・`min`/`max`・条件式・論理演算子を含む `keep()` | 区間演算と AST ホワイトリストの範囲外 |
| 複数行文・タブ | 行番号付きエラーと決定的解析のため |
| アクター修飾子・車両カタログ指定 | 車両寸法は esmini カタログ値を IR に固定 |

## 11. ANTLR 文法による相互検査（L0）と既知の制限

L0 はプロファイル解析に加え、独立した 2 つの ANTLR 4.13.2 文法で構文検査します（`src/parser/antlr/README.md`）。

- py-osc2（DSL 2.1 草案文法, MPL-2.0）: ライブラリの全ファイルを受理。
- CARLA scenario_runner（DSL 2.0 世代の文法, MIT）: `namespace` 文を持たない【推定: namespace は DSL 2.1 で追加】。
  L0 はこの行の構文エラーを verdict `limitation` として記録します。`namespace` 行を除けば全ファイルを受理することを確認済みです。
- `record(...)` は両文法とも受理します。

## 12. DSL 2.2 との対応

| プロファイル要素 | DSL 2.2 の章 |
|---|---|
| `scenario`, `extend`, `import`, `namespace` | Language reference: 構造宣言・拡張・ライブラリ【条項番号未確認】 |
| `keep(it in [a..b])`, `keep(式)` | Language reference: constraints / range 式【未確認】 |
| `do serial:` / `parallel(duration:)` | Language reference: behavior specification, composition operators【未確認】 |
| `drive()` と修飾子 `along` / `speed` / `lane` / `position` | Domain model: actions and movement modifiers（`speed`、`lane`、`position`、`along`）【未確認】 |
| `cover()` / `record()` | Language reference: coverage（cover と record）【未確認】 |
| 物理量・単位 | Domain model: physical types / standard units（osc.standard.types）【未確認】 |

## 13. ゲート閾値

数値閾値は `profile/gates.yaml` にのみ置き、各値に出典条項を付けます。コードは必ずここから読みます。
L0 は閾値を持たず、L1–L4 の汎用ゲート、期待クラスの語彙（AI が選ぶ）、カバレッジ・鮮度の値を定義します。
ファミリー固有の判定基準（割り込みが成立したか、SUT が合格か）はここに置きません。AI が実行結果を見て判断します。

## 14. 範囲の出所（manifest.yaml の provenance）

論理シナリオのパラメータ範囲の根拠は、ファミリーの `manifest.yaml` の `provenance` に置きます。DSL のコメントは解析前に
捨てるため、根拠の記録には使いません（コメントは読み手向けの補足です）。

```yaml
provenance:
  - kind: regulation            # regulation | industry | standard | field | assumption
    ref: UN R157-01 (ALKS)
    clause: "§5.2.5.2 (a)(b)(c), Annex 3 Table 2"
    note: 任意の補足
    parameters: [rel_speed, initial_gap]   # この出所に範囲の根拠があるパラメータ（任意）
```

- `kind`: `regulation`・`industry`・`standard` は外部の文書。`field` は市場・開発で見つかった不具合（ref に Issue、
  clause に評価ログの要点）。`assumption` は A社の設計判断【仮定】で、安全承認者が PR で受け入れるもの。
- **L4 `manifest:parameter_provenance`**（finalize）: 範囲を持つ独立パラメータはすべて、どれか 1 つ以上の項目の
  `parameters` に載っていなければならない。論理シナリオにない名前が載っていても不合格（exit 1）。
- **範囲を変えるとき**（classify / run / verify）: 承認済みの版から範囲が変わった、または新しく足した独立パラメータには、
  承認済みの manifest にない `(kind, ref, clause)` を持ち、そのパラメータを `parameters` に載せた項目が要る。
  無ければ入力エラー（exit 3、試行回数に数えない）。注記や `parameters` の書き換えだけでは新しい根拠になりません。
  交差制約（`keep(式)`）の追加は実現可能性の調整なので対象外です。
- 根拠の条項が範囲の値と合っているかは機械では確かめません。安全承認者と独立審査が PR で確かめます。
