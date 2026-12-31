# シナリオ生成レポート REQ-9

## サマリー
1. 回帰判定: **REGRESSION_SUSPECTED**（回帰の疑いあり、v3.3 → v3.4）
2. 分類: **in_range** / 結果: 合格（exit 0、試行 1/3）
3. 件数: 生成 2 / 棄却 0（うちシミュレーション前 0）/ 有効 2
4. 期待値違反 (FAIL): v3.3 0 件 → v3.4 1 件（preventable_r157 0→1, cc_driver 0→0, unpreventable 0→0）
5. カバレッジ（要求 1 セル）: 有効 1 → 3 件 / 目標 3 件、重み付き 94.8% → 100.0%

- 依頼: Issue #9 / 種別: `fill_coverage` / 起点: `safety_analysis` / 要約: 本線割り込みの初期車間 40〜60 m × 自車速度 100〜120 km/h に不足する 2 件を追加し、v3.3 と v3.4 を比較する
- 安全論証: S-HW-03

## 論理空間の変更（承認済み base との差分）
- 変更なし（承認済み空間の範囲内）

## ゲート L0–L6
| レベル | 内容 | 判定数 | 不合格 | 警告 | 状態 | 備考 |
|---|---|---|---|---|---|---|
| L0 | 構文（A社プロファイル + ANTLR） | 12 | 0 | 4 | 合格 | — |
| L1 | 接地・区間演算・事前 F チェック | 23 | 0 | 3 | 合格 | — |
| L2 | XML 生成 + XSD 検証 | 2 | 0 | 0 | 合格 | — |
| L3 | passive 走行の意図チェック | 12 | 0 | 0 | 合格 | — |
| L4 | 反実仮想（割り込みなし） | 2 | 0 | 0 | 合格 | — |
| L5 | 鳥瞰図の視覚監査 | 1 | 0 | 0 | 合格 | — |
| L6 | ライブラリ整合性・カバレッジ差分 | 9 | 0 | 0 | 合格 | — |

## 生成と判定
生成 2 件（DSL 制約で事前除外 0 件）→ シミュレーション前に棄却 0 件 → passive シミュレーション 2 件 → 棄却合計 0 件 / 有効 2 件

| 要求セル | 必要数 | 生成 | 制約で事前除外 | 棄却 | 有効 |
|---|---|---|---|---|---|
| initial_gap 40–60 m × ego_speed 100–120 kph | 2 | 2 | 0 | 0 | 2 |

## 有効な具体シナリオと期待値クラス（R157 §5.2.5.2 (a)(b)(c) と基準ドライバー）
| ID | パラメータ | 導出値 | クラス | (b) 可視時間 | (c) TTC_LaneIntrusion | 基準ドライバー |
|---|---|---|---|---|---|---|
| cut_in_lht-REQ-9-c001 | ego_speed=105kph, rel_speed=30kph, initial_gap=58m, lateral_speed=0.8mps, cut_in_start=2.8s | cut_in_speed=75kph, lane_offset=3.5m, lane_change_time=6.872s, target_width=2m, mark_width=0.15m, intrusion_depth=0.3m, f1_span=1.25m, intrusion_delay=2.637s | `preventable_r157` | 横移動の可視時間 1.18s（≥ 0.72s） ✓ | TTC_LaneIntrusion 1.52s（> 1.04s） ✓ | 回避 (最小車間 13.7 m) |
| cut_in_lht-REQ-9-c002 | ego_speed=103kph, rel_speed=29kph, initial_gap=49m, lateral_speed=1.2mps, cut_in_start=2.2s | cut_in_speed=74kph, lane_offset=3.5m, lane_change_time=4.582s, target_width=2m, mark_width=0.15m, intrusion_depth=0.3m, f1_span=1.25m, intrusion_delay=1.758s | `preventable_r157` | 横移動の可視時間 0.79s（≥ 0.72s） ✓ | TTC_LaneIntrusion 2.12s（> 1.02s） ✓ | 回避 (最小車間 15.2 m) |

| クラス | 期待値 | 根拠 |
|---|---|---|
| `preventable_r157` | 衝突しないこと | R157 §5.2.5.2 |
| `cc_driver` | 衝突しないこと（C&C ドライバー以上） | R157 §5.2.7 / Annex 3 PM1 |
| `unpreventable` | 被害軽減（衝突速度 ≤ 基準ドライバー）・非作動にしない | R157 §5.2.5.4 |

