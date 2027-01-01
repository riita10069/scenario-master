# シナリオ生成レポート REQ-14

## サマリー
1. 回帰判定: **REGRESSION_SUSPECTED**（回帰の疑いあり、v3.3 → v3.4）
2. 分類: **out_of_range** / 結果: 合格（exit 0、試行 1/3）
3. 件数: 生成 6 / 棄却 0（うちシミュレーション前 0）/ 有効 6
4. 期待値違反 (FAIL): v3.3 0 件 → v3.4 3 件（preventable_r157 0→0, cc_driver 0→3, unpreventable 0→0）
5. カバレッジ（要求 2 セル）: 有効 0 → 6 件 / 目標 6 件、重み付き 94.2% → 94.7%

- 依頼: Issue #14 / 種別: `extend_space` / 起点: `ai_engineer` / 要約: 高速本線の右隣からの割り込みで初期車間10〜20 mを追加し、自車80〜120 km/h、速度差10〜30 km/hでSUT-A v3.3とv3.4を比較する
- 要求の副次軸（生成時のフィルタ。目標とカバレッジは主指標セルに射影）: rel_speed 10–30 kph
- 安全論証: S-HW-03

## 論理空間の変更（承認済み base との差分）
- パラメータ gap_at_lc_start を追加
- initial_gap: [20m..80m] -> [10m..80m]
- パラメータ intrusion_delay を追加
- パラメータ intrusion_depth を追加
- パラメータ intrusion_span を追加
- パラメータ mark_width を追加
- パラメータ target_width を追加
- 導出式 gap_at_lc_start: keep(（なし）) -> keep(gap_at_lc_start == initial_gap - rel_speed * cut_in_start)
- 導出式 intrusion_delay: keep(（なし）) -> keep(intrusion_delay == lane_change_time * (0.5 - intrusion_span / lane_offset * (1 + intrusion_span / lane_offset * intrusion_span / lane_offset * (1 / 6 + 3 / 40 * intrusion_span / lane_offset * intrusion_span / lane_offset)) / 3.141592654))
- 導出式 intrusion_depth: keep(（なし）) -> keep(intrusion_depth == 0.3m)
- 導出式 intrusion_span: keep(（なし）) -> keep(intrusion_span == target_width - mark_width - 2 * intrusion_depth)
- 導出式 mark_width: keep(（なし）) -> keep(mark_width == 0.15m)
- 導出式 target_width: keep(（なし）) -> keep(target_width == 2m)
- 制約を追加: keep(gap_at_lc_start > rel_speed * intrusion_delay)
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
生成 6 件（DSL 制約で事前除外 16 件）→ シミュレーション前に棄却 0 件 → passive シミュレーション 6 件 → 棄却合計 0 件 / 有効 6 件

| 要求セル | 必要数 | 生成 | 制約で事前除外 | 棄却 | 有効 |
|---|---|---|---|---|---|
| initial_gap 10–20 m × ego_speed 80–100 kph | 3 | 3 | 7 | 0 | 3 |
| initial_gap 10–20 m × ego_speed 100–120 kph | 3 | 3 | 9 | 0 | 3 |

