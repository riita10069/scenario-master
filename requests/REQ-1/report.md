# シナリオ生成レポート REQ-1

- 依頼: Issue #1 / 種別: `extend_space` / 分類: **out_of_range**
- 結果: **合格（exit 0）** / 試行 2/3
- 要約: 高速道路で右隣から低速車が割り込む初期車間10〜20 mの条件でSUT-A v3.3とv3.4を比較する
- 回帰判定 (v3.3 → v3.4): **REGRESSION_SUSPECTED**（回帰の疑いあり）

## 論理空間の変更（承認済み base との差分）
- initial_gap: [20m..80m] -> [10m..80m]
- 制約を追加: keep(initial_gap > rel_speed * (cut_in_start + lane_change_time * 0.387))
- cover(gap_x_ego): items: [initial_gap, ego_speed], target: 3, text: "initial gap x ego speed" -> （削除）
- cover(gap_x_ego_x_rel): （なし） -> items: [initial_gap, ego_speed, rel_speed], target: 3, text: "初期車間 × 自車速度 × 相対速度"
- cover(initial_gap): unit: m, buckets: [20, 40, 60, 80] -> unit: m, buckets: [10, 20, 40, 60, 80]

## 生成と判定
生成 12 件（DSL 制約で事前除外 143 件）→ ゲート事前判定で棄却 0 件 → passive シミュレーション 12 件 → 棄却合計 0 件 / 有効 12 件

| 要求セル | 必要数 | 生成 | 制約で事前除外 | 棄却 | 有効 | DSL 上到達可能な範囲（セル 4 分割） |
|---|---|---|---|---|---|---|
| initial_gap 10–20 m × ego_speed 80–100 kph × rel_speed 10–20 kph | 3 | 3 | 4 | 0 | 3 | initial_gap: 4/4 区間（10–12.5, 12.5–15, 15–17.5, 17.5–20 m）; ego_speed: 4/4 区間（80–85, 85–90, 90–95, 95–100 kph）; rel_speed: 4/4 区間（10–12.5, 12.5–15, 15–17.5, 17.5–20 kph） |
| initial_gap 10–20 m × ego_speed 80–100 kph × rel_speed 20–30 kph | 3 | 3 | 100 | 0 | 3 | initial_gap: 3/4 区間（12.5–15, 15–17.5, 17.5–20 m）; ego_speed: 4/4 区間（80–85, 85–90, 90–95, 95–100 kph）; rel_speed: 4/4 区間（20–22.5, 22.5–25, 25–27.5, 27.5–30 kph） |
| initial_gap 10–20 m × ego_speed 100–120 kph × rel_speed 10–20 kph | 3 | 3 | 3 | 0 | 3 | initial_gap: 4/4 区間（10–12.5, 12.5–15, 15–17.5, 17.5–20 m）; ego_speed: 4/4 区間（100–105, 105–110, 110–115, 115–120 kph）; rel_speed: 4/4 区間（10–12.5, 12.5–15, 15–17.5, 17.5–20 kph） |
| initial_gap 10–20 m × ego_speed 100–120 kph × rel_speed 20–30 kph | 3 | 3 | 36 | 0 | 3 | initial_gap: 3/4 区間（12.5–15, 15–17.5, 17.5–20 m）; ego_speed: 4/4 区間（100–105, 105–110, 110–115, 115–120 kph）; rel_speed: 4/4 区間（20–22.5, 22.5–25, 25–27.5, 27.5–30 kph） |