## 回帰判定（v3.3 → v3.4、要求セルごと・最悪値）
| セル | 件数 | クラス内訳 r157/cc/unprev | FAIL (v3.3 → v3.4) | 判定 | 最小車間 m | 最小車間時間 s | 最小 TTC s | 理由 |
|---|---|---|---|---|---|---|---|---|
| initial_gap 40–60 m × ego_speed 100–120 kph | 2 | 2/0/0 | 0 → 1 | **REGRESSION_SUSPECTED** | 14.9 → -0.4 | 0.73 → -0.01 | 7.39 → -0.04 | 期待値違反 (FAIL) 0 → 1 件 |

FAIL = クラスの期待値違反（preventable_r157 / cc_driver で衝突、unpreventable で衝突速度が基準ドライバー超過）。最小 TTC の「—」は割り込み後に Ego が接近しなかった（先に減速した）ことを示します。

## カバレッジ（有効な具体シナリオのみ計上、主指標 1 行 = 1 セル）
重み付きカバレッジ 94.8% → 100.0%（重み = 暴露【仮定】× 危険度、coverage/SUMMARY.md 参照）

| セル | 変更前 | 変更後 | 目標 | 重み | 要求 |
|---|---|---|---|---|---|
| initial_gap 10–20 m × ego_speed 80–100 kph | 3 | 3 | 3 | 0.0833 |  |
| initial_gap 10–20 m × ego_speed 100–120 kph | 3 | 3 | 3 | 0.1 |  |
| initial_gap 20–40 m × ego_speed 80–100 kph | 3 | 3 | 3 | 0.44 |  |
| initial_gap 20–40 m × ego_speed 100–120 kph | 3 | 3 | 3 | 0.2 |  |
| initial_gap 40–60 m × ego_speed 80–100 kph | 3 | 3 | 3 | 0.32 |  |
| initial_gap 40–60 m × ego_speed 100–120 kph | 1 | 3 | 3 | 0.14 | ● |
| initial_gap 60–80 m × ego_speed 80–100 kph | 3 | 3 | 3 | 0.3 |  |
| initial_gap 60–80 m × ego_speed 100–120 kph | 3 | 3 | 3 | 0.2 |  |
変更前は承認済み base の具体シナリオを現在のセルに再分類した値。「範囲外」は base の論理空間の外のセル。

## L5 視覚監査
- 状態: `done`（対象 1 件: cut_in_lht-REQ-9-c001）

## 次のアクション
ゲート合格。`python -m src publish REQ-9` で PR を作成できます。

## エビデンス
- `evidence/requests/REQ-9/attempts.json`
- `evidence/requests/REQ-9/base_logical.osc`
- `evidence/requests/REQ-9/birdseye/cut_in_lht-REQ-9-c001.png`
- `evidence/requests/REQ-9/gates/L0.json`
- `evidence/requests/REQ-9/gates/L1.json`
- `evidence/requests/REQ-9/gates/L2.json`
- `evidence/requests/REQ-9/gates/L3.json`
- `evidence/requests/REQ-9/gates/L4.json`
- `evidence/requests/REQ-9/gates/L5.json`
- `evidence/requests/REQ-9/gates/L6.json`
- `evidence/requests/REQ-9/kpis/cut_in_lht-REQ-9-c001.counterfactual.json`
- `evidence/requests/REQ-9/kpis/cut_in_lht-REQ-9-c001.passive.json`
- `evidence/requests/REQ-9/kpis/cut_in_lht-REQ-9-c001.reference.json`
- `evidence/requests/REQ-9/kpis/cut_in_lht-REQ-9-c001.v3.3.json`
- `evidence/requests/REQ-9/kpis/cut_in_lht-REQ-9-c001.v3.4.json`
- `evidence/requests/REQ-9/kpis/cut_in_lht-REQ-9-c002.counterfactual.json`
- `evidence/requests/REQ-9/kpis/cut_in_lht-REQ-9-c002.passive.json`
- `evidence/requests/REQ-9/kpis/cut_in_lht-REQ-9-c002.reference.json`
- `evidence/requests/REQ-9/kpis/cut_in_lht-REQ-9-c002.v3.3.json`
- `evidence/requests/REQ-9/kpis/cut_in_lht-REQ-9-c002.v3.4.json`
- `evidence/requests/REQ-9/l5/cut_in_lht-REQ-9-c001.json`
- `evidence/requests/REQ-9/manifest.json`
- `evidence/requests/REQ-9/report.json`
- `evidence/requests/REQ-9/report.md`
- `library/highway/cut_in_lht/concrete/cut_in_lht-REQ-9-c001.osc`
- `library/highway/cut_in_lht/concrete/cut_in_lht-REQ-9-c002.osc`

## 試行履歴
| 試行 | exit | 状態 |
|---|---|---|
| 1 | 0 | 合格 |
