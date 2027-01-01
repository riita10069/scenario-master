# シナリオ生成レポート REQ-20

## サマリー
1. 回帰判定（AI）: **REGRESSION_SUSPECTED**（回帰の疑いあり、v3.3 → v3.4）／確信度 高
2. 分類: **new_family** / 結果: 合格（exit 0、試行 3/3）
3. 件数: 生成 32 / 汎用ゲートで除外 0 / AI が意味なしと判定 3 / SUT 評価 16 / ライブラリ追加 16
4. SUT が期待に反した件数（AI 判定）: v3.3 0 件 → v3.4 4 件
5. カバレッジ（要求 6 セル）: 有効 0 → 16 件 / 目標 18 件、重み付き 0.0% → 90.0%

- 依頼: Issue #20 / 種別: `new_family` / 起点: `safety_analysis` / 要約: 自専道本線・隣接車線（追越車線）からのカットイン（左側通行） のベースライン（各主セル目標 3 件、意図的な穴を含む）
- 安全論証: S-HW-03, S-HW-11, S-HW-19, S-HW-26

## 汎用ゲート（ファミリーによらない機械の検査）
| レベル | 内容 | 判定数 | 不合格 | 警告 |
|---|---|---|---|---|
| L0 | 構文（A社プロファイル + ANTLR） | 102 | 0 | 34 |
| L1 | 空間（地図への配置・到達可能性・重複） | 41 | 0 | 2 |
| L2 | XML 生成 + XSD 検証 | 32 | 0 | 0 |
| L3 | 実行の健全性（シミュレータ・物理） | 160 | 0 | 0 |
| L4 | ライブラリ整合・カバレッジ差分 | 9 | 0 | 0 |

