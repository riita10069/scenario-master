# 機能シナリオ LS-HWY-CUTIN-LHT: 自専道本線のカットイン（左側通行）

## 1. 自然言語による記述

日本の自動車専用道路の本線（同方向 2 車線以上、中央分離あり、直線）を自車（Ego）が走行車線（左側・外側の車線）で定速走行している。
追越車線（右側・中央分離帯側の車線）を自車より遅い一定速度で走る他車（cut_in_vehicle）が、自車の前方で自車線へ車線変更する（カットイン）。
車線変更は正弦波状の横移動で、完了後も他車は一定速度を保つ。評価対象は、割込み後の縦方向の衝突リスクに対する自車（SUT）の応答である。

- 自車速度 Ve0: 80–120 km/h（施行令 §27・道交法 §22-1）
- 相対速度 Ve0 − Vo0: 10–40 km/h、相手車速度 Vo0 ≥ 50 km/h（R157-01 §5.2.5.2(a)、施行令 §27-3）
- 初期車間 dx0（バンパー間）: 20–80 m（R157-01 Annex 3 Table 2、JAMA 抽出条件 dx0 ≤ 100 m）
- ピーク横速度 Vy: 0.8–1.8 m/s（JAMA Ver4.0 §6、Fig.103）
- 危険あり: 受動自車で車線変更完了時の TTC ≤ 4 s（R157-01 Annex 3 Fig.2 注、JAMA §6.3.1）

論理空間の正本は `cut_in_lht.osc`、評価 KPI と基準は `tests/acc_safety.osc` です。

## 2. 3 外乱分類（JAMA Ver4.0 §3.4 / ISO 34502）

| 外乱 | 本ファミリーでの扱い |
|---|---|
| 交通外乱（§3.4.1） | **対象**。JAMA 図23 No.4「本線・自車レーンキープ・隣接車のカットイン」。周辺車両 1 台、自車の前方右側から自車線へ |
| 認識外乱（§3.4.2） | 対象外（センサモデルなし。理想認識を仮定）。遮蔽・悪天候は別ファミリー |
| 車両運動外乱（§3.4.3） | 対象外（乾燥・直線・平坦路、横風なし） |

## 3. タグ（taxonomy/tags.yaml）

`dynamic_entities.lateral_action.lane_change.cut_in`、`dynamic_entities.longitudinal_action.keep_speed`、`dynamic_entities.role.challenger`、
`scenery.road_type.motorway`、`scenery.lanes.multi_lane_same_direction`、`scenery.traffic_rule.left_hand_traffic`、`additional.disturbance.traffic` ほか（manifest.yaml）。

## 4. ODD（taxonomy/odd.yaml）

ODD-01 日本、ODD-04 自専道、ODD-08 直線、ODD-09 中央分離、ODD-12 車線幅 3.5 m、ODD-15 左側通行、ODD-16 50–120 km/h、
ODD-22 乾燥路、ODD-29 降雨なし、ODD-32 昼間、ODD-34 乗用車。

## 5. 安全論証との対応（safety_case/cases.yaml）

- S-HW-03（JAMA No.4 本線カットイン）: 本ファミリーで実装。
- S-HW-11（No.20 合流部）、S-HW-19（No.32 分岐部）、S-HW-26（渋滞内の低速カットイン）: 本線直線・80–120 km/h の範囲で部分的に裏付け。合流・分岐形状と低速域は未実装。

## 6. 期待クラス（R157）

有効な具体シナリオは SUT 非依存の受動自車で判定し、`preventable_r157`（§5.2.5.2 (a)–(c) 成立 → 衝突しないこと）、
`cc_driver`（基準ドライバー PM1 が回避 → 衝突しないこと, §5.2.7）、`unpreventable`（基準ドライバーも衝突 → 被害軽減, §5.2.5.4）に分類する。
