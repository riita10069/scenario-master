# シナリオ生成レポート REQ-0

## サマリー
1. 回帰判定: **REGRESSION_SUSPECTED**（回帰の疑いあり、v3.3 → v3.4）
2. 分類: **in_range** / 結果: 合格（exit 0、試行 1/3）
3. 件数: 生成 48 / 棄却 6（うちシミュレーション前 6）/ 有効 16
4. 期待値違反 (FAIL): v3.3 0 件 → v3.4 5 件（preventable_r157 0→2, cc_driver 0→3, unpreventable 0→0）
5. カバレッジ（要求 6 セル）: 有効 0 → 16 件 / 目標 18 件、重み付き 0.0% → 94.2%

- 依頼: Issue #0 / 種別: `new_family` / 起点: `safety_analysis` / 要約: 自専道本線・隣接車線（追越車線）からのカットイン（左側通行） のベースライン（各主セル目標 3 件、意図的な穴を含む）
- 安全論証: S-HW-03, S-HW-11, S-HW-19, S-HW-26

## 論理空間の変更（承認済み base との差分）
- 変更なし（承認済み空間の範囲内）

## ゲート L0–L6
| レベル | 内容 | 判定数 | 不合格 | 警告 | 状態 | 備考 |
|---|---|---|---|---|---|---|
| L0 | 構文（A社プロファイル + ANTLR） | 150 | 0 | 50 | 合格 | — |
| L1 | 接地・区間演算・事前 F チェック | 441 | 6 | 2 | 不合格あり | — |
| L2 | XML 生成 + XSD 検証 | 42 | 0 | 0 | 合格 | — |
| L3 | passive 走行の意図チェック | 252 | 0 | 0 | 合格 | — |
| L4 | 反実仮想（割り込みなし） | 42 | 0 | 0 | 合格 | — |
| L5 | 鳥瞰図の視覚監査 | 1 | 0 | 0 | skipped:--no-l5 | L5 記録なし（out_of_range は CI で不合格） |
| L6 | ライブラリ整合性・カバレッジ差分 | 9 | 0 | 0 | 合格 | — |

## 空間・ライブラリ単位の不合格 / 警告
| レベル | チェック | 判定 | 詳細 | 根拠 |
|---|---|---|---|---|
| L5 | visual_audit | skipped:--no-l5 | L5 未実行（skipped:--no-l5） | Day-0 検証済み Responses API モデル（contract: Agent layer） |

## 生成と判定
生成 48 件（DSL 制約で事前除外 31 件）→ シミュレーション前に棄却 6 件 → passive シミュレーション 42 件 → 棄却合計 6 件 / 有効 16 件

| 要求セル | 必要数 | 生成 | 制約で事前除外 | 棄却 | 有効 |
|---|---|---|---|---|---|
| initial_gap 20–40 m × ego_speed 80–100 kph | 3 | 9 | 2 | 3 | 3 |
| initial_gap 20–40 m × ego_speed 100–120 kph | 3 | 9 | 1 | 3 | 3 |
| initial_gap 40–60 m × ego_speed 80–100 kph | 3 | 9 | 4 | 0 | 3 |
| initial_gap 40–60 m × ego_speed 100–120 kph | 1 | 3 | 1 | 0 | 1 |
| initial_gap 60–80 m × ego_speed 80–100 kph | 3 | 9 | 14 | 0 | 3 |
| initial_gap 60–80 m × ego_speed 100–120 kph | 3 | 9 | 9 | 0 | 3 |

