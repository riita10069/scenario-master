# シナリオ生成レポート REQ-3

## サマリー
1. 回帰判定: **REGRESSION_SUSPECTED**（回帰の疑いあり、v3.3 → v3.4）
2. 分類: **out_of_range** / 結果: 合格（exit 0、試行 3/3）
3. 件数: 生成 6 / 棄却 0（うちシミュレーション前 0）/ 有効 6
4. 期待値違反 (FAIL): v3.3 0 件 → v3.4 5 件（preventable_r157 0→1, cc_driver 0→4, unpreventable 0→0）
5. カバレッジ（要求 2 セル）: 有効 0 → 6 件 / 目標 6 件

- 依頼: Issue #3 / 種別: `extend_space` / 要約: 高速本線で右隣から割り込む低速車との初期車間を10 mまで拡張し、SUT-A v3.3とv3.4を比較する
- 要求の副次軸（生成時のフィルタ。目標とカバレッジは主指標セルに射影）: rel_speed 10–30 kph

## 論理空間の変更（承認済み base との差分）
- initial_gap: [20m..80m] -> [10m..80m]
- 制約を追加: keep(initial_gap > rel_speed * (cut_in_start + lane_change_time * (0.5 - ((2m - 0.15m - 2 * 0.3m) / lane_offset) * (1 - 17 / 60 * ((2m - 0.15m - 2 * 0.3m) / lane_offset) * ((2m - 0.15m - 2 * 0.3m) / lane_offset)) / (1 - 9 / 20 * ((2m - 0.15m - 2 * 0.3m) / lane_offset) * ((2m - 0.15m - 2 * 0.3m) / lane_offset)) / 3.141592653589793)))
- cover(initial_gap): unit: m, buckets: [20, 40, 60, 80] -> unit: m, buckets: [10, 20, 40, 60, 80]

## 生成と判定
生成 6 件（DSL 制約で事前除外 15 件）→ ゲート事前判定で棄却 0 件 → passive シミュレーション 6 件 → 棄却合計 0 件 / 有効 6 件

| 要求セル | 必要数 | 生成 | 制約で事前除外 | 棄却 | 有効 | DSL 上到達可能な範囲（セル 4 分割） |
|---|---|---|---|---|---|---|
| initial_gap 10–20 m × ego_speed 80–100 kph | 3 | 3 | 7 | 0 | 3 | initial_gap: 4/4 区間（10–12.5, 12.5–15, 15–17.5, 17.5–20 m）; ego_speed: 4/4 区間（80–85, 85–90, 90–95, 95–100 kph） |
| initial_gap 10–20 m × ego_speed 100–120 kph | 3 | 3 | 8 | 0 | 3 | initial_gap: 4/4 区間（10–12.5, 12.5–15, 15–17.5, 17.5–20 m）; ego_speed: 4/4 区間（100–105, 105–110, 110–115, 115–120 kph） |

## 有効な具体シナリオと期待値クラス（R157 §5.2.5.2 (a)(b)(c) と基準ドライバー）
| ID | パラメータ | 導出値 | クラス | (b) 可視時間 | (c) TTC_LaneIntrusion | 基準ドライバー |
|---|---|---|---|---|---|---|
| REQ-3-c001 | ego_speed=83kph, rel_speed=13kph, initial_gap=12.5m, lateral_speed=1.55mps, cut_in_start=2s | cut_in_speed=70kph, lane_offset=3.575m, lane_change_time=3.623s | `cc_driver` | 横移動の可視時間 0.64s（≥ 0.72s） ✗ | TTC_LaneIntrusion 0.06s（> 0.65s） ✗ | 回避 (最小車間 0.9 m) |
| REQ-3-c002 | ego_speed=89kph, rel_speed=17kph, initial_gap=11.5m, lateral_speed=1.7mps, cut_in_start=1.1s | cut_in_speed=72kph, lane_offset=3.575m, lane_change_time=3.303s | `cc_driver` | 横移動の可視時間 0.58s（≥ 0.72s） ✗ | TTC_LaneIntrusion 0.06s（> 0.74s） ✗ | 回避 (最小車間 0.3 m) |
| REQ-3-c003 | ego_speed=94kph, rel_speed=10kph, initial_gap=11.5m, lateral_speed=1mps, cut_in_start=1.7s | cut_in_speed=84kph, lane_offset=3.575m, lane_change_time=5.616s | `cc_driver` | 横移動の可視時間 0.99s（≥ 0.72s） ✓ | TTC_LaneIntrusion 0.27s（> 0.58s） ✗ | 回避 (最小車間 4.7 m) |
| REQ-3-c004 | ego_speed=100kph, rel_speed=10kph, initial_gap=11m, lateral_speed=0.85mps, cut_in_start=1.1s | cut_in_speed=90kph, lane_offset=3.575m, lane_change_time=6.607s | `cc_driver` | 横移動の可視時間 1.16s（≥ 0.72s） ✓ | TTC_LaneIntrusion 0.31s（> 0.58s） ✗ | 回避 (最小車間 6.7 m) |
| REQ-3-c005 | ego_speed=100kph, rel_speed=15kph, initial_gap=14.5m, lateral_speed=1.3mps, cut_in_start=1s | cut_in_speed=85kph, lane_offset=3.575m, lane_change_time=4.32s | `preventable_r157` | 横移動の可視時間 0.76s（≥ 0.72s） ✓ | TTC_LaneIntrusion 0.81s（> 0.70s） ✓ | 回避 (最小車間 4.4 m) |
| REQ-3-c006 | ego_speed=115kph, rel_speed=10kph, initial_gap=19.5m, lateral_speed=1.25mps, cut_in_start=1.4s | cut_in_speed=105kph, lane_offset=3.575m, lane_change_time=4.492s | `preventable_r157` | 横移動の可視時間 0.79s（≥ 0.72s） ✓ | TTC_LaneIntrusion 3.88s（> 0.58s） ✓ | 回避 (最小車間 13.1 m) |

