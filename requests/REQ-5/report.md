# シナリオ生成レポート REQ-5

## サマリー
1. 回帰判定: **REGRESSION_SUSPECTED**（回帰の疑いあり、v3.3 → v3.4）
2. 分類: **in_range** / 結果: 合格（exit 0、試行 1/3）
3. 件数: 生成 2 / 棄却 0（うちシミュレーション前 0）/ 有効 2
4. 期待値違反 (FAIL): v3.3 0 件 → v3.4 2 件（preventable_r157 0→0, cc_driver 0→2, unpreventable 0→0）
5. カバレッジ（要求 1 セル）: 有効 1 → 3 件 / 目標 3 件

- 依頼: Issue #5 / 種別: `fill_coverage` / 要約: 割り込みの初期車間40〜60 m・自車速度100〜120 km/hのセルに不足分を追加し、v3.3とv3.4を比較する

## 論理空間の変更（承認済み base との差分）
- 変更なし（承認済み空間の範囲内）

## 生成と判定
生成 2 件（DSL 制約で事前除外 0 件）→ ゲート事前判定で棄却 0 件 → passive シミュレーション 2 件 → 棄却合計 0 件 / 有効 2 件

| 要求セル | 必要数 | 生成 | 制約で事前除外 | 棄却 | 有効 | DSL 上到達可能な範囲（セル 4 分割） |
|---|---|---|---|---|---|---|
| initial_gap 40–60 m × ego_speed 100–120 kph | 2 | 2 | 0 | 0 | 2 | initial_gap: 4/4 区間（40–45, 45–50, 50–55, 55–60 m）; ego_speed: 4/4 区間（100–105, 105–110, 110–115, 115–120 kph） |

## 有効な具体シナリオと期待値クラス（R157 §5.2.5.2 (a)(b)(c) と基準ドライバー）
| ID | パラメータ | 導出値 | クラス | (b) 可視時間 | (c) TTC_LaneIntrusion | 基準ドライバー |
|---|---|---|---|---|---|---|
| REQ-5-c001 | ego_speed=114kph, rel_speed=33kph, initial_gap=43.5m, lateral_speed=1.05mps, cut_in_start=2.1s | cut_in_speed=81kph, lane_offset=3.575m, lane_change_time=5.348s | `cc_driver` | 横移動の可視時間 0.94s（≥ 0.72s） ✓ | TTC_LaneIntrusion 0.58s（> 1.11s） ✗ | 回避 (最小車間 3.4 m) |
| REQ-5-c002 | ego_speed=107kph, rel_speed=32kph, initial_gap=46.5m, lateral_speed=1.4mps, cut_in_start=2.3s | cut_in_speed=75kph, lane_offset=3.575m, lane_change_time=4.011s | `cc_driver` | 横移動の可視時間 0.71s（≥ 0.72s） ✗ | TTC_LaneIntrusion 1.38s（> 1.09s） ✓ | 回避 (最小車間 8.8 m) |

| クラス | 期待値 | 根拠 |
|---|---|---|
| `preventable_r157` | 衝突しないこと | R157 §5.2.5.2 |
| `cc_driver` | 衝突しないこと（C&C ドライバー以上） | R157 §5.2.7 / Annex 3 PM1 |
| `unpreventable` | 被害軽減（衝突速度 ≤ 基準ドライバー）・非作動にしない | R157 §5.2.5.4 |

## 回帰判定（v3.3 → v3.4、要求セルごと・最悪値）
| セル | 件数 | クラス内訳 r157/cc/unprev | FAIL (v3.3 → v3.4) | 判定 | 最小車間 m | 最小車間時間 s | 最小 TTC s | 理由 |
|---|---|---|---|---|---|---|---|---|
| initial_gap 40–60 m × ego_speed 100–120 kph | 2 | 0/2/0 | 0 → 2 | **REGRESSION_SUSPECTED** | 4.3 → -0.2 | 0.19 → -0.01 | 2.25 → -0.03 | 期待値違反 (FAIL) 0 → 2 件 |

FAIL = クラスの期待値違反（preventable_r157 / cc_driver で衝突、unpreventable で衝突速度が基準ドライバー超過）。最小 TTC の「—」は割り込み後に Ego が接近しなかった（先に減速した）ことを示します。

## カバレッジ（有効な具体シナリオのみ計上、主指標 1 行 = 1 セル）
| セル | 変更前 | 変更後 | 目標 | 要求 |
|---|---|---|---|---|
| initial_gap 10–20 m × ego_speed 80–100 kph | 3 | 3 | 3 |  |
| initial_gap 10–20 m × ego_speed 100–120 kph | 3 | 3 | 3 |  |
| initial_gap 20–40 m × ego_speed 80–100 kph | 3 | 3 | 3 |  |
| initial_gap 20–40 m × ego_speed 100–120 kph | 3 | 3 | 3 |  |
| initial_gap 40–60 m × ego_speed 80–100 kph | 3 | 3 | 3 |  |
| initial_gap 40–60 m × ego_speed 100–120 kph | 1 | 3 | 3 | ● |
| initial_gap 60–80 m × ego_speed 80–100 kph | 3 | 3 | 3 |  |
| initial_gap 60–80 m × ego_speed 100–120 kph | 3 | 3 | 3 |  |
変更前は承認済み base の具体シナリオを現在のセルに再分類した値。「範囲外」は base の論理空間の外のセル。

## 承認済み空間への影響
- 既存の承認済み具体シナリオ 22 件中 0 件が新しい論理空間の制約外です。

## 次のアクション
ゲート合格。`python -m factory publish REQ-5` で PR を作成できます。

## エビデンス
- `evidence/manifest.json`
- `evidence/coverage.svg`
- `evidence/regression.svg`

## 試行履歴
| 試行 | exit | 状態 |
|---|---|---|
| 1 | 0 | 合格 |