## ゲートで棄却された具体シナリオ（DISCARD、カバレッジに計上しない）
| ID | パラメータ | 不合格チェック | 物理的な詳細 |
|---|---|---|---|
| cut_in_lht-b001 | ego_speed=85kph, rel_speed=31kph, initial_gap=22.5m, lateral_speed=1.05mps, cut_in_start=1s | F1:overtaken_before_intrusion | F1:overtaken_before_intrusion: 割り込み不成立（Target が追い抜かれた）: 車線侵入基準点 t=3.01s までの接近量 相対速度 31 km/h × 3.01 s = 25.9 m ≥ 初期車間 dx0 22.5 m（バンパー間） |
| cut_in_lht-b008 | ego_speed=92kph, rel_speed=22kph, initial_gap=22m, lateral_speed=0.85mps, cut_in_start=2.1s | F1:overtaken_before_intrusion | F1:overtaken_before_intrusion: 割り込み不成立（Target が追い抜かれた）: 車線侵入基準点 t=4.58s までの接近量 相対速度 22 km/h × 4.58 s = 28.0 m ≥ 初期車間 dx0 22.0 m（バンパー間） |
| cut_in_lht-b009 | ego_speed=98kph, rel_speed=40kph, initial_gap=28.5m, lateral_speed=1.2mps, cut_in_start=2.3s | F1:overtaken_before_intrusion | F1:overtaken_before_intrusion: 割り込み不成立（Target が追い抜かれた）: 車線侵入基準点 t=4.06s までの接近量 相対速度 40 km/h × 4.06 s = 45.1 m ≥ 初期車間 dx0 28.5 m（バンパー間） |
| cut_in_lht-b014 | ego_speed=118kph, rel_speed=31kph, initial_gap=23.5m, lateral_speed=1.45mps, cut_in_start=2.2s | F1:overtaken_before_intrusion | F1:overtaken_before_intrusion: 割り込み不成立（Target が追い抜かれた）: 車線侵入基準点 t=3.66s までの接近量 相対速度 31 km/h × 3.66 s = 31.5 m ≥ 初期車間 dx0 23.5 m（バンパー間） |
| cut_in_lht-b017 | ego_speed=108kph, rel_speed=35kph, initial_gap=25.5m, lateral_speed=1.35mps, cut_in_start=2s | F1:overtaken_before_intrusion | F1:overtaken_before_intrusion: 割り込み不成立（Target が追い抜かれた）: 車線侵入基準点 t=3.56s までの接近量 相対速度 35 km/h × 3.56 s = 34.6 m ≥ 初期車間 dx0 25.5 m（バンパー間） |
| cut_in_lht-b018 | ego_speed=106kph, rel_speed=30kph, initial_gap=22m, lateral_speed=1.6mps, cut_in_start=1.4s | F1:overtaken_before_intrusion | F1:overtaken_before_intrusion: 割り込み不成立（Target が追い抜かれた）: 車線侵入基準点 t=2.72s までの接近量 相対速度 30 km/h × 2.72 s = 22.7 m ≥ 初期車間 dx0 22.0 m（バンパー間） |

