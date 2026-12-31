# シナリオ生成レポート REQ-7

## サマリー
1. 回帰判定: **REGRESSION_SUSPECTED**（回帰の疑いあり、v3.3 → v3.4）
2. 分類: **out_of_range** / 結果: 合格（exit 0、試行 3/3）
3. 件数: 生成 6 / 棄却 0（うちシミュレーション前 0）/ 有効 6
4. 期待値違反 (FAIL): v3.3 0 件 → v3.4 2 件（preventable_r157 0→0, cc_driver 0→2, unpreventable 0→0）
5. カバレッジ（要求 2 セル）: 有効 0 → 6 件 / 目標 6 件、重み付き 94.2% → 94.8%

- 依頼: Issue #7 / 種別: `extend_space` / 起点: `ai_engineer` / 要約: 高速本線で右隣から割り込む車との初期車間を10〜20 mに拡張し、自車80〜120 km/h・速度差10〜30 km/hでSUT-A v3.3とv3.4を比較する
- 要求の副次軸（生成時のフィルタ。目標とカバレッジは主指標セルに射影）: rel_speed 10–30 kph
- 安全論証: S-HW-03

## 論理空間の変更（承認済み base との差分）
- パラメータ f1_span を追加
- initial_gap: [20m..80m] -> [10m..80m]
- パラメータ intrusion_delay を追加
- パラメータ intrusion_depth を追加
- パラメータ mark_width を追加
- パラメータ target_width を追加
- 導出式 f1_span: keep(（なし）) -> keep(f1_span == target_width - mark_width - 2 * intrusion_depth)
- 導出式 intrusion_delay: keep(（なし）) -> keep(intrusion_delay == lane_change_time * (0.5 - (f1_span / lane_offset) / 3.14159265359 * (1 + (f1_span / lane_offset) * (f1_span / lane_offset) * (1.0 / 6 + (f1_span / lane_offset) * (f1_span / lane_offset) * (3.0 / 40 + (f1_span / lane_offset) * (f1_span / lane_offset) * (5.0 / 112 + (f1_span / lane_offset) * (f1_span / lane_offset) * 35.0 / 1152))))))
- 導出式 intrusion_depth: keep(（なし）) -> keep(intrusion_depth == 0.3m)
- 導出式 mark_width: keep(（なし）) -> keep(mark_width == 0.15m)
- 導出式 target_width: keep(（なし）) -> keep(target_width == 2.0m)
- 制約を追加: keep(initial_gap > rel_speed * (cut_in_start + intrusion_delay))
- cover(initial_gap): unit: m, buckets: [20, 40, 60, 80] -> unit: m, buckets: [10, 20, 40, 60, 80]

## ゲート L0–L6
| レベル | 内容 | 判定数 | 不合格 | 警告 | 状態 | 備考 |
|---|---|---|---|---|---|---|
| L0 | 構文（A社プロファイル + ANTLR） | 24 | 0 | 8 | 合格 | — |
| L1 | 接地・区間演算・事前 F チェック | 60 | 0 | 3 | 合格 | — |
| L2 | XML 生成 + XSD 検証 | 6 | 0 | 0 | 合格 | — |
| L3 | passive 走行の意図チェック | 36 | 0 | 0 | 合格 | — |
| L4 | 反実仮想（割り込みなし） | 6 | 0 | 0 | 合格 | — |
| L5 | 鳥瞰図の視覚監査 | 2 | 0 | 0 | 合格 | — |
| L6 | ライブラリ整合性・カバレッジ差分 | 9 | 0 | 0 | 合格 | — |

## 生成と判定
生成 6 件（DSL 制約で事前除外 29 件）→ シミュレーション前に棄却 0 件 → passive シミュレーション 6 件 → 棄却合計 0 件 / 有効 6 件

| 要求セル | 必要数 | 生成 | 制約で事前除外 | 棄却 | 有効 |
|---|---|---|---|---|---|
| initial_gap 10–20 m × ego_speed 80–100 kph | 3 | 3 | 21 | 0 | 3 |
| initial_gap 10–20 m × ego_speed 100–120 kph | 3 | 3 | 8 | 0 | 3 |