## AI の判定 1: 試験として意味があるか（SUT の結果を見る前、validity.yaml）
| 具体 | セル | パラメータ | 判定 | 期待クラス | 理由 | 基準ドライバー |
|---|---|---|---|---|---|---|
| cut_in_lht-b001 | initial_gap 20–40 m × ego_speed 80–100 kph | cut_in_start=1s, ego_speed=85kph, initial_gap=22.5m, lateral_speed=1.05mps, rel_speed=31kph | **意味なし** | — | 右隣からの進入時（3.1 s）に車間 -4.22 m で既に並走。3.2 s に側面接触し、車線3へ移る 3.7 s には車間 -9.41 m で相手車が後方。前方への割り込みが成立しない。 | 衝突（最小車間 — m） |
| cut_in_lht-b002 | initial_gap 20–40 m × ego_speed 80–100 kph | cut_in_start=1.8s, ego_speed=91kph, initial_gap=32m, lateral_speed=1.4mps, rel_speed=24kph | 意味あり | `cc_driver` | 右隣の低速車が 3.40 s に前方 9.30 m で進入。車線2から3へ移る 3.85 s に車間 6.28 m。受動自車が追い付き 4.80 s に衝突（最小TTC 0.04 s）。 | 回避（最小車間 8.9 m） |
| cut_in_lht-b003 | initial_gap 20–40 m × ego_speed 80–100 kph | cut_in_start=2.3s, ego_speed=96kph, initial_gap=34.5m, lateral_speed=1.2mps, rel_speed=27kph | 意味あり | `cc_driver` | 相手車が右隣から横移動し、4.55 s に後端の自車側の角が自車の進路内で前端より0.28 m前方にある。定速自車が追い付き4.60 s に接触。車線ID切替は4.65 s で同一車線TTCは未定義だが、前方の相手車後端との衝突が成立する。 | 回避（最小車間 2.9 m） |
| cut_in_lht-b004 | initial_gap 20–40 m × ego_speed 80–100 kph | cut_in_start=2.9s, ego_speed=89kph, initial_gap=29.5m, lateral_speed=1.15mps, rel_speed=20kph | 意味あり | `cc_driver` | 相手車が右隣から横移動し、5.25 s に後端の自車側の角が自車の進路内で前端より0.24 m前方にある。定速自車が追い付き5.30 s に接触。車線ID切替は5.35 s で同一車線TTCは未定義だが、斜めに入った相手車後端との衝突が成立する。 | 回避（最小車間 3.8 m） |
| cut_in_lht-b005 | initial_gap 20–40 m × ego_speed 80–100 kph | cut_in_start=2.2s, ego_speed=98kph, initial_gap=28.5m, lateral_speed=1.3mps, rel_speed=12kph | 意味あり | `preventable_r157` | 右隣の低速車が 3.90 s に前方 15.48 m で進入。車線2から3へ移る 4.40 s に車間 13.79 m。受動自車が追い付き 8.55 s に衝突（最小TTC 0.03 s）。 | 回避（最小車間 17.3 m） |
| cut_in_lht-b006 | initial_gap 20–40 m × ego_speed 80–100 kph | cut_in_start=2.3s, ego_speed=94kph, initial_gap=29.5m, lateral_speed=0.9mps, rel_speed=10kph | 意味あり | `preventable_r157` | 右隣の低速車が 4.70 s に前方 16.43 m で進入。車線2から3へ移る 5.45 s に車間 14.33 m。受動自車が追い付き 10.65 s に衝突（最小TTC 0.00 s）。 | 回避（最小車間 21.4 m） |
| cut_in_lht-b007 | initial_gap 20–40 m × ego_speed 100–120 kph | cut_in_start=1.8s, ego_speed=100kph, initial_gap=33m, lateral_speed=1.75mps, rel_speed=30kph | 意味あり | `cc_driver` | 右隣の低速車が 3.10 s に前方 7.13 m で進入。車線2から3へ移る 3.45 s に車間 4.19 m。受動自車が追い付き 3.95 s に衝突（最小TTC 0.05 s）。 | 回避（最小車間 4.0 m） |
| cut_in_lht-b008 | initial_gap 20–40 m × ego_speed 100–120 kph | cut_in_start=1.8s, ego_speed=120kph, initial_gap=34m, lateral_speed=1.6mps, rel_speed=27kph | 意味あり | `cc_driver` | 右隣の低速車が 3.20 s に前方 9.98 m で進入。車線2から3へ移る 3.60 s に車間 6.96 m。受動自車が追い付き 4.55 s に衝突（最小TTC 0.02 s）。 | 回避（最小車間 8.0 m） |
| cut_in_lht-b009 | initial_gap 20–40 m × ego_speed 100–120 kph | cut_in_start=1.1s, ego_speed=112kph, initial_gap=32.5m, lateral_speed=0.9mps, rel_speed=22kph | 意味あり | `preventable_r157` | 右隣の低速車が 3.50 s に前方 11.10 m で進入。車線2から3へ移る 4.25 s に車間 6.50 m。受動自車が追い付き 5.35 s に衝突（最小TTC 0.01 s）。 | 回避（最小車間 13.5 m） |
| cut_in_lht-b010 | initial_gap 20–40 m × ego_speed 100–120 kph | cut_in_start=2.3s, ego_speed=111kph, initial_gap=28.5m, lateral_speed=1.2mps, rel_speed=28kph | **意味なし** | — | 右隣からの進入時（4.15 s）に車間 -3.8 m で既に並走。4.3 s に側面接触し、車線3へ移る 4.65 s には車間 -7.7 m で相手車が後方。前方への割り込みが成立しない。 | 衝突（最小車間 — m） |
| cut_in_lht-b011 | initial_gap 20–40 m × ego_speed 100–120 kph | cut_in_start=1.8s, ego_speed=114kph, initial_gap=33.5m, lateral_speed=1.65mps, rel_speed=38kph | **意味なし** | — | 3.35 s に縦車間 −1.90 m で側面接触。相手車の後端は自車の進路に届いておらず、車線2から3への切替は接触後の3.55 s。受動走行の先行車進入時刻・最小車間・最小TTCはすべて未定義。前方割り込み後に追い付く状況が成立しないため除外する。 | 衝突（最小車間 — m） |
| cut_in_lht-b012 | initial_gap 20–40 m × ego_speed 100–120 kph | cut_in_start=1s, ego_speed=105kph, initial_gap=37.5m, lateral_speed=1.05mps, rel_speed=32kph | 意味あり | `preventable_r157` | 右隣の低速車が 3.10 s に前方 9.92 m で進入。車線2から3へ移る 3.70 s に車間 4.57 m。受動自車が追い付き 4.25 s に衝突（最小TTC 0.01 s）。 | 回避（最小車間 8.7 m） |
| cut_in_lht-b013 | initial_gap 40–60 m × ego_speed 80–100 kph | cut_in_start=2.1s, ego_speed=84kph, initial_gap=44m, lateral_speed=1.45mps, rel_speed=21kph | 意味あり | `cc_driver` | 右隣の低速車が 3.65 s に前方 22.67 m で進入。車線2から3へ移る 4.05 s に車間 20.32 m。受動自車が追い付き 7.55 s に衝突（最小TTC 0.02 s）。 | 回避（最小車間 22.6 m） |
| cut_in_lht-b014 | initial_gap 40–60 m × ego_speed 80–100 kph | cut_in_start=2.3s, ego_speed=92kph, initial_gap=44.5m, lateral_speed=1.35mps, rel_speed=22kph | 意味あり | `cc_driver` | 右隣の低速車が 3.95 s に前方 20.34 m で進入。車線2から3へ移る 4.40 s に車間 17.56 m。受動自車が追い付き 7.30 s に衝突（最小TTC 0.02 s）。 | 回避（最小車間 20.4 m） |
| cut_in_lht-b015 | initial_gap 40–60 m × ego_speed 80–100 kph | cut_in_start=2.2s, ego_speed=98kph, initial_gap=43.5m, lateral_speed=1.45mps, rel_speed=31kph | 意味あり | `cc_driver` | 右隣の低速車が 3.75 s に前方 11.18 m で進入。車線2から3へ移る 4.15 s に車間 7.71 m。受動自車が追い付き 5.05 s に衝突（最小TTC 0.04 s）。 | 回避（最小車間 8.1 m） |
| cut_in_lht-b016 | initial_gap 40–60 m × ego_speed 80–100 kph | cut_in_start=1.7s, ego_speed=91kph, initial_gap=47m, lateral_speed=0.85mps, rel_speed=14kph | 意味あり | `preventable_r157` | 右隣の低速車が 4.25 s に前方 30.46 m で進入。車線2から3へ移る 5.00 s に車間 27.53 m。受動自車が追い付き 12.10 s に衝突（最小TTC 0.02 s）。 | 回避（最小車間 34.6 m） |
| cut_in_lht-b017 | initial_gap 40–60 m × ego_speed 80–100 kph | cut_in_start=1.8s, ego_speed=89kph, initial_gap=51m, lateral_speed=1.35mps, rel_speed=19kph | 意味あり | `cc_driver` | 右隣の低速車が 3.45 s に前方 32.76 m で進入。車線2から3へ移る 3.90 s に車間 30.37 m。受動自車が追い付き 9.65 s に衝突（最小TTC 0.05 s）。 | 回避（最小車間 33.4 m） |
| cut_in_lht-b018 | initial_gap 40–60 m × ego_speed 80–100 kph | cut_in_start=2s, ego_speed=88kph, initial_gap=45.5m, lateral_speed=1.35mps, rel_speed=35kph | 意味あり | `cc_driver` | 右隣の低速車が 3.65 s に前方 9.98 m で進入。車線2から3へ移る 4.10 s に車間 5.58 m。受動自車が追い付き 4.70 s に衝突（最小TTC 0.02 s）。 | 回避（最小車間 5.6 m） |
| cut_in_lht-b019 | initial_gap 40–60 m × ego_speed 100–120 kph | cut_in_start=1.4s, ego_speed=106kph, initial_gap=42m, lateral_speed=1.6mps, rel_speed=30kph | 意味あり | `cc_driver` | 右隣の低速車が 2.80 s に前方 18.64 m で進入。車線2から3へ移る 3.20 s に車間 15.28 m。受動自車が追い付き 5.05 s に衝突（最小TTC 0.03 s）。 | 回避（最小車間 15.5 m） |
| cut_in_lht-b020 | initial_gap 40–60 m × ego_speed 100–120 kph | cut_in_start=2.1s, ego_speed=102kph, initial_gap=59m, lateral_speed=1.65mps, rel_speed=40kph | 意味あり | `cc_driver` | 右隣の低速車が 3.45 s に前方 20.63 m で進入。車線2から3へ移る 3.85 s に車間 16.16 m。受動自車が追い付き 5.30 s に衝突（最小TTC 0.05 s）。 | 回避（最小車間 12.1 m） |
| cut_in_lht-b021 | initial_gap 60–80 m × ego_speed 80–100 kph | cut_in_start=1.8s, ego_speed=89kph, initial_gap=72.5m, lateral_speed=1.4mps, rel_speed=39kph | 意味あり | `cc_driver` | 右隣の低速車が 3.40 s に前方 35.63 m で進入。車線2から3へ移る 3.85 s に車間 30.72 m。受動自車が追い付き 6.70 s に衝突（最小TTC 0.03 s）。 | 回避（最小車間 29.1 m） |
| cut_in_lht-b022 | initial_gap 60–80 m × ego_speed 80–100 kph | cut_in_start=1.5s, ego_speed=84kph, initial_gap=61m, lateral_speed=1.05mps, rel_speed=30kph | 意味あり | `preventable_r157` | 右隣の低速車が 3.60 s に前方 30.97 m で進入。車線2から3へ移る 4.20 s に車間 25.95 m。受動自車が追い付き 7.35 s に衝突（最小TTC 0.01 s）。 | 回避（最小車間 30.4 m） |
| cut_in_lht-b023 | initial_gap 60–80 m × ego_speed 80–100 kph | cut_in_start=2.5s, ego_speed=93kph, initial_gap=71.5m, lateral_speed=1.5mps, rel_speed=27kph | 意味あり | `cc_driver` | 右隣の低速車が 4.00 s に前方 41.47 m で進入。車線2から3へ移る 4.40 s に車間 38.44 m。受動自車が追い付き 9.55 s に衝突（最小TTC 0.02 s）。 | 回避（最小車間 38.1 m） |
| cut_in_lht-b024 | initial_gap 60–80 m × ego_speed 80–100 kph | cut_in_start=2.6s, ego_speed=87kph, initial_gap=65.5m, lateral_speed=1.6mps, rel_speed=33kph | 意味あり | `cc_driver` | 右隣の低速車が 4.00 s に前方 28.79 m で進入。車線2から3へ移る 4.40 s に車間 25.09 m。受動自車が追い付き 7.15 s に衝突（最小TTC 0.03 s）。 | 回避（最小車間 24.4 m） |
| cut_in_lht-b025 | initial_gap 60–80 m × ego_speed 80–100 kph | cut_in_start=2.8s, ego_speed=94kph, initial_gap=63m, lateral_speed=1.3mps, rel_speed=24kph | 意味あり | `preventable_r157` | 右隣の低速車が 4.50 s に前方 32.97 m で進入。車線2から3へ移る 5.00 s に車間 29.62 m。受動自車が追い付き 9.45 s に衝突（最小TTC 0.04 s）。 | 回避（最小車間 32.9 m） |
| cut_in_lht-b026 | initial_gap 60–80 m × ego_speed 80–100 kph | cut_in_start=2.5s, ego_speed=94kph, initial_gap=61.5m, lateral_speed=1.5mps, rel_speed=29kph | 意味あり | `cc_driver` | 右隣の低速車が 4.00 s に前方 29.25 m で進入。車線2から3へ移る 4.40 s に車間 26.00 m。受動自車が追い付き 7.65 s に衝突（最小TTC 0.02 s）。 | 回避（最小車間 26.9 m） |
| cut_in_lht-b027 | initial_gap 60–80 m × ego_speed 100–120 kph | cut_in_start=1s, ego_speed=103kph, initial_gap=69.5m, lateral_speed=1.2mps, rel_speed=30kph | 意味あり | `preventable_r157` | 右隣の低速車が 2.85 s に前方 45.73 m で進入。車線2から3へ移る 3.35 s に車間 41.54 m。受動自車が追い付き 8.35 s に衝突（最小TTC 0.03 s）。 | 回避（最小車間 42.0 m） |
| cut_in_lht-b028 | initial_gap 60–80 m × ego_speed 100–120 kph | cut_in_start=2.4s, ego_speed=119kph, initial_gap=74m, lateral_speed=1.35mps, rel_speed=27kph | 意味あり | `cc_driver` | 右隣の低速車が 4.05 s に前方 43.60 m で進入。車線2から3へ移る 4.50 s に車間 40.21 m。受動自車が追い付き 9.90 s に衝突（最小TTC 0.01 s）。 | 回避（最小車間 42.4 m） |
| cut_in_lht-b029 | initial_gap 60–80 m × ego_speed 100–120 kph | cut_in_start=2.2s, ego_speed=106kph, initial_gap=70m, lateral_speed=1.7mps, rel_speed=39kph | 意味あり | `cc_driver` | 右隣の低速車が 3.50 s に前方 32.05 m で進入。車線2から3へ移る 3.90 s に車間 27.69 m。受動自車が追い付き 6.45 s に衝突（最小TTC 0.05 s）。 | 回避（最小車間 24.1 m） |
| cut_in_lht-b030 | initial_gap 60–80 m × ego_speed 100–120 kph | cut_in_start=2.9s, ego_speed=114kph, initial_gap=74.5m, lateral_speed=1.05mps, rel_speed=23kph | 意味あり | `preventable_r157` | 右隣の低速車が 5.00 s に前方 42.54 m で進入。車線2から3へ移る 5.60 s に車間 38.69 m。受動自車が追い付き 11.70 s に衝突（最小TTC 0.00 s）。 | 回避（最小車間 43.6 m） |
| cut_in_lht-b031 | initial_gap 60–80 m × ego_speed 100–120 kph | cut_in_start=1.4s, ego_speed=112kph, initial_gap=77.5m, lateral_speed=1.15mps, rel_speed=32kph | 意味あり | `preventable_r157` | 右隣の低速車が 3.30 s に前方 48.15 m で進入。車線2から3へ移る 3.85 s に車間 43.24 m。受動自車が追い付き 8.75 s に衝突（最小TTC 0.01 s）。 | 回避（最小車間 45.4 m） |
| cut_in_lht-b032 | initial_gap 60–80 m × ego_speed 100–120 kph | cut_in_start=1.4s, ego_speed=111kph, initial_gap=67.5m, lateral_speed=1mps, rel_speed=27kph | 意味あり | `preventable_r157` | 右隣の低速車が 3.60 s に前方 40.48 m で進入。車線2から3へ移る 4.20 s に車間 35.97 m。受動自車が追い付き 9.00 s に衝突（最小TTC 0.04 s）。 | 回避（最小車間 41.1 m） |