## 有効な具体シナリオと期待値クラス（R157 §5.2.5.2 (a)(b)(c) と基準ドライバー）
| ID | パラメータ | 導出値 | クラス | (b) 可視時間 | (c) TTC_LaneIntrusion | 基準ドライバー |
|---|---|---|---|---|---|---|
| cut_in_lht-b002 | ego_speed=91kph, rel_speed=24kph, initial_gap=32m, lateral_speed=1.4mps, cut_in_start=1.8s | cut_in_speed=67kph, lane_offset=3.5m, lane_change_time=3.927s | `cc_driver` | 横移動の可視時間 0.67s（≥ 0.72s） ✗ | TTC_LaneIntrusion 1.49s（> 0.91s） ✓ | 回避 (最小車間 8.9 m) |
| cut_in_lht-b003 | ego_speed=96kph, rel_speed=27kph, initial_gap=34.5m, lateral_speed=1.2mps, cut_in_start=2.3s | cut_in_speed=69kph, lane_offset=3.5m, lane_change_time=4.582s | `cc_driver` | 横移動の可視時間 0.79s（≥ 0.72s） ✓ | TTC_LaneIntrusion 0.54s（> 0.97s） ✗ | 回避 (最小車間 2.9 m) |
| cut_in_lht-b004 | ego_speed=89kph, rel_speed=20kph, initial_gap=29.5m, lateral_speed=1.15mps, cut_in_start=2.9s | cut_in_speed=69kph, lane_offset=3.5m, lane_change_time=4.781s | `cc_driver` | 横移動の可視時間 0.82s（≥ 0.72s） ✓ | TTC_LaneIntrusion 0.58s（> 0.81s） ✗ | 回避 (最小車間 3.8 m) |
| cut_in_lht-b010 | ego_speed=114kph, rel_speed=38kph, initial_gap=33.5m, lateral_speed=1.65mps, cut_in_start=1.8s | cut_in_speed=76kph, lane_offset=3.5m, lane_change_time=3.332s | `cc_driver` | 横移動の可視時間 0.57s（≥ 0.72s） ✗ | TTC_LaneIntrusion 0.10s（> 1.23s） ✗ | 回避 (最小車間 — m) |
| cut_in_lht-b011 | ego_speed=105kph, rel_speed=32kph, initial_gap=37.5m, lateral_speed=1.05mps, cut_in_start=1s | cut_in_speed=73kph, lane_offset=3.5m, lane_change_time=5.236s | `preventable_r157` | 横移動の可視時間 0.90s（≥ 0.72s） ✓ | TTC_LaneIntrusion 1.21s（> 1.09s） ✓ | 回避 (最小車間 8.7 m) |
| cut_in_lht-b012 | ego_speed=104kph, rel_speed=21kph, initial_gap=24m, lateral_speed=1.45mps, cut_in_start=2.1s | cut_in_speed=83kph, lane_offset=3.5m, lane_change_time=3.792s | `cc_driver` | 横移動の可視時間 0.65s（≥ 0.72s） ✗ | TTC_LaneIntrusion 0.56s（> 0.84s） ✗ | 回避 (最小車間 2.6 m) |
| cut_in_lht-b019 | ego_speed=89kph, rel_speed=39kph, initial_gap=52.5m, lateral_speed=1.4mps, cut_in_start=1.8s | cut_in_speed=50kph, lane_offset=3.5m, lane_change_time=3.927s | `cc_driver` | 横移動の可視時間 0.67s（≥ 0.72s） ✗ | TTC_LaneIntrusion 1.54s（> 1.25s） ✓ | 回避 (最小車間 9.2 m) |
| cut_in_lht-b020 | ego_speed=84kph, rel_speed=30kph, initial_gap=41m, lateral_speed=1.05mps, cut_in_start=1.5s | cut_in_speed=54kph, lane_offset=3.5m, lane_change_time=5.236s | `preventable_r157` | 横移動の可視時間 0.90s（≥ 0.72s） ✓ | TTC_LaneIntrusion 1.41s（> 1.04s） ✓ | 回避 (最小車間 10.4 m) |
| cut_in_lht-b021 | ego_speed=85kph, rel_speed=21kph, initial_gap=59.5m, lateral_speed=1.1mps, cut_in_start=3s | cut_in_speed=64kph, lane_offset=3.5m, lane_change_time=4.998s | `preventable_r157` | 横移動の可視時間 0.86s（≥ 0.72s） ✓ | TTC_LaneIntrusion 5.28s（> 0.84s） ✓ | 回避 (最小車間 31.4 m) |
| cut_in_lht-b028 | ego_speed=101kph, rel_speed=14kph, initial_gap=43m, lateral_speed=1mps, cut_in_start=2.7s | cut_in_speed=87kph, lane_offset=3.5m, lane_change_time=5.498s | `preventable_r157` | 横移動の可視時間 0.94s（≥ 0.72s） ✓ | TTC_LaneIntrusion 6.25s（> 0.67s） ✓ | 回避 (最小車間 26.9 m) |
| cut_in_lht-b031 | ego_speed=90kph, rel_speed=28kph, initial_gap=72m, lateral_speed=1.5mps, cut_in_start=2.3s | cut_in_speed=62kph, lane_offset=3.5m, lane_change_time=3.665s | `cc_driver` | 横移動の可視時間 0.63s（≥ 0.72s） ✗ | TTC_LaneIntrusion 5.55s（> 1.00s） ✓ | 回避 (最小車間 36.5 m) |
| cut_in_lht-b032 | ego_speed=87kph, rel_speed=33kph, initial_gap=64m, lateral_speed=1.25mps, cut_in_start=1s | cut_in_speed=54kph, lane_offset=3.5m, lane_change_time=4.398s | `preventable_r157` | 横移動の可視時間 0.75s（≥ 0.72s） ✓ | TTC_LaneIntrusion 4.29s（> 1.11s） ✓ | 回避 (最小車間 32.1 m) |
| cut_in_lht-b033 | ego_speed=94kph, rel_speed=31kph, initial_gap=72m, lateral_speed=1.8mps, cut_in_start=2.1s | cut_in_speed=63kph, lane_offset=3.5m, lane_change_time=3.054s | `cc_driver` | 横移動の可視時間 0.52s（≥ 0.72s） ✗ | TTC_LaneIntrusion 5.09s（> 1.07s） ✓ | 回避 (最小車間 36.8 m) |
| cut_in_lht-b040 | ego_speed=119kph, rel_speed=40kph, initial_gap=66m, lateral_speed=1.15mps, cut_in_start=2.9s | cut_in_speed=79kph, lane_offset=3.5m, lane_change_time=4.781s | `cc_driver` | 横移動の可視時間 0.82s（≥ 0.72s） ✓ | TTC_LaneIntrusion 1.21s（> 1.28s） ✗ | 回避 (最小車間 6.9 m) |
| cut_in_lht-b041 | ego_speed=105kph, rel_speed=25kph, initial_gap=67.5m, lateral_speed=1.7mps, cut_in_start=2.7s | cut_in_speed=80kph, lane_offset=3.5m, lane_change_time=3.234s | `cc_driver` | 横移動の可視時間 0.55s（≥ 0.72s） ✗ | TTC_LaneIntrusion 5.78s（> 0.93s） ✓ | 回避 (最小車間 37.9 m) |
| cut_in_lht-b042 | ego_speed=104kph, rel_speed=27kph, initial_gap=61m, lateral_speed=1.55mps, cut_in_start=1.4s | cut_in_speed=77kph, lane_offset=3.5m, lane_change_time=3.547s | `cc_driver` | 横移動の可視時間 0.61s（≥ 0.72s） ✗ | TTC_LaneIntrusion 5.37s（> 0.97s） ✓ | 回避 (最小車間 37.6 m) |