## 有効な具体シナリオと期待値クラス（R157 §5.2.5.2 (a)(b)(c) と基準ドライバー）
| ID | パラメータ | 導出値 | クラス | (b) 可視時間 | (c) TTC_LaneIntrusion | 基準ドライバー |
|---|---|---|---|---|---|---|
| REQ-1-c001 | ego_speed=90kph, rel_speed=12kph, initial_gap=19.5m, lateral_speed=0.95mps, cut_in_start=1s | cut_in_speed=78kph, lane_offset=3.575m, lane_change_time=5.911s | `preventable_r157` | 横移動の可視時間 1.04s（≥ 0.72s） ✓ | TTC_LaneIntrusion 2.57s（> 0.63s） ✓ | 回避 (最小車間 12.6 m) |
| REQ-1-c002 | ego_speed=92kph, rel_speed=14kph, initial_gap=13m, lateral_speed=1.7mps, cut_in_start=1.1s | cut_in_speed=78kph, lane_offset=3.575m, lane_change_time=3.303s | `cc_driver` | 横移動の可視時間 0.58s（≥ 0.72s） ✗ | TTC_LaneIntrusion 0.97s（> 0.67s） ✓ | 回避 (最小車間 4.2 m) |
| REQ-1-c003 | ego_speed=81kph, rel_speed=13kph, initial_gap=13.5m, lateral_speed=1.6mps, cut_in_start=1.2s | cut_in_speed=68kph, lane_offset=3.575m, lane_change_time=3.51s | `cc_driver` | 横移動の可視時間 0.62s（≥ 0.72s） ✗ | TTC_LaneIntrusion 1.18s（> 0.65s） ✓ | 回避 (最小車間 5.0 m) |
| REQ-1-c004 | ego_speed=95kph, rel_speed=24kph, initial_gap=19m, lateral_speed=1.8mps, cut_in_start=1.3s | cut_in_speed=71kph, lane_offset=3.575m, lane_change_time=3.12s | `cc_driver` | 横移動の可視時間 0.55s（≥ 0.72s） ✗ | TTC_LaneIntrusion 0.34s（> 0.91s） ✗ | 回避 (最小車間 0.3 m) |
| REQ-1-c005 | ego_speed=84kph, rel_speed=21kph, initial_gap=19.5m, lateral_speed=1.8mps, cut_in_start=1.1s | cut_in_speed=63kph, lane_offset=3.575m, lane_change_time=3.12s | `cc_driver` | 横移動の可視時間 0.55s（≥ 0.72s） ✗ | TTC_LaneIntrusion 1.04s（> 0.84s） ✓ | 回避 (最小車間 4.8 m) |
| REQ-1-c006 | ego_speed=87kph, rel_speed=21kph, initial_gap=18.5m, lateral_speed=1.55mps, cut_in_start=1.6s | cut_in_speed=66kph, lane_offset=3.575m, lane_change_time=3.623s | `cc_driver` | 横移動の可視時間 0.64s（≥ 0.72s） ✗ | TTC_LaneIntrusion 0.17s（> 0.84s） ✗ | 回避 (最小車間 0.3 m) |
| REQ-1-c007 | ego_speed=101kph, rel_speed=17kph, initial_gap=18.5m, lateral_speed=1.2mps, cut_in_start=1.1s | cut_in_speed=84kph, lane_offset=3.575m, lane_change_time=4.68s | `preventable_r157` | 横移動の可視時間 0.83s（≥ 0.72s） ✓ | TTC_LaneIntrusion 1.01s（> 0.74s） ✓ | 回避 (最小車間 6.1 m) |
| REQ-1-c008 | ego_speed=102kph, rel_speed=14kph, initial_gap=12.5m, lateral_speed=1.7mps, cut_in_start=1.3s | cut_in_speed=88kph, lane_offset=3.575m, lane_change_time=3.303s | `cc_driver` | 横移動の可視時間 0.58s（≥ 0.72s） ✗ | TTC_LaneIntrusion 0.64s（> 0.67s） ✗ | 回避 (最小車間 2.9 m) |
| REQ-1-c009 | ego_speed=105kph, rel_speed=17kph, initial_gap=14.5m, lateral_speed=1.8mps, cut_in_start=1.2s | cut_in_speed=88kph, lane_offset=3.575m, lane_change_time=3.12s | `cc_driver` | 横移動の可視時間 0.55s（≥ 0.72s） ✗ | TTC_LaneIntrusion 0.67s（> 0.74s） ✗ | 回避 (最小車間 2.8 m) |
| REQ-1-c010 | ego_speed=108kph, rel_speed=26kph, initial_gap=19.5m, lateral_speed=1.55mps, cut_in_start=1.1s | cut_in_speed=82kph, lane_offset=3.575m, lane_change_time=3.623s | `unpreventable` | 横移動の可視時間 0.64s（≥ 0.72s） ✗ | TTC_LaneIntrusion 0.20s（> 0.95s） ✗ | 衝突 (相対 26.0 km/h) |
| REQ-1-c011 | ego_speed=101kph, rel_speed=20kph, initial_gap=15.5m, lateral_speed=1.3mps, cut_in_start=1s | cut_in_speed=81kph, lane_offset=3.575m, lane_change_time=4.32s | `cc_driver` | 横移動の可視時間 0.76s（≥ 0.72s） ✓ | TTC_LaneIntrusion 0.12s（> 0.81s） ✗ | 回避 (最小車間 0.9 m) |
| REQ-1-c012 | ego_speed=112kph, rel_speed=23kph, initial_gap=16m, lateral_speed=1.6mps, cut_in_start=1.1s | cut_in_speed=89kph, lane_offset=3.575m, lane_change_time=3.51s | `cc_driver` | 横移動の可視時間 0.62s（≥ 0.72s） ✗ | TTC_LaneIntrusion 0.05s（> 0.88s） ✗ | 回避 (最小車間 — m) |