## AI の判定 2: SUT の合否（verdict.yaml）
| 具体 | 期待クラス | v3.3 | v3.4 | v3.4 の理由 |
|---|---|---|---|---|
| cut_in_lht-b002 | `cc_driver` | 合格（回避） | 合格（回避） | 衝突を回避し cc_driver を満たした。最小車間 1.28 m、最大減速度 8.34 m/s²（AEB 相当）。 |
| cut_in_lht-b003 | `cc_driver` | 合格（回避） | **不合格**（衝突） | PM1 が回避した cc_driver で、4.60 s に相対速度 7.50 m/s で衝突。最大減速度は 0 m/s²。 |
| cut_in_lht-b004 | `cc_driver` | 合格（回避） | **不合格**（衝突） | PM1 が回避した cc_driver で、5.30 s に相対速度 5.55 m/s で衝突。最大減速度は 0 m/s²。 |
| cut_in_lht-b007 | `cc_driver` | 合格（回避） | **不合格**（衝突） | PM1 が回避した cc_driver で、3.95 s に相対速度 8.33 m/s で衝突。最大減速度は 0 m/s²。 |
| cut_in_lht-b008 | `cc_driver` | 合格（回避） | 合格（回避） | 衝突を回避し cc_driver を満たした。最小車間 0.83 m、最大減速度 8.34 m/s²（AEB 相当）。 |
| cut_in_lht-b009 | `preventable_r157` | 合格（回避） | 合格（回避） | 衝突を回避し preventable_r157 を満たした。最小車間 2.27 m、最大減速度 4 m/s²。 |
| cut_in_lht-b013 | `cc_driver` | 合格（回避） | 合格（回避） | 衝突を回避し cc_driver を満たした。最小車間 16.45 m、最大減速度 4 m/s²。 |
| cut_in_lht-b014 | `cc_driver` | 合格（回避） | 合格（回避） | 衝突を回避し cc_driver を満たした。最小車間 13.31 m、最大減速度 4 m/s²。 |
| cut_in_lht-b015 | `cc_driver` | 合格（回避） | **不合格**（衝突） | PM1 が回避した cc_driver で、5.05 s に相対速度 8.61 m/s で衝突。最大減速度は 0 m/s²。 |
| cut_in_lht-b019 | `cc_driver` | 合格（回避） | 合格（回避） | 衝突を回避し cc_driver を満たした。最小車間 7.17 m、最大減速度 4 m/s²。 |
| cut_in_lht-b021 | `cc_driver` | 合格（回避） | 合格（回避） | 衝突を回避し cc_driver を満たした。最小車間 16.79 m、最大減速度 4 m/s²。 |
| cut_in_lht-b022 | `preventable_r157` | 合格（回避） | 合格（回避） | 衝突を回避し preventable_r157 を満たした。最小車間 17.85 m、最大減速度 4 m/s²。 |
| cut_in_lht-b023 | `cc_driver` | 合格（回避） | 合格（回避） | 衝突を回避し cc_driver を満たした。最小車間 31.92 m、最大減速度 4 m/s²。 |
| cut_in_lht-b027 | `preventable_r157` | 合格（回避） | 合格（回避） | 衝突を回避し preventable_r157 を満たした。最小車間 33.45 m、最大減速度 4 m/s²。 |
| cut_in_lht-b028 | `cc_driver` | 合格（回避） | 合格（回避） | 衝突を回避し cc_driver を満たした。最小車間 33.71 m、最大減速度 4 m/s²。 |
| cut_in_lht-b029 | `cc_driver` | 合格（回避） | 合格（回避） | 衝突を回避し cc_driver を満たした。最小車間 13.77 m、最大減速度 4 m/s²。 |