| クラス | 期待値 | 根拠 |
|---|---|---|
| `preventable_r157` | 衝突しないこと | R157 §5.2.5.2 |
| `cc_driver` | 衝突しないこと（C&C ドライバー以上） | R157 §5.2.7 / Annex 3 PM1 |
| `unpreventable` | 被害軽減（衝突速度 ≤ 基準ドライバー）・非作動にしない | R157 §5.2.5.4 |

## 回帰判定（v3.3 → v3.4、要求セルごと・最悪値）
| セル | 件数 | クラス内訳 r157/cc/unprev | FAIL (v3.3 → v3.4) | 判定 | 最小車間 m | 最小車間時間 s | 最小 TTC s | 理由 |
|---|---|---|---|---|---|---|---|---|
| initial_gap 10–20 m × ego_speed 80–100 kph | 3 | 0/3/0 | 0 → 3 | **REGRESSION_SUSPECTED** | 0.5 → — | 0.03 → — | 1.60 → — | 期待値違反 (FAIL) 0 → 3 件 |
| initial_gap 10–20 m × ego_speed 100–120 kph | 3 | 2/1/0 | 0 → 2 | **REGRESSION_SUSPECTED** | 5.0 → -0.1 | 0.22 → -0.00 | — → -0.03 | 期待値違反 (FAIL) 0 → 2 件 |

FAIL = クラスの期待値違反（preventable_r157 / cc_driver で衝突、unpreventable で衝突速度が基準ドライバー超過）。最小 TTC の「—」は割り込み後に Ego が接近しなかった（先に減速した）ことを示します。

## カバレッジ（有効な具体シナリオのみ計上、主指標 1 行 = 1 セル）
| セル | 変更前 | 変更後 | 目標 | 要求 |
|---|---|---|---|---|
| initial_gap 10–20 m × ego_speed 80–100 kph | 範囲外 | 3 | 3 | ● |
| initial_gap 10–20 m × ego_speed 100–120 kph | 範囲外 | 3 | 3 | ● |
| initial_gap 20–40 m × ego_speed 80–100 kph | 3 | 3 | 3 |  |
| initial_gap 20–40 m × ego_speed 100–120 kph | 3 | 3 | 3 |  |
| initial_gap 40–60 m × ego_speed 80–100 kph | 3 | 3 | 3 |  |
| initial_gap 40–60 m × ego_speed 100–120 kph | 1 | 1 | 3 |  |
| initial_gap 60–80 m × ego_speed 80–100 kph | 3 | 3 | 3 |  |
| initial_gap 60–80 m × ego_speed 100–120 kph | 3 | 3 | 3 |  |
変更前は承認済み base の具体シナリオを現在のセルに再分類した値。「範囲外」は base の論理空間の外のセル。

## 承認済み空間への影響
- 追加された制約は、要求セル以外の既存承認空間 6 セル中 **2 セル**で、これまで隠れていた不成立の組合せも事前に除外します（承認空間から抽出した 36 件のうち ゲート不合格 4 件中 4 件を除外、合格 32 件中 0 件も除外）。
- 既存の承認済み具体シナリオ 16 件中 0 件が新しい論理空間の制約外です。

## 次のアクション
ゲート合格。`python -m factory publish REQ-3` で PR を作成できます。

## エビデンス
- `evidence/manifest.json`
- `evidence/coverage.svg`
- `evidence/regression.svg`
- `evidence/rejected_example.svg`

## 試行履歴
| 試行 | exit | 状態 |
|---|---|---|
| 1 | 1 | ゲート不合格 |
| 2 | 0 | 合格 |
| 3 | 0 | 合格 |