| クラス | 期待値 | 根拠 |
|---|---|---|
| `preventable_r157` | 衝突しないこと | R157 §5.2.5.2 |
| `cc_driver` | 衝突しないこと（C&C ドライバー以上） | R157 §5.2.7 / Annex 3 PM1 |
| `unpreventable` | 被害軽減（衝突速度 ≤ 基準ドライバー）・非作動にしない | R157 §5.2.5.4 |

## 回帰判定（v3.3 → v3.4、要求セルごと・最悪値）
| セル | 件数 | クラス内訳 r157/cc/unprev | FAIL (v3.3 → v3.4) | 判定 | 最小車間 m | 最小車間時間 s | 最小 TTC s | 理由 |
|---|---|---|---|---|---|---|---|---|
| initial_gap 20–40 m × ego_speed 80–100 kph | 3 | 0/3/0 | 0 → 1 | **REGRESSION_SUSPECTED** | 3.6 → 1.3 | 0.18 → 0.07 | 2.31 → 0.75 | 期待値違反 (FAIL) 0 → 1 件 |
| initial_gap 20–40 m × ego_speed 100–120 kph | 3 | 1/2/0 | 0 → 1 | **REGRESSION_SUSPECTED** | 3.2 → -0.3 | 0.14 → -0.01 | 3.23 → -0.04 | 期待値違反 (FAIL) 0 → 1 件 |
| initial_gap 40–60 m × ego_speed 80–100 kph | 3 | 2/1/0 | 0 → 2 | **REGRESSION_SUSPECTED** | 10.3 → -0.3 | 0.68 → -0.01 | 2.53 → -0.04 | 期待値違反 (FAIL) 0 → 2 件 |
| initial_gap 40–60 m × ego_speed 100–120 kph | 1 | 1/0/0 | — | INSUFFICIENT | — | — | — | 評価対象 1 件 (< 2) |
| initial_gap 60–80 m × ego_speed 80–100 kph | 3 | 1/2/0 | 0 → 0 | **NO_REGRESSION** | 32.2 → 24.3 | 1.91 → 1.36 | 9.15 → 3.81 | 最小車間 32.2 m → 24.3 m; 最小 TTC 9.15 s → 3.81 s; 悪化はあるが危険域（TTC < 2 s または車間時間 < 0.5 s）の外 |
| initial_gap 60–80 m × ego_speed 100–120 kph | 3 | 0/3/0 | 0 → 1 | **REGRESSION_SUSPECTED** | 8.0 → -0.2 | 0.35 → -0.00 | 2.19 → -0.01 | 期待値違反 (FAIL) 0 → 1 件 |