## 有効な具体シナリオと期待値クラス（R157 §5.2.5.2 (a)(b)(c) と基準ドライバー）
| ID | パラメータ | 導出値 | クラス | (b) 可視時間 | (c) TTC_LaneIntrusion | 基準ドライバー |
|---|---|---|---|---|---|---|
| cut_in_lht-REQ-7-c001 | ego_speed=88kph, rel_speed=11kph, initial_gap=15.5m, lateral_speed=1.7mps, cut_in_start=2.1s | cut_in_speed=77kph, lane_offset=3.5m, lane_change_time=3.234s, target_width=2m, mark_width=0.15m, intrusion_depth=0.3m, f1_span=1.25m, intrusion_delay=1.241s | `cc_driver` | 横移動の可視時間 0.55s（≥ 0.72s） ✗ | TTC_LaneIntrusion 1.73s（> 0.60s） ✓ | 回避 (最小車間 5.9 m) |
| cut_in_lht-REQ-7-c002 | ego_speed=95kph, rel_speed=11kph, initial_gap=17m, lateral_speed=0.8mps, cut_in_start=1.7s | cut_in_speed=84kph, lane_offset=3.5m, lane_change_time=6.872s, target_width=2m, mark_width=0.15m, intrusion_depth=0.3m, f1_span=1.25m, intrusion_delay=2.637s | `preventable_r157` | 横移動の可視時間 1.18s（≥ 0.72s） ✓ | TTC_LaneIntrusion 1.23s（> 0.60s） ✓ | 回避 (最小車間 9.3 m) |
| cut_in_lht-REQ-7-c003 | ego_speed=99kph, rel_speed=17kph, initial_gap=12m, lateral_speed=1.8mps, cut_in_start=1.1s | cut_in_speed=82kph, lane_offset=3.5m, lane_change_time=3.054s, target_width=2m, mark_width=0.15m, intrusion_depth=0.3m, f1_span=1.25m, intrusion_delay=1.172s | `cc_driver` | 横移動の可視時間 0.52s（≥ 0.72s） ✗ | TTC_LaneIntrusion 0.27s（> 0.74s） ✗ | 回避 (最小車間 1.0 m) |
| cut_in_lht-REQ-7-c004 | ego_speed=110kph, rel_speed=10kph, initial_gap=15.5m, lateral_speed=1.75mps, cut_in_start=2.5s | cut_in_speed=100kph, lane_offset=3.5m, lane_change_time=3.142s, target_width=2m, mark_width=0.15m, intrusion_depth=0.3m, f1_span=1.25m, intrusion_delay=1.206s | `cc_driver` | 横移動の可視時間 0.54s（≥ 0.72s） ✗ | TTC_LaneIntrusion 1.87s（> 0.58s） ✓ | 回避 (最小車間 5.8 m) |
| cut_in_lht-REQ-7-c005 | ego_speed=102kph, rel_speed=11kph, initial_gap=12.5m, lateral_speed=1.75mps, cut_in_start=1.5s | cut_in_speed=91kph, lane_offset=3.5m, lane_change_time=3.142s, target_width=2m, mark_width=0.15m, intrusion_depth=0.3m, f1_span=1.25m, intrusion_delay=1.206s | `cc_driver` | 横移動の可視時間 0.54s（≥ 0.72s） ✗ | TTC_LaneIntrusion 1.39s（> 0.60s） ✓ | 回避 (最小車間 4.7 m) |
| cut_in_lht-REQ-7-c006 | ego_speed=103kph, rel_speed=11kph, initial_gap=10.5m, lateral_speed=1.65mps, cut_in_start=2s | cut_in_speed=92kph, lane_offset=3.5m, lane_change_time=3.332s, target_width=2m, mark_width=0.15m, intrusion_depth=0.3m, f1_span=1.25m, intrusion_delay=1.279s | `cc_driver` | 横移動の可視時間 0.57s（≥ 0.72s） ✗ | TTC_LaneIntrusion 0.16s（> 0.60s） ✗ | 回避 (最小車間 1.1 m) |