| クラス | 期待値 | 根拠 |
|---|---|---|
| `preventable_r157` | 衝突しないこと | R157 §5.2.5.2 |
| `cc_driver` | 衝突しないこと（C&C ドライバー以上） | R157 §5.2.7 / Annex 3 PM1 |
| `unpreventable` | 被害軽減（衝突速度 ≤ 基準ドライバー）・非作動にしない | R157 §5.2.5.4 |

## 回帰判定（v3.3 → v3.4、要求セルごと・最悪値）
| セル | 件数 | クラス内訳 r157/cc/unprev | FAIL (v3.3 → v3.4) | 判定 | 最小車間 m | 最小車間時間 s | 最小 TTC s | 理由 |
|---|---|---|---|---|---|---|---|---|
| initial_gap 10–20 m × ego_speed 80–100 kph × rel_speed 10–20 kph | 3 | 1/2/0 | 0 → 0 | **REGRESSION_SUSPECTED** | 4.4 → 0.2 | 0.21 → 0.01 | — → 0.32 | 最小車間 4.4 m → 0.2 m; 最小 TTC — → 0.32 s; 危険域（TTC < 2 s または車間時間 < 0.5 s）に入る |
| initial_gap 10–20 m × ego_speed 80–100 kph × rel_speed 20–30 kph | 3 | 0/3/0 | 0 → 3 | **REGRESSION_SUSPECTED** | 0.9 → -0.2 | 0.05 → -0.01 | 0.64 → -0.03 | 期待値違反 (FAIL) 0 → 3 件 |
| initial_gap 10–20 m × ego_speed 100–120 kph × rel_speed 10–20 kph | 3 | 1/2/0 | 0 → 0 | **REGRESSION_SUSPECTED** | 3.1 → 0.0 | 0.13 → 0.00 | 6.32 → 0.00 | 最小車間 3.1 m → 0.0 m; 最小 TTC 6.32 s → 0.00 s; 危険域（TTC < 2 s または車間時間 < 0.5 s）に入る |
| initial_gap 10–20 m × ego_speed 100–120 kph × rel_speed 20–30 kph | 3 | 0/2/1 | 1 → 1 | **NO_REGRESSION** | 0.2 → — | 0.01 → — | 0.23 → — | — |

FAIL = クラスの期待値違反（preventable_r157 / cc_driver で衝突、unpreventable で衝突速度が基準ドライバー超過）。最小 TTC の「—」は割り込み後に Ego が接近しなかった（先に減速した）ことを示します。