FAIL = クラスの期待値違反（preventable_r157 / cc_driver で衝突、unpreventable で衝突速度が基準ドライバー超過）。最小 TTC の「—」は割り込み後に Ego が接近しなかった（先に減速した）ことを示します。

## カバレッジ（有効な具体シナリオのみ計上、主指標 1 行 = 1 セル）
重み付きカバレッジ 0.0% → 94.2%（重み = 暴露【仮定】× 危険度、coverage/SUMMARY.md 参照）

| セル | 変更前 | 変更後 | 目標 | 重み | 要求 |
|---|---|---|---|---|---|
| initial_gap 20–40 m × ego_speed 80–100 kph | 0 | 3 | 3 | 0.44 | ● |
| initial_gap 20–40 m × ego_speed 100–120 kph | 0 | 3 | 3 | 0.2 | ● |
| initial_gap 40–60 m × ego_speed 80–100 kph | 0 | 3 | 3 | 0.32 | ● |
| initial_gap 40–60 m × ego_speed 100–120 kph | 0 | 1 | 3 | 0.14 | ● |
| initial_gap 60–80 m × ego_speed 80–100 kph | 0 | 3 | 3 | 0.3 | ● |
| initial_gap 60–80 m × ego_speed 100–120 kph | 0 | 3 | 3 | 0.2 | ● |
変更前は承認済み base の具体シナリオを現在のセルに再分類した値。「範囲外」は base の論理空間の外のセル。

## L5 視覚監査
- 状態: `skipped:--no-l5`（対象 6 件: cut_in_lht-b002, cut_in_lht-b010, cut_in_lht-b019, cut_in_lht-b028, cut_in_lht-b031, cut_in_lht-b040）
- L5 は実行されていません。out_of_range の要求では CI の verify が L5 記録の欠落を不合格にします。

## 次のアクション
ゲート合格。`python -m src publish REQ-0` で PR を作成できます。