## 有効な具体シナリオと期待値クラス（R157 §5.2.5.2 (a)(b)(c) と基準ドライバー）
| ID | パラメータ | 導出値 | クラス | (b) 可視時間 | (c) TTC_LaneIntrusion | 基準ドライバー |
|---|---|---|---|---|---|---|
| cut_in_lht-REQ-14-c001 | ego_speed=80kph, rel_speed=11kph, initial_gap=19.5m, lateral_speed=0.85mps, cut_in_start=1.6s | cut_in_speed=69kph, lane_offset=3.5m, lane_change_time=6.468s, gap_at_lc_start=14.61m, target_width=2m, mark_width=0.15m, intrusion_depth=0.3m, intrusion_span=1.25m, intrusion_delay=2.482s | `preventable_r157` | 横移動の可視時間 1.11s（≥ 0.72s） ✓ | TTC_LaneIntrusion 2.30s（> 0.60s） ✓ | 回避 (最小車間 11.9 m) |
| cut_in_lht-REQ-14-c002 | ego_speed=83kph, rel_speed=10kph, initial_gap=19.5m, lateral_speed=1.15mps, cut_in_start=1.3s | cut_in_speed=73kph, lane_offset=3.5m, lane_change_time=4.781s, gap_at_lc_start=15.89m, target_width=2m, mark_width=0.15m, intrusion_depth=0.3m, intrusion_span=1.25m, intrusion_delay=1.835s | `preventable_r157` | 横移動の可視時間 0.82s（≥ 0.72s） ✓ | TTC_LaneIntrusion 3.89s（> 0.58s） ✓ | 回避 (最小車間 13.1 m) |
| cut_in_lht-REQ-14-c003 | ego_speed=87kph, rel_speed=17kph, initial_gap=19.5m, lateral_speed=1.05mps, cut_in_start=1.8s | cut_in_speed=70kph, lane_offset=3.5m, lane_change_time=5.236s, gap_at_lc_start=11m, target_width=2m, mark_width=0.15m, intrusion_depth=0.3m, intrusion_span=1.25m, intrusion_delay=2.009s | `cc_driver` | 横移動の可視時間 0.90s（≥ 0.72s） ✓ | TTC_LaneIntrusion 0.32s（> 0.74s） ✗ | 回避 (最小車間 3.2 m) |
| cut_in_lht-REQ-14-c004 | ego_speed=108kph, rel_speed=17kph, initial_gap=17m, lateral_speed=1.3mps, cut_in_start=1.6s | cut_in_speed=91kph, lane_offset=3.5m, lane_change_time=4.229s, gap_at_lc_start=9.444m, target_width=2m, mark_width=0.15m, intrusion_depth=0.3m, intrusion_span=1.25m, intrusion_delay=1.623s | `cc_driver` | 横移動の可視時間 0.73s（≥ 0.72s） ✓ | TTC_LaneIntrusion 0.38s（> 0.74s） ✗ | 回避 (最小車間 2.5 m) |
| cut_in_lht-REQ-14-c005 | ego_speed=105kph, rel_speed=13kph, initial_gap=16.5m, lateral_speed=1.1mps, cut_in_start=1.1s | cut_in_speed=92kph, lane_offset=3.5m, lane_change_time=4.998s, gap_at_lc_start=12.53m, target_width=2m, mark_width=0.15m, intrusion_depth=0.3m, intrusion_span=1.25m, intrusion_delay=1.918s | `preventable_r157` | 横移動の可視時間 0.86s（≥ 0.72s） ✓ | TTC_LaneIntrusion 1.55s（> 0.65s） ✓ | 回避 (最小車間 7.6 m) |
| cut_in_lht-REQ-14-c006 | ego_speed=117kph, rel_speed=17kph, initial_gap=16.5m, lateral_speed=1.4mps, cut_in_start=1.7s | cut_in_speed=100kph, lane_offset=3.5m, lane_change_time=3.927s, gap_at_lc_start=8.472m, target_width=2m, mark_width=0.15m, intrusion_depth=0.3m, intrusion_span=1.25m, intrusion_delay=1.507s | `cc_driver` | 横移動の可視時間 0.67s（≥ 0.72s） ✗ | TTC_LaneIntrusion 0.29s（> 0.74s） ✗ | 回避 (最小車間 1.8 m) |

| クラス | 期待値 | 根拠 |
|---|---|---|
| `preventable_r157` | 衝突しないこと | R157 §5.2.5.2 |
| `cc_driver` | 衝突しないこと（C&C ドライバー以上） | R157 §5.2.7 / Annex 3 PM1 |
| `unpreventable` | 被害軽減（衝突速度 ≤ 基準ドライバー）・非作動にしない | R157 §5.2.5.4 |