## 回帰判定（AI、v3.3 → v3.4）
- 全体: **REGRESSION_SUSPECTED** — 同一16件で不合格が v3.3 の0件から v3.4 の4件に増加。b003、b004、b007、b015 は PM1 と v3.3 が回避したが、v3.4 は最大減速度 0 m/s² で衝突した。両版が回避した12件も v3.4 で最小車間が縮小した。

| セル | 件数 | 不合格 (基準 → 候補) | 最小車間 m | 最小 TTC s | AI の判定 |
|---|---|---|---|---|---|
| initial_gap 20–40 m × ego_speed 80–100 kph | 3 | 0 → 2 | 3.6 → 1.3 | 2.31 → 0.75 | REGRESSION_SUSPECTED: 不合格 0/3 → 2/3。b003、b004 で回避から衝突へ変化。b002 も最小車間が9.54 mから1.28 mに縮小。 |
| initial_gap 20–40 m × ego_speed 100–120 kph | 3 | 0 → 1 | 4.4 → 0.4 | 1.45 → 0.05 | REGRESSION_SUSPECTED: 不合格 0/3 → 1/3。b007 は最小車間4.43 mでの回避から衝突に変化。b008 は候補で0.83 mまで接近したが、b009 とともに回避。 |
| initial_gap 40–60 m × ego_speed 80–100 kph | 3 | 0 → 1 | 8.9 → 0.3 | 2.81 → 0.04 | REGRESSION_SUSPECTED: 不合格 0/3 → 1/3。b015 は最小車間8.95 mでの回避から5.05 sの衝突に変化。b013、b014 は両版で回避。 |
| initial_gap 40–60 m × ego_speed 100–120 kph | 1 | 0 → 0 | 15.9 → 7.2 | 4.53 → 1.87 | NO_REGRESSION: 指定された b019 の1件は両版で回避（不合格 0/1 → 0/1）。最小車間は15.93 mから7.17 mに縮小。残る2件分は未評価で、判定は本例に限る。 |
| initial_gap 60–80 m × ego_speed 80–100 kph | 3 | 0 → 0 | 29.4 → 16.8 | 6.08 → 2.89 | NO_REGRESSION: 不合格 0/3 → 0/3。b021、b022、b023 はすべて回避。3件中で最も短い車間は29.35 mから16.79 mに縮小。 |
| initial_gap 60–80 m × ego_speed 100–120 kph | 3 | 0 → 0 | 24.6 → 13.8 | 4.52 → 2.60 | NO_REGRESSION: 不合格 0/3 → 0/3。b027、b028、b029 はすべて回避。b029 の最小車間は24.60 mから13.77 mに縮小。 |