| クラス | 期待値 | 根拠 |
|---|---|---|
| `preventable_r157` | 衝突しないこと | R157 §5.2.5.2 |
| `cc_driver` | 衝突しないこと（C&C ドライバー以上） | R157 §5.2.7 / Annex 3 PM1 |
| `unpreventable` | 被害軽減（衝突速度 ≤ 基準ドライバー）・非作動にしない | R157 §5.2.5.4 |

## 回帰判定（v3.3 → v3.4、要求セルごと・最悪値）
| セル | 件数 | クラス内訳 r157/cc/unprev | FAIL (v3.3 → v3.4) | 判定 | 最小車間 m | 最小車間時間 s | 最小 TTC s | 理由 |
|---|---|---|---|---|---|---|---|---|
| initial_gap 10–20 m × ego_speed 80–100 kph | 3 | 1/2/0 | 0 → 1 | **REGRESSION_SUSPECTED** | 1.2 → 0.1 | 0.05 → 0.01 | 1.80 → 0.24 | 期待値違反 (FAIL) 0 → 1 件 |
| initial_gap 10–20 m × ego_speed 100–120 kph | 3 | 0/3/0 | 0 → 1 | **REGRESSION_SUSPECTED** | 1.5 → 1.9 | 0.06 → 0.07 | — → 0.99 | 期待値違反 (FAIL) 0 → 1 件 |

FAIL = クラスの期待値違反（preventable_r157 / cc_driver で衝突、unpreventable で衝突速度が基準ドライバー超過）。最小 TTC の「—」は割り込み後に Ego が接近しなかった（先に減速した）ことを示します。

## カバレッジ（有効な具体シナリオのみ計上、主指標 1 行 = 1 セル）
重み付きカバレッジ 94.2% → 94.8%（重み = 暴露【仮定】× 危険度、coverage/SUMMARY.md 参照）

| セル | 変更前 | 変更後 | 目標 | 重み | 要求 |
|---|---|---|---|---|---|
| initial_gap 10–20 m × ego_speed 80–100 kph | 範囲外 | 3 | 3 | 0.0833 | ● |
| initial_gap 10–20 m × ego_speed 100–120 kph | 範囲外 | 3 | 3 | 0.1 | ● |
| initial_gap 20–40 m × ego_speed 80–100 kph | 3 | 3 | 3 | 0.44 |  |
| initial_gap 20–40 m × ego_speed 100–120 kph | 3 | 3 | 3 | 0.2 |  |
| initial_gap 40–60 m × ego_speed 80–100 kph | 3 | 3 | 3 | 0.32 |  |
| initial_gap 40–60 m × ego_speed 100–120 kph | 1 | 1 | 3 | 0.14 |  |
| initial_gap 60–80 m × ego_speed 80–100 kph | 3 | 3 | 3 | 0.3 |  |
| initial_gap 60–80 m × ego_speed 100–120 kph | 3 | 3 | 3 | 0.2 |  |
変更前は承認済み base の具体シナリオを現在のセルに再分類した値。「範囲外」は base の論理空間の外のセル。

## L5 視覚監査
- 状態: `done`（対象 2 件: cut_in_lht-REQ-7-c001, cut_in_lht-REQ-7-c004）

## 次のアクション
ゲート合格。`python -m src publish REQ-7` で PR を作成できます。