## 回帰判定（v3.3 → v3.4、要求セルごと・最悪値）
| セル | 件数 | クラス内訳 r157/cc/unprev | FAIL (v3.3 → v3.4) | 判定 | 最小車間 m | 最小車間時間 s | 最小 TTC s | 理由 |
|---|---|---|---|---|---|---|---|---|
| initial_gap 10–20 m × ego_speed 80–100 kph | 3 | 2/1/0 | 0 → 1 | **REGRESSION_SUSPECTED** | 4.2 → 3.5 | 0.24 → 0.18 | — → 1.58 | 期待値違反 (FAIL) 0 → 1 件 |
| initial_gap 10–20 m × ego_speed 100–120 kph | 3 | 1/2/0 | 0 → 2 | **REGRESSION_SUSPECTED** | 2.3 → 1.9 | 0.08 → 0.07 | — → 0.97 | 期待値違反 (FAIL) 0 → 2 件 |

FAIL = クラスの期待値違反（preventable_r157 / cc_driver で衝突、unpreventable で衝突速度が基準ドライバー超過）。最小 TTC の「—」は割り込み後に Ego が接近しなかった（先に減速した）ことを示します。

## カバレッジ（有効な具体シナリオのみ計上、主指標 1 行 = 1 セル）
重み付きカバレッジ 94.2% → 94.7%（重み = 暴露【仮定】× 危険度、coverage/SUMMARY.md 参照）

| セル | 変更前 | 変更後 | 目標 | 重み | 要求 |
|---|---|---|---|---|---|
| initial_gap 10–20 m × ego_speed 80–100 kph | 範囲外 | 3 | 3 | 0.0667 | ● |
| initial_gap 10–20 m × ego_speed 100–120 kph | 範囲外 | 3 | 3 | 0.0833 | ● |
| initial_gap 20–40 m × ego_speed 80–100 kph | 3 | 3 | 3 | 0.44 |  |
| initial_gap 20–40 m × ego_speed 100–120 kph | 3 | 3 | 3 | 0.2 |  |
| initial_gap 40–60 m × ego_speed 80–100 kph | 3 | 3 | 3 | 0.32 |  |
| initial_gap 40–60 m × ego_speed 100–120 kph | 1 | 1 | 3 | 0.14 |  |
| initial_gap 60–80 m × ego_speed 80–100 kph | 3 | 3 | 3 | 0.3 |  |
| initial_gap 60–80 m × ego_speed 100–120 kph | 3 | 3 | 3 | 0.2 |  |
変更前は承認済み base の具体シナリオを現在のセルに再分類した値。「範囲外」は base の論理空間の外のセル。

## L5 視覚監査
- 状態: `done`（対象 2 件: cut_in_lht-REQ-14-c001, cut_in_lht-REQ-14-c004）

## 次のアクション
ゲート合格。`python -m src publish REQ-14` で PR を作成できます。