## エビデンス
- `evidence/requests/REQ-0/attempts.json`
- `evidence/requests/REQ-0/base_logical.osc`
- `evidence/requests/REQ-0/birdseye/cut_in_lht-b002.png`
- `evidence/requests/REQ-0/birdseye/cut_in_lht-b010.png`
- `evidence/requests/REQ-0/birdseye/cut_in_lht-b019.png`
- `evidence/requests/REQ-0/birdseye/cut_in_lht-b028.png`
- `evidence/requests/REQ-0/birdseye/cut_in_lht-b031.png`
- `evidence/requests/REQ-0/birdseye/cut_in_lht-b040.png`
- `evidence/requests/REQ-0/gates/L0.json`
- `evidence/requests/REQ-0/gates/L1.json`
- `evidence/requests/REQ-0/gates/L2.json`
- `evidence/requests/REQ-0/gates/L3.json`
- `evidence/requests/REQ-0/gates/L4.json`
- `evidence/requests/REQ-0/gates/L5.json`
- `evidence/requests/REQ-0/gates/L6.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b002.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b002.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b002.reference.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b002.v3.3.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b002.v3.4.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b003.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b003.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b003.reference.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b003.v3.3.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b003.v3.4.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b004.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b004.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b004.reference.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b004.v3.3.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b004.v3.4.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b005.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b005.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b006.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b006.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b007.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b007.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b010.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b010.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b010.reference.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b010.v3.3.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b010.v3.4.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b011.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b011.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b011.reference.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b011.v3.3.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b011.v3.4.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b012.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b012.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b012.reference.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b012.v3.3.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b012.v3.4.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b013.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b013.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b015.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b015.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b016.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b016.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b019.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b019.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b019.reference.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b019.v3.3.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b019.v3.4.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b020.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b020.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b020.reference.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b020.v3.3.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b020.v3.4.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b021.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b021.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b021.reference.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b021.v3.3.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b021.v3.4.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b022.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b022.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b023.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b023.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b024.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b024.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b025.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b025.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b026.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b026.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b027.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b027.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b028.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b028.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b028.reference.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b028.v3.3.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b028.v3.4.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b029.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b029.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b030.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b030.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b031.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b031.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b031.reference.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b031.v3.3.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b031.v3.4.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b032.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b032.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b032.reference.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b032.v3.3.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b032.v3.4.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b033.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b033.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b033.reference.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b033.v3.3.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b033.v3.4.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b034.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b034.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b035.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b035.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b036.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b036.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b037.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b037.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b038.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b038.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b039.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b039.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b040.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b040.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b040.reference.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b040.v3.3.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b040.v3.4.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b041.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b041.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b041.reference.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b041.v3.3.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b041.v3.4.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b042.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b042.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b042.reference.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b042.v3.3.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b042.v3.4.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b043.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b043.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b044.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b044.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b045.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b045.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b046.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b046.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b047.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b047.passive.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b048.counterfactual.json`
- `evidence/requests/REQ-0/kpis/cut_in_lht-b048.passive.json`
- `evidence/requests/REQ-0/manifest.json`
- `evidence/requests/REQ-0/report.json`
- `evidence/requests/REQ-0/report.md`
- `library/highway/cut_in_lht/concrete/cut_in_lht-b002.osc`
- `library/highway/cut_in_lht/concrete/cut_in_lht-b003.osc`
- `library/highway/cut_in_lht/concrete/cut_in_lht-b004.osc`
- `library/highway/cut_in_lht/concrete/cut_in_lht-b010.osc`
- `library/highway/cut_in_lht/concrete/cut_in_lht-b011.osc`
- `library/highway/cut_in_lht/concrete/cut_in_lht-b012.osc`
- `library/highway/cut_in_lht/concrete/cut_in_lht-b019.osc`
- `library/highway/cut_in_lht/concrete/cut_in_lht-b020.osc`
- `library/highway/cut_in_lht/concrete/cut_in_lht-b021.osc`
- `library/highway/cut_in_lht/concrete/cut_in_lht-b028.osc`
- `library/highway/cut_in_lht/concrete/cut_in_lht-b031.osc`
- `library/highway/cut_in_lht/concrete/cut_in_lht-b032.osc`
- `library/highway/cut_in_lht/concrete/cut_in_lht-b033.osc`
- `library/highway/cut_in_lht/concrete/cut_in_lht-b040.osc`
- `library/highway/cut_in_lht/concrete/cut_in_lht-b041.osc`
- `library/highway/cut_in_lht/concrete/cut_in_lht-b042.osc`

## 試行履歴
| 試行 | exit | 状態 |
|---|---|---|
| 1 | 0 | 合格 |