## エビデンス
- `evidence/requests/REQ-7/attempts.json`
- `evidence/requests/REQ-7/base_logical.osc`
- `evidence/requests/REQ-7/birdseye/cut_in_lht-REQ-7-c001.png`
- `evidence/requests/REQ-7/birdseye/cut_in_lht-REQ-7-c004.png`
- `evidence/requests/REQ-7/gates/L0.json`
- `evidence/requests/REQ-7/gates/L1.json`
- `evidence/requests/REQ-7/gates/L2.json`
- `evidence/requests/REQ-7/gates/L3.json`
- `evidence/requests/REQ-7/gates/L4.json`
- `evidence/requests/REQ-7/gates/L5.json`
- `evidence/requests/REQ-7/gates/L6.json`
- `evidence/requests/REQ-7/kpis/cut_in_lht-REQ-7-c001.counterfactual.json`
- `evidence/requests/REQ-7/kpis/cut_in_lht-REQ-7-c001.passive.json`
- `evidence/requests/REQ-7/kpis/cut_in_lht-REQ-7-c001.reference.json`
- `evidence/requests/REQ-7/kpis/cut_in_lht-REQ-7-c001.v3.3.json`
- `evidence/requests/REQ-7/kpis/cut_in_lht-REQ-7-c001.v3.4.json`
- `evidence/requests/REQ-7/kpis/cut_in_lht-REQ-7-c002.counterfactual.json`
- `evidence/requests/REQ-7/kpis/cut_in_lht-REQ-7-c002.passive.json`
- `evidence/requests/REQ-7/kpis/cut_in_lht-REQ-7-c002.reference.json`
- `evidence/requests/REQ-7/kpis/cut_in_lht-REQ-7-c002.v3.3.json`
- `evidence/requests/REQ-7/kpis/cut_in_lht-REQ-7-c002.v3.4.json`
- `evidence/requests/REQ-7/kpis/cut_in_lht-REQ-7-c003.counterfactual.json`
- `evidence/requests/REQ-7/kpis/cut_in_lht-REQ-7-c003.passive.json`
- `evidence/requests/REQ-7/kpis/cut_in_lht-REQ-7-c003.reference.json`
- `evidence/requests/REQ-7/kpis/cut_in_lht-REQ-7-c003.v3.3.json`
- `evidence/requests/REQ-7/kpis/cut_in_lht-REQ-7-c003.v3.4.json`
- `evidence/requests/REQ-7/kpis/cut_in_lht-REQ-7-c004.counterfactual.json`
- `evidence/requests/REQ-7/kpis/cut_in_lht-REQ-7-c004.passive.json`
- `evidence/requests/REQ-7/kpis/cut_in_lht-REQ-7-c004.reference.json`
- `evidence/requests/REQ-7/kpis/cut_in_lht-REQ-7-c004.v3.3.json`
- `evidence/requests/REQ-7/kpis/cut_in_lht-REQ-7-c004.v3.4.json`
- `evidence/requests/REQ-7/kpis/cut_in_lht-REQ-7-c005.counterfactual.json`
- `evidence/requests/REQ-7/kpis/cut_in_lht-REQ-7-c005.passive.json`
- `evidence/requests/REQ-7/kpis/cut_in_lht-REQ-7-c005.reference.json`
- `evidence/requests/REQ-7/kpis/cut_in_lht-REQ-7-c005.v3.3.json`
- `evidence/requests/REQ-7/kpis/cut_in_lht-REQ-7-c005.v3.4.json`
- `evidence/requests/REQ-7/kpis/cut_in_lht-REQ-7-c006.counterfactual.json`
- `evidence/requests/REQ-7/kpis/cut_in_lht-REQ-7-c006.passive.json`
- `evidence/requests/REQ-7/kpis/cut_in_lht-REQ-7-c006.reference.json`
- `evidence/requests/REQ-7/kpis/cut_in_lht-REQ-7-c006.v3.3.json`
- `evidence/requests/REQ-7/kpis/cut_in_lht-REQ-7-c006.v3.4.json`
- `evidence/requests/REQ-7/l5/cut_in_lht-REQ-7-c001.json`
- `evidence/requests/REQ-7/l5/cut_in_lht-REQ-7-c004.json`
- `evidence/requests/REQ-7/manifest.json`
- `evidence/requests/REQ-7/report.json`
- `evidence/requests/REQ-7/report.md`
- `library/highway/cut_in_lht/concrete/cut_in_lht-REQ-7-c001.osc`
- `library/highway/cut_in_lht/concrete/cut_in_lht-REQ-7-c002.osc`
- `library/highway/cut_in_lht/concrete/cut_in_lht-REQ-7-c003.osc`
- `library/highway/cut_in_lht/concrete/cut_in_lht-REQ-7-c004.osc`
- `library/highway/cut_in_lht/concrete/cut_in_lht-REQ-7-c005.osc`
- `library/highway/cut_in_lht/concrete/cut_in_lht-REQ-7-c006.osc`

## 試行履歴
| 試行 | exit | 状態 |
|---|---|---|
| 1 | 1 | ゲート不合格 |
| 2 | 0 | 合格 |
| 3 | 0 | 合格 |