## エビデンス
- `evidence/requests/REQ-14/attempts.json`
- `evidence/requests/REQ-14/base_logical.osc`
- `evidence/requests/REQ-14/birdseye/cut_in_lht-REQ-14-c001.png`
- `evidence/requests/REQ-14/birdseye/cut_in_lht-REQ-14-c004.png`
- `evidence/requests/REQ-14/gates/L0.json`
- `evidence/requests/REQ-14/gates/L1.json`
- `evidence/requests/REQ-14/gates/L2.json`
- `evidence/requests/REQ-14/gates/L3.json`
- `evidence/requests/REQ-14/gates/L4.json`
- `evidence/requests/REQ-14/gates/L5.json`
- `evidence/requests/REQ-14/gates/L6.json`
- `evidence/requests/REQ-14/kpis/cut_in_lht-REQ-14-c001.counterfactual.json`
- `evidence/requests/REQ-14/kpis/cut_in_lht-REQ-14-c001.passive.json`
- `evidence/requests/REQ-14/kpis/cut_in_lht-REQ-14-c001.reference.json`
- `evidence/requests/REQ-14/kpis/cut_in_lht-REQ-14-c001.v3.3.json`
- `evidence/requests/REQ-14/kpis/cut_in_lht-REQ-14-c001.v3.4.json`
- `evidence/requests/REQ-14/kpis/cut_in_lht-REQ-14-c002.counterfactual.json`
- `evidence/requests/REQ-14/kpis/cut_in_lht-REQ-14-c002.passive.json`
- `evidence/requests/REQ-14/kpis/cut_in_lht-REQ-14-c002.reference.json`
- `evidence/requests/REQ-14/kpis/cut_in_lht-REQ-14-c002.v3.3.json`
- `evidence/requests/REQ-14/kpis/cut_in_lht-REQ-14-c002.v3.4.json`
- `evidence/requests/REQ-14/kpis/cut_in_lht-REQ-14-c003.counterfactual.json`
- `evidence/requests/REQ-14/kpis/cut_in_lht-REQ-14-c003.passive.json`
- `evidence/requests/REQ-14/kpis/cut_in_lht-REQ-14-c003.reference.json`
- `evidence/requests/REQ-14/kpis/cut_in_lht-REQ-14-c003.v3.3.json`
- `evidence/requests/REQ-14/kpis/cut_in_lht-REQ-14-c003.v3.4.json`
- `evidence/requests/REQ-14/kpis/cut_in_lht-REQ-14-c004.counterfactual.json`
- `evidence/requests/REQ-14/kpis/cut_in_lht-REQ-14-c004.passive.json`
- `evidence/requests/REQ-14/kpis/cut_in_lht-REQ-14-c004.reference.json`
- `evidence/requests/REQ-14/kpis/cut_in_lht-REQ-14-c004.v3.3.json`
- `evidence/requests/REQ-14/kpis/cut_in_lht-REQ-14-c004.v3.4.json`
- `evidence/requests/REQ-14/kpis/cut_in_lht-REQ-14-c005.counterfactual.json`
- `evidence/requests/REQ-14/kpis/cut_in_lht-REQ-14-c005.passive.json`
- `evidence/requests/REQ-14/kpis/cut_in_lht-REQ-14-c005.reference.json`
- `evidence/requests/REQ-14/kpis/cut_in_lht-REQ-14-c005.v3.3.json`
- `evidence/requests/REQ-14/kpis/cut_in_lht-REQ-14-c005.v3.4.json`
- `evidence/requests/REQ-14/kpis/cut_in_lht-REQ-14-c006.counterfactual.json`
- `evidence/requests/REQ-14/kpis/cut_in_lht-REQ-14-c006.passive.json`
- `evidence/requests/REQ-14/kpis/cut_in_lht-REQ-14-c006.reference.json`
- `evidence/requests/REQ-14/kpis/cut_in_lht-REQ-14-c006.v3.3.json`
- `evidence/requests/REQ-14/kpis/cut_in_lht-REQ-14-c006.v3.4.json`
- `evidence/requests/REQ-14/l5/cut_in_lht-REQ-14-c001.json`
- `evidence/requests/REQ-14/l5/cut_in_lht-REQ-14-c004.json`
- `evidence/requests/REQ-14/manifest.json`
- `evidence/requests/REQ-14/report.json`
- `evidence/requests/REQ-14/report.md`
- `library/highway/cut_in_lht/concrete/cut_in_lht-REQ-14-c001.osc`
- `library/highway/cut_in_lht/concrete/cut_in_lht-REQ-14-c002.osc`
- `library/highway/cut_in_lht/concrete/cut_in_lht-REQ-14-c003.osc`
- `library/highway/cut_in_lht/concrete/cut_in_lht-REQ-14-c004.osc`
- `library/highway/cut_in_lht/concrete/cut_in_lht-REQ-14-c005.osc`
- `library/highway/cut_in_lht/concrete/cut_in_lht-REQ-14-c006.osc`

## 試行履歴
| 試行 | exit | 状態 |
|---|---|---|
| 1 | 0 | 合格 |