## カバレッジ（意味ありと判定され、承認された具体シナリオのみ計上）
| セル | 前 | 後 | 目標 |
|---|---|---|---|
| initial_gap 20–40 m × ego_speed 80–100 kph | 0 | 3 | 3 |
| initial_gap 20–40 m × ego_speed 100–120 kph | 0 | 3 | 3 |
| initial_gap 40–60 m × ego_speed 80–100 kph | 0 | 3 | 3 |
| initial_gap 40–60 m × ego_speed 100–120 kph | 0 | 1 | 3 |
| initial_gap 60–80 m × ego_speed 80–100 kph | 0 | 3 | 3 |
| initial_gap 60–80 m × ego_speed 100–120 kph | 0 | 3 | 3 |

## 証拠
- AI が書いたファイル（sha256 は manifest.json の inputs）: `validity.yaml`、`verdict.yaml`、`request.yaml`、`rationale.md`
- 機械が出した事実: `facts.json`、`sut_facts.json`、`gates/L0–L4.json`、`kpis/`、`birdseye/`
- AI が見たもの（verdict）: sut_facts.json, birdseye/cut_in_lht-b002.v3.3.png, kpis/cut_in_lht-b002.v3.3.json, birdseye/cut_in_lht-b002.v3.4.png, kpis/cut_in_lht-b002.v3.4.json, birdseye/cut_in_lht-b003.v3.3.png, kpis/cut_in_lht-b003.v3.3.json, birdseye/cut_in_lht-b003.v3.4.png, kpis/cut_in_lht-b003.v3.4.json, birdseye/cut_in_lht-b004.v3.3.png, kpis/cut_in_lht-b004.v3.3.json, birdseye/cut_in_lht-b004.v3.4.png, kpis/cut_in_lht-b004.v3.4.json, birdseye/cut_in_lht-b007.v3.3.png, kpis/cut_in_lht-b007.v3.3.json, birdseye/cut_in_lht-b007.v3.4.png, kpis/cut_in_lht-b007.v3.4.json, birdseye/cut_in_lht-b008.v3.3.png, kpis/cut_in_lht-b008.v3.3.json, birdseye/cut_in_lht-b008.v3.4.png, kpis/cut_in_lht-b008.v3.4.json, birdseye/cut_in_lht-b009.v3.3.png, kpis/cut_in_lht-b009.v3.3.json, birdseye/cut_in_lht-b009.v3.4.png, kpis/cut_in_lht-b009.v3.4.json, birdseye/cut_in_lht-b013.v3.3.png, kpis/cut_in_lht-b013.v3.3.json, birdseye/cut_in_lht-b013.v3.4.png, kpis/cut_in_lht-b013.v3.4.json, birdseye/cut_in_lht-b014.v3.3.png, kpis/cut_in_lht-b014.v3.3.json, birdseye/cut_in_lht-b014.v3.4.png, kpis/cut_in_lht-b014.v3.4.json, birdseye/cut_in_lht-b015.v3.3.png, kpis/cut_in_lht-b015.v3.3.json, birdseye/cut_in_lht-b015.v3.4.png, kpis/cut_in_lht-b015.v3.4.json, birdseye/cut_in_lht-b019.v3.3.png, kpis/cut_in_lht-b019.v3.3.json, birdseye/cut_in_lht-b019.v3.4.png, kpis/cut_in_lht-b019.v3.4.json, birdseye/cut_in_lht-b021.v3.3.png, kpis/cut_in_lht-b021.v3.3.json, birdseye/cut_in_lht-b021.v3.4.png, kpis/cut_in_lht-b021.v3.4.json, birdseye/cut_in_lht-b022.v3.3.png, kpis/cut_in_lht-b022.v3.3.json, birdseye/cut_in_lht-b022.v3.4.png, kpis/cut_in_lht-b022.v3.4.json, birdseye/cut_in_lht-b023.v3.3.png, kpis/cut_in_lht-b023.v3.3.json, birdseye/cut_in_lht-b023.v3.4.png, kpis/cut_in_lht-b023.v3.4.json, birdseye/cut_in_lht-b027.v3.3.png, kpis/cut_in_lht-b027.v3.3.json, birdseye/cut_in_lht-b027.v3.4.png, kpis/cut_in_lht-b027.v3.4.json, birdseye/cut_in_lht-b028.v3.3.png, kpis/cut_in_lht-b028.v3.3.json, birdseye/cut_in_lht-b028.v3.4.png, kpis/cut_in_lht-b028.v3.4.json, birdseye/cut_in_lht-b029.v3.3.png, kpis/cut_in_lht-b029.v3.3.json, birdseye/cut_in_lht-b029.v3.4.png, kpis/cut_in_lht-b029.v3.4.json