## カバレッジ（有効な具体シナリオのみ計上）
| セル | 変更前 | 変更後 | 目標 | 要求 |
|---|---|---|---|---|
| initial_gap 10–20 m × ego_speed 80–100 kph × rel_speed 10–20 kph | 範囲外 | 3 | 3 | ● |
| initial_gap 10–20 m × ego_speed 80–100 kph × rel_speed 20–30 kph | 範囲外 | 3 | 3 | ● |
| initial_gap 10–20 m × ego_speed 80–100 kph × rel_speed 30–40 kph | 範囲外 | 0 | 3 |  |
| initial_gap 10–20 m × ego_speed 100–120 kph × rel_speed 10–20 kph | 範囲外 | 3 | 3 | ● |
| initial_gap 10–20 m × ego_speed 100–120 kph × rel_speed 20–30 kph | 範囲外 | 3 | 3 | ● |
| initial_gap 10–20 m × ego_speed 100–120 kph × rel_speed 30–40 kph | 範囲外 | 0 | 3 |  |
| initial_gap 20–40 m × ego_speed 80–100 kph × rel_speed 10–20 kph | 範囲外 | 1 | 3 |  |
| initial_gap 20–40 m × ego_speed 80–100 kph × rel_speed 20–30 kph | 範囲外 | 1 | 3 |  |
| initial_gap 20–40 m × ego_speed 80–100 kph × rel_speed 30–40 kph | 範囲外 | 1 | 3 |  |
| initial_gap 20–40 m × ego_speed 100–120 kph × rel_speed 10–20 kph | 範囲外 | 2 | 3 |  |
| initial_gap 20–40 m × ego_speed 100–120 kph × rel_speed 20–30 kph | 範囲外 | 1 | 3 |  |
| initial_gap 20–40 m × ego_speed 100–120 kph × rel_speed 30–40 kph | 範囲外 | 0 | 3 |  |
| initial_gap 40–60 m × ego_speed 80–100 kph × rel_speed 10–20 kph | 範囲外 | 0 | 3 |  |
| initial_gap 40–60 m × ego_speed 80–100 kph × rel_speed 20–30 kph | 範囲外 | 3 | 3 |  |
| initial_gap 40–60 m × ego_speed 80–100 kph × rel_speed 30–40 kph | 範囲外 | 0 | 3 |  |
| initial_gap 40–60 m × ego_speed 100–120 kph × rel_speed 10–20 kph | 範囲外 | 0 | 3 |  |
| initial_gap 40–60 m × ego_speed 100–120 kph × rel_speed 20–30 kph | 範囲外 | 1 | 3 |  |
| initial_gap 40–60 m × ego_speed 100–120 kph × rel_speed 30–40 kph | 範囲外 | 0 | 3 |  |
| initial_gap 60–80 m × ego_speed 80–100 kph × rel_speed 10–20 kph | 範囲外 | 0 | 3 |  |
| initial_gap 60–80 m × ego_speed 80–100 kph × rel_speed 20–30 kph | 範囲外 | 0 | 3 |  |
| initial_gap 60–80 m × ego_speed 80–100 kph × rel_speed 30–40 kph | 範囲外 | 3 | 3 |  |
| initial_gap 60–80 m × ego_speed 100–120 kph × rel_speed 10–20 kph | 範囲外 | 0 | 3 |  |
| initial_gap 60–80 m × ego_speed 100–120 kph × rel_speed 20–30 kph | 範囲外 | 1 | 3 |  |
| initial_gap 60–80 m × ego_speed 100–120 kph × rel_speed 30–40 kph | 範囲外 | 2 | 3 |  |

## 承認済み空間への影響
- 追加された制約は、要求セル以外の既存承認空間 6 セル中 **3 セル**で、これまで隠れていた不成立の組合せも事前に除外します（承認空間から抽出した 36 件のうち ゲート不合格 7 件中 6 件を除外、合格 29 件中 1 件も除外）。
- 既存の承認済み具体シナリオ 16 件中 0 件が新しい論理空間の制約外です。

## 次のアクション
ゲート合格。`python -m factory publish REQ-1` で PR を作成できます。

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
