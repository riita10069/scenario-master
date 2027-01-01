# シナリオ生成レポート REQ-17

## サマリー
1. 回帰判定（AI）: **REGRESSION_SUSPECTED**（回帰の疑いあり、v3.3 → v3.4）／確信度 高
2. 分類: **new_family** / 結果: 合格（exit 0、試行 1/3）
3. 件数: 生成 32 / 汎用ゲートで除外 0 / AI が意味なしと判定 2 / SUT 評価 16 / ライブラリ追加 16
4. SUT が期待に反した件数（AI 判定）: v3.3 0 件 → v3.4 4 件
5. カバレッジ（要求 6 セル）: 有効 0 → 16 件 / 目標 18 件、重み付き 0.0% → 90.0%

- 依頼: Issue #17 / 種別: `new_family` / 起点: `safety_analysis` / 要約: 自専道本線・隣接車線（追越車線）からのカットイン（左側通行） のベースライン（各主セル目標 3 件、意図的な穴を含む）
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
| cut_in_lht-b001 | initial_gap 20–40 m × ego_speed 80–100 kph | cut_in_start=1s, ego_speed=85kph, initial_gap=22.5m, lateral_speed=1.05mps, rel_speed=31kph | **意味なし** | — | 右隣からの侵入時（3.06 s）に車間はすでに -3.87 m。自車が並び、3.45 s の側面接触時は相手の基準点が自車より後方。車線3に移る 3.70 s までに追い越しが進み、前方への割り込みによる追突リスクを試せない。 | 回避（最小車間 — m） |
| cut_in_lht-b002 | initial_gap 20–40 m × ego_speed 80–100 kph | cut_in_start=1.8s, ego_speed=91kph, initial_gap=32m, lateral_speed=1.4mps, rel_speed=24kph | 意味あり | `cc_driver` | 右の車線2から自車線3へ移動。侵入時 3.36 s の車間は約 9.59 m。相手中心が 3.85 s に車線3へ入り、受動自車の最小TTCは 0.04 s。4.80 s に横移動中の相手に接触。 | 回避（最小車間 8.9 m） |
| cut_in_lht-b003 | initial_gap 20–40 m × ego_speed 80–100 kph | cut_in_start=2.3s, ego_speed=96kph, initial_gap=34.5m, lateral_speed=1.2mps, rel_speed=27kph | 意味あり | `cc_driver` | 右の車線2から自車線3へ移動。侵入時 4.11 s の車間は約 3.67 m。相手中心が境界を越す直前、受動自車が車間を使い切り 4.60 s に接触（車間 −0.04 m）。車線変更を取り除くと衝突は消えた。 | 回避（最小車間 2.9 m） |
| cut_in_lht-b004 | initial_gap 20–40 m × ego_speed 80–100 kph | cut_in_start=2.9s, ego_speed=89kph, initial_gap=29.5m, lateral_speed=1.15mps, rel_speed=20kph | 意味あり | `cc_driver` | 右の車線2から自車線3へ移動。侵入時 4.78 s の車間は約 2.90 m。中心が車線3に入った 5.35 s に受動自車が接触（車間 −0.26 m）。車線変更を取り除くと衝突は消えた。 | 回避（最小車間 3.8 m） |
| cut_in_lht-b005 | initial_gap 20–40 m × ego_speed 80–100 kph | cut_in_start=2.2s, ego_speed=98kph, initial_gap=28.5m, lateral_speed=1.3mps, rel_speed=12kph | 意味あり | `preventable_r157` | 右の車線2から自車線3へ移動。侵入時 3.87 s の車間は約 15.57 m。相手中心が 4.40 s に車線3へ入り、受動自車の最小TTCは 0.03 s。8.55 s に同じ車線を直進する相手に追突。 | 回避（最小車間 17.3 m） |
| cut_in_lht-b006 | initial_gap 20–40 m × ego_speed 80–100 kph | cut_in_start=2.3s, ego_speed=94kph, initial_gap=29.5m, lateral_speed=0.9mps, rel_speed=10kph | 意味あり | `preventable_r157` | 右の車線2から自車線3へ移動。侵入時 4.69 s の車間は約 16.45 m。相手中心が 5.45 s に車線3へ入り、受動自車の最小TTCは 0.00 s。10.65 s に同じ車線を直進する相手に追突。 | 回避（最小車間 21.4 m） |
| cut_in_lht-b007 | initial_gap 20–40 m × ego_speed 100–120 kph | cut_in_start=1.8s, ego_speed=100kph, initial_gap=33m, lateral_speed=1.75mps, rel_speed=30kph | 意味あり | `cc_driver` | 右の車線2から自車線3へ移動。侵入時 3.06 s の車間は約 7.50 m。相手中心が 3.45 s に車線3へ入り、受動自車の最小TTCは 0.05 s。3.95 s に横移動中の相手に接触。 | 回避（最小車間 4.0 m） |
| cut_in_lht-b008 | initial_gap 20–40 m × ego_speed 100–120 kph | cut_in_start=1.8s, ego_speed=120kph, initial_gap=34m, lateral_speed=1.6mps, rel_speed=27kph | 意味あり | `cc_driver` | 右の車線2から自車線3へ移動。侵入時 3.17 s の車間は約 10.21 m。相手中心が 3.60 s に車線3へ入り、受動自車の最小TTCは 0.02 s。4.55 s に横移動中の相手に接触。 | 回避（最小車間 8.0 m） |
| cut_in_lht-b009 | initial_gap 20–40 m × ego_speed 100–120 kph | cut_in_start=1.1s, ego_speed=112kph, initial_gap=32.5m, lateral_speed=0.9mps, rel_speed=22kph | 意味あり | `preventable_r157` | 右の車線2から自車線3へ移動。侵入時 3.49 s の車間は約 11.14 m。相手中心が 4.25 s に車線3へ入り、受動自車の最小TTCは 0.01 s。5.35 s に横移動中の相手に接触。 | 回避（最小車間 13.5 m） |
| cut_in_lht-b010 | initial_gap 20–40 m × ego_speed 100–120 kph | cut_in_start=2.3s, ego_speed=111kph, initial_gap=28.5m, lateral_speed=1.2mps, rel_speed=28kph | **意味なし** | — | 右隣からの侵入時（4.11 s）に車間はすでに -3.47 m。自車が並び、4.45 s の側面接触時は相手の基準点が自車より後方。車線3に移る 4.65 s までに追い越しが進み、前方への割り込みによる追突リスクを試せない。 | 回避（最小車間 — m） |
| cut_in_lht-b011 | initial_gap 20–40 m × ego_speed 100–120 kph | cut_in_start=1.8s, ego_speed=114kph, initial_gap=33.5m, lateral_speed=1.65mps, rel_speed=38kph | 意味あり | `unpreventable` | 右の車線2から自車線3へ移動。侵入時 3.13 s の車間は約 0.45 m。3.15 s にはまだ 0.22 m 前方。受動自車は急接近し、相手中心の越境前に 3.40 s で接触（車間 −2.43 m）。車線変更を取り除くと衝突は消えた。 | 回避（最小車間 — m） |
| cut_in_lht-b012 | initial_gap 20–40 m × ego_speed 100–120 kph | cut_in_start=1s, ego_speed=105kph, initial_gap=37.5m, lateral_speed=1.05mps, rel_speed=32kph | 意味あり | `preventable_r157` | 右の車線2から自車線3へ移動。侵入時 3.06 s の車間は約 10.29 m。相手中心が 3.70 s に車線3へ入り、受動自車の最小TTCは 0.01 s。4.25 s に横移動中の相手に接触。 | 回避（最小車間 8.7 m） |
| cut_in_lht-b013 | initial_gap 40–60 m × ego_speed 80–100 kph | cut_in_start=2.1s, ego_speed=84kph, initial_gap=44m, lateral_speed=1.45mps, rel_speed=21kph | 意味あり | `cc_driver` | 右の車線2から自車線3へ移動。侵入時 3.61 s の車間は約 22.94 m。相手中心が 4.05 s に車線3へ入り、受動自車の最小TTCは 0.02 s。7.55 s に同じ車線を直進する相手に追突。 | 回避（最小車間 22.6 m） |
| cut_in_lht-b014 | initial_gap 40–60 m × ego_speed 80–100 kph | cut_in_start=2.3s, ego_speed=92kph, initial_gap=44.5m, lateral_speed=1.35mps, rel_speed=22kph | 意味あり | `cc_driver` | 右の車線2から自車線3へ移動。侵入時 3.91 s の車間は約 20.56 m。相手中心が 4.40 s に車線3へ入り、受動自車の最小TTCは 0.02 s。7.30 s に同じ車線を直進する相手に追突。 | 回避（最小車間 20.4 m） |
| cut_in_lht-b015 | initial_gap 40–60 m × ego_speed 80–100 kph | cut_in_start=2.2s, ego_speed=98kph, initial_gap=43.5m, lateral_speed=1.45mps, rel_speed=31kph | 意味あり | `cc_driver` | 右の車線2から自車線3へ移動。侵入時 3.71 s の車間は約 11.57 m。相手中心が 4.15 s に車線3へ入り、受動自車の最小TTCは 0.04 s。5.05 s に横移動中の相手に接触。 | 回避（最小車間 8.1 m） |
| cut_in_lht-b016 | initial_gap 40–60 m × ego_speed 80–100 kph | cut_in_start=1.7s, ego_speed=91kph, initial_gap=47m, lateral_speed=0.85mps, rel_speed=14kph | 意味あり | `preventable_r157` | 右の車線2から自車線3へ移動。侵入時 4.23 s の車間は約 30.53 m。相手中心が 5.00 s に車線3へ入り、受動自車の最小TTCは 0.02 s。12.10 s に同じ車線を直進する相手に追突。 | 回避（最小車間 34.6 m） |
| cut_in_lht-b017 | initial_gap 40–60 m × ego_speed 80–100 kph | cut_in_start=1.8s, ego_speed=89kph, initial_gap=51m, lateral_speed=1.35mps, rel_speed=19kph | 意味あり | `cc_driver` | 右の車線2から自車線3へ移動。侵入時 3.41 s の車間は約 32.96 m。相手中心が 3.90 s に車線3へ入り、受動自車の最小TTCは 0.05 s。9.65 s に同じ車線を直進する相手に追突。 | 回避（最小車間 33.4 m） |
| cut_in_lht-b018 | initial_gap 40–60 m × ego_speed 80–100 kph | cut_in_start=2s, ego_speed=88kph, initial_gap=45.5m, lateral_speed=1.35mps, rel_speed=35kph | 意味あり | `cc_driver` | 右の車線2から自車線3へ移動。侵入時 3.61 s の車間は約 10.35 m。相手中心が 4.10 s に車線3へ入り、受動自車の最小TTCは 0.02 s。4.70 s に横移動中の相手に接触。 | 回避（最小車間 5.6 m） |
| cut_in_lht-b019 | initial_gap 40–60 m × ego_speed 100–120 kph | cut_in_start=1.4s, ego_speed=106kph, initial_gap=42m, lateral_speed=1.6mps, rel_speed=30kph | 意味あり | `cc_driver` | 右の車線2から自車線3へ移動。侵入時 2.77 s の車間は約 18.90 m。相手中心が 3.20 s に車線3へ入り、受動自車の最小TTCは 0.03 s。5.05 s に同じ車線を直進する相手に追突。 | 回避（最小車間 15.5 m） |
| cut_in_lht-b020 | initial_gap 40–60 m × ego_speed 100–120 kph | cut_in_start=2.1s, ego_speed=102kph, initial_gap=59m, lateral_speed=1.65mps, rel_speed=40kph | 意味あり | `cc_driver` | 右の車線2から自車線3へ移動。侵入時 3.43 s の車間は約 20.87 m。相手中心が 3.85 s に車線3へ入り、受動自車の最小TTCは 0.05 s。5.30 s に同じ車線を直進する相手に追突。 | 回避（最小車間 12.1 m） |
| cut_in_lht-b021 | initial_gap 60–80 m × ego_speed 80–100 kph | cut_in_start=1.8s, ego_speed=89kph, initial_gap=72.5m, lateral_speed=1.4mps, rel_speed=39kph | 意味あり | `cc_driver` | 右の車線2から自車線3へ移動。侵入時 3.36 s の車間は約 36.10 m。相手中心が 3.85 s に車線3へ入り、受動自車の最小TTCは 0.03 s。6.70 s に同じ車線を直進する相手に追突。 | 回避（最小車間 29.1 m） |
| cut_in_lht-b022 | initial_gap 60–80 m × ego_speed 80–100 kph | cut_in_start=1.5s, ego_speed=84kph, initial_gap=61m, lateral_speed=1.05mps, rel_speed=30kph | 意味あり | `preventable_r157` | 右の車線2から自車線3へ移動。侵入時 3.56 s の車間は約 31.31 m。相手中心が 4.20 s に車線3へ入り、受動自車の最小TTCは 0.01 s。7.35 s に同じ車線を直進する相手に追突。 | 回避（最小車間 30.4 m） |
| cut_in_lht-b023 | initial_gap 60–80 m × ego_speed 80–100 kph | cut_in_start=2.5s, ego_speed=93kph, initial_gap=71.5m, lateral_speed=1.5mps, rel_speed=27kph | 意味あり | `cc_driver` | 右の車線2から自車線3へ移動。侵入時 3.96 s の車間は約 41.80 m。相手中心が 4.40 s に車線3へ入り、受動自車の最小TTCは 0.02 s。9.55 s に同じ車線を直進する相手に追突。 | 回避（最小車間 38.1 m） |
| cut_in_lht-b024 | initial_gap 60–80 m × ego_speed 80–100 kph | cut_in_start=2.6s, ego_speed=87kph, initial_gap=65.5m, lateral_speed=1.6mps, rel_speed=33kph | 意味あり | `cc_driver` | 右の車線2から自車線3へ移動。侵入時 3.97 s の車間は約 29.08 m。相手中心が 4.40 s に車線3へ入り、受動自車の最小TTCは 0.03 s。7.15 s に同じ車線を直進する相手に追突。 | 回避（最小車間 24.4 m） |
| cut_in_lht-b025 | initial_gap 60–80 m × ego_speed 80–100 kph | cut_in_start=2.8s, ego_speed=94kph, initial_gap=63m, lateral_speed=1.3mps, rel_speed=24kph | 意味あり | `preventable_r157` | 右の車線2から自車線3へ移動。侵入時 4.47 s の車間は約 33.15 m。相手中心が 5.00 s に車線3へ入り、受動自車の最小TTCは 0.04 s。9.45 s に同じ車線を直進する相手に追突。 | 回避（最小車間 32.9 m） |
| cut_in_lht-b026 | initial_gap 60–80 m × ego_speed 80–100 kph | cut_in_start=2.5s, ego_speed=94kph, initial_gap=61.5m, lateral_speed=1.5mps, rel_speed=29kph | 意味あり | `cc_driver` | 右の車線2から自車線3へ移動。侵入時 3.96 s の車間は約 29.60 m。相手中心が 4.40 s に車線3へ入り、受動自車の最小TTCは 0.02 s。7.65 s に同じ車線を直進する相手に追突。 | 回避（最小車間 26.9 m） |
| cut_in_lht-b027 | initial_gap 60–80 m × ego_speed 100–120 kph | cut_in_start=1s, ego_speed=103kph, initial_gap=69.5m, lateral_speed=1.2mps, rel_speed=30kph | 意味あり | `preventable_r157` | 右の車線2から自車線3へ移動。侵入時 2.81 s の車間は約 46.08 m。相手中心が 3.35 s に車線3へ入り、受動自車の最小TTCは 0.03 s。8.35 s に同じ車線を直進する相手に追突。 | 回避（最小車間 42.0 m） |
| cut_in_lht-b028 | initial_gap 60–80 m × ego_speed 100–120 kph | cut_in_start=2.4s, ego_speed=119kph, initial_gap=74m, lateral_speed=1.35mps, rel_speed=27kph | 意味あり | `cc_driver` | 右の車線2から自車線3へ移動。侵入時 4.01 s の車間は約 43.88 m。相手中心が 4.50 s に車線3へ入り、受動自車の最小TTCは 0.01 s。9.90 s に同じ車線を直進する相手に追突。 | 回避（最小車間 42.4 m） |
| cut_in_lht-b029 | initial_gap 60–80 m × ego_speed 100–120 kph | cut_in_start=2.2s, ego_speed=106kph, initial_gap=70m, lateral_speed=1.7mps, rel_speed=39kph | 意味あり | `cc_driver` | 右の車線2から自車線3へ移動。侵入時 3.49 s の車間は約 32.15 m。相手中心が 3.90 s に車線3へ入り、受動自車の最小TTCは 0.05 s。6.45 s に同じ車線を直進する相手に追突。 | 回避（最小車間 24.1 m） |
| cut_in_lht-b030 | initial_gap 60–80 m × ego_speed 100–120 kph | cut_in_start=2.9s, ego_speed=114kph, initial_gap=74.5m, lateral_speed=1.05mps, rel_speed=23kph | 意味あり | `preventable_r157` | 右の車線2から自車線3へ移動。侵入時 4.96 s の車間は約 42.80 m。相手中心が 5.60 s に車線3へ入り、受動自車の最小TTCは 0.00 s。11.70 s に同じ車線を直進する相手に追突。 | 回避（最小車間 43.6 m） |
| cut_in_lht-b031 | initial_gap 60–80 m × ego_speed 100–120 kph | cut_in_start=1.4s, ego_speed=112kph, initial_gap=77.5m, lateral_speed=1.15mps, rel_speed=32kph | 意味あり | `preventable_r157` | 右の車線2から自車線3へ移動。侵入時 3.28 s の車間は約 48.29 m。相手中心が 3.85 s に車線3へ入り、受動自車の最小TTCは 0.01 s。8.75 s に同じ車線を直進する相手に追突。 | 回避（最小車間 45.4 m） |
| cut_in_lht-b032 | initial_gap 60–80 m × ego_speed 100–120 kph | cut_in_start=1.4s, ego_speed=111kph, initial_gap=67.5m, lateral_speed=1mps, rel_speed=27kph | 意味あり | `preventable_r157` | 右の車線2から自車線3へ移動。侵入時 3.56 s の車間は約 40.79 m。相手中心が 4.20 s に車線3へ入り、受動自車の最小TTCは 0.04 s。9.00 s に同じ車線を直進する相手に追突。 | 回避（最小車間 41.1 m） |

## AI の判定 2: SUT の合否（verdict.yaml）
| 具体 | 期待クラス | v3.3 | v3.4 | v3.4 の理由 |
|---|---|---|---|---|
| cut_in_lht-b002 | `cc_driver` | 合格（回避） | 合格（回避） | 3.85 s から減速し、最小車間 1.28 m で接触を回避。cc_driver の要求を満たす。ただし最大減速度 8.34 m/s² の緊急制動に至り、最小TTCは 0.75 s、終了時には停止。 |
| cut_in_lht-b003 | `cc_driver` | 合格（回避） | **不合格**（衝突） | cc_driver は回避必須。最大減速度 0 m/s² のまま 4.60 s に相対速度 7.50 m/s で接触。PM1 は最小車間 2.85 m で回避した。 |
| cut_in_lht-b004 | `cc_driver` | 合格（回避） | **不合格**（回避） | cc_driver は回避必須。KPI は collision=false だが減速せず 5.30 s で衝突終了。esmini の Collision 条件が成立し、相手の向き 0.060 rad を反映した左後角 (184.906, 4.888) m が自車前端 184.948 m より内側に約 0.042 m 入った。PM1 は 3.80 m を残した。rationale.md 付録Bのログと最終2フレームで、自車右前角も相手の後端から約34 mm 内側に入ったことを確認。 |
| cut_in_lht-b007 | `cc_driver` | 合格（回避） | **不合格**（衝突） | cc_driver は回避必須。最大減速度 0 m/s² のまま 3.95 s に相対速度 8.33 m/s で接触。PM1 は最小車間 4.01 m で回避した。 |
| cut_in_lht-b008 | `cc_driver` | 合格（回避） | 合格（回避） | 3.60 s から減速し、最小車間 0.83 m で接触を回避。cc_driver の要求を満たす。ただし最大減速度 8.34 m/s² の緊急制動に至り、最小TTCは 0.48 s、終了時には停止。 |
| cut_in_lht-b009 | `preventable_r157` | 合格（回避） | 合格（回避） | 4.25 s から減速し、最小車間 2.27 m で接触を回避。preventable_r157 の要求を満たす。最小TTC 1.04 s、最小車間時間 0.09 s は危険域。 |
| cut_in_lht-b013 | `cc_driver` | 合格（回避） | 合格（回避） | 4.05 s から減速し、最小車間 16.45 m で接触を回避。cc_driver の要求を満たす。 |
| cut_in_lht-b014 | `cc_driver` | 合格（回避） | 合格（回避） | 4.40 s から減速し、最小車間 13.31 m で接触を回避。cc_driver の要求を満たす。 |
| cut_in_lht-b015 | `cc_driver` | 合格（回避） | **不合格**（衝突） | cc_driver は回避必須。最大減速度 0 m/s² のまま 5.05 s に相対速度 8.61 m/s で接触。PM1 は最小車間 8.08 m で回避した。 |
| cut_in_lht-b019 | `cc_driver` | 合格（回避） | 合格（回避） | 3.20 s から減速し、最小車間 7.17 m で接触を回避。cc_driver の要求を満たす。最小TTC 1.87 s、最小車間時間 0.33 s は危険域。 |
| cut_in_lht-b021 | `cc_driver` | 合格（回避） | 合格（回避） | 3.85 s から減速し、最小車間 16.79 m で接触を回避。cc_driver の要求を満たす。 |
| cut_in_lht-b022 | `preventable_r157` | 合格（回避） | 合格（回避） | 4.20 s から減速し、最小車間 17.85 m で接触を回避。preventable_r157 の要求を満たす。 |
| cut_in_lht-b023 | `cc_driver` | 合格（回避） | 合格（回避） | 4.40 s から減速し、最小車間 31.92 m で接触を回避。cc_driver の要求を満たす。 |
| cut_in_lht-b027 | `preventable_r157` | 合格（回避） | 合格（回避） | 3.35 s から減速し、最小車間 33.45 m で接触を回避。preventable_r157 の要求を満たす。 |
| cut_in_lht-b028 | `cc_driver` | 合格（回避） | 合格（回避） | 4.50 s から減速し、最小車間 33.71 m で接触を回避。cc_driver の要求を満たす。 |
| cut_in_lht-b029 | `cc_driver` | 合格（回避） | 合格（回避） | 3.90 s から減速し、最小車間 13.77 m で接触を回避。cc_driver の要求を満たす。 |

## 回帰判定（AI、v3.3 → v3.4）
- 全体: **REGRESSION_SUSPECTED** — 同じ16件で不合格が0件から4件に増えた。3セルの b003・b004・b007・b015 で PM1 と v3.3 が回避し、v3.4 は無減速で接触。KPI で衝突3件、さらに b004 は esmini の衝突終了と車体の重なりを確認（rationale.md 付録B）。両版が回避した12件も v3.4 の減速開始が 1.00〜1.90 s 遅い。

| セル | 件数 | 不合格 (基準 → 候補) | 最小車間 m | 最小 TTC s | AI の判定 |
|---|---|---|---|---|---|
| initial_gap 20–40 m × ego_speed 80–100 kph | 3 | 0 → 2 | 3.6 → 1.3 | 2.31 → 0.75 | REGRESSION_SUSPECTED: 不合格 0→2/3。b003 と b004 は v3.3 が回避し、v3.4 は減速前に接触。b004 は終了条件と車体の重なりで確認。b002 も最小車間が 9.54→1.28 m に縮小。 |
| initial_gap 20–40 m × ego_speed 100–120 kph | 3 | 0 → 1 | 4.4 → 0.4 | 1.45 → 0.05 | REGRESSION_SUSPECTED: 不合格 0→1/3。b007 は v3.3 が 4.43 m を残し、v3.4 は 3.95 s に衝突。b008 は緊急制動で残り 0.83 m、b009 は最小TTC 1.04 s で回避。 |
| initial_gap 40–60 m × ego_speed 80–100 kph | 3 | 0 → 1 | 8.9 → 0.3 | 2.81 → 0.04 | REGRESSION_SUSPECTED: 不合格 0→1/3。b015 は v3.3 が 3.00 s から減速した一方、v3.4 は 5.05 s まで定速で衝突。b013 と b014 は両版とも回避。 |
| initial_gap 40–60 m × ego_speed 100–120 kph | 1 | 0 → 0 | 15.9 → 7.2 | 4.53 → 1.87 | NO_REGRESSION: 指定の1件 b019 は両版合格。最小車間 15.93→7.17 m、最小TTC 4.53→1.87 s と余裕は減少した。未充足の2件分に一般化しない。 |
| initial_gap 60–80 m × ego_speed 80–100 kph | 3 | 0 → 0 | 29.4 → 16.8 | 6.08 → 2.89 | NO_REGRESSION: b021〜b023 は両版とも3件全て回避。最小車間の下限は 29.35→16.79 m に縮小したが、v3.4 でも最小TTCは全件 2.89 s 以上。 |
| initial_gap 60–80 m × ego_speed 100–120 kph | 3 | 0 → 0 | 24.6 → 13.8 | 4.52 → 2.60 | NO_REGRESSION: b027〜b029 は両版とも3件全て回避。最小車間の下限は 24.60→13.77 m に縮小したが、v3.4 でも最小TTCは全件 2.60 s 以上。 |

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
- AI が見たもの（verdict）: sut_facts.json, validity.yaml, birdseye/cut_in_lht-b002.v3.3.png, kpis/cut_in_lht-b002.v3.3.json, birdseye/cut_in_lht-b002.v3.4.png, kpis/cut_in_lht-b002.v3.4.json, birdseye/cut_in_lht-b003.v3.3.png, kpis/cut_in_lht-b003.v3.3.json, birdseye/cut_in_lht-b003.v3.4.png, kpis/cut_in_lht-b003.v3.4.json, birdseye/cut_in_lht-b004.v3.3.png, kpis/cut_in_lht-b004.v3.3.json, birdseye/cut_in_lht-b004.v3.4.png, kpis/cut_in_lht-b004.v3.4.json, birdseye/cut_in_lht-b007.v3.3.png, kpis/cut_in_lht-b007.v3.3.json, birdseye/cut_in_lht-b007.v3.4.png, kpis/cut_in_lht-b007.v3.4.json, birdseye/cut_in_lht-b008.v3.3.png, kpis/cut_in_lht-b008.v3.3.json, birdseye/cut_in_lht-b008.v3.4.png, kpis/cut_in_lht-b008.v3.4.json, birdseye/cut_in_lht-b009.v3.3.png, kpis/cut_in_lht-b009.v3.3.json, birdseye/cut_in_lht-b009.v3.4.png, kpis/cut_in_lht-b009.v3.4.json, birdseye/cut_in_lht-b013.v3.3.png, kpis/cut_in_lht-b013.v3.3.json, birdseye/cut_in_lht-b013.v3.4.png, kpis/cut_in_lht-b013.v3.4.json, birdseye/cut_in_lht-b014.v3.3.png, kpis/cut_in_lht-b014.v3.3.json, birdseye/cut_in_lht-b014.v3.4.png, kpis/cut_in_lht-b014.v3.4.json, birdseye/cut_in_lht-b015.v3.3.png, kpis/cut_in_lht-b015.v3.3.json, birdseye/cut_in_lht-b015.v3.4.png, kpis/cut_in_lht-b015.v3.4.json, birdseye/cut_in_lht-b019.v3.3.png, kpis/cut_in_lht-b019.v3.3.json, birdseye/cut_in_lht-b019.v3.4.png, kpis/cut_in_lht-b019.v3.4.json, birdseye/cut_in_lht-b021.v3.3.png, kpis/cut_in_lht-b021.v3.3.json, birdseye/cut_in_lht-b021.v3.4.png, kpis/cut_in_lht-b021.v3.4.json, birdseye/cut_in_lht-b022.v3.3.png, kpis/cut_in_lht-b022.v3.3.json, birdseye/cut_in_lht-b022.v3.4.png, kpis/cut_in_lht-b022.v3.4.json, birdseye/cut_in_lht-b023.v3.3.png, kpis/cut_in_lht-b023.v3.3.json, birdseye/cut_in_lht-b023.v3.4.png, kpis/cut_in_lht-b023.v3.4.json, birdseye/cut_in_lht-b027.v3.3.png, kpis/cut_in_lht-b027.v3.3.json, birdseye/cut_in_lht-b027.v3.4.png, kpis/cut_in_lht-b027.v3.4.json, birdseye/cut_in_lht-b028.v3.3.png, kpis/cut_in_lht-b028.v3.3.json, birdseye/cut_in_lht-b028.v3.4.png, kpis/cut_in_lht-b028.v3.4.json, birdseye/cut_in_lht-b029.v3.3.png, kpis/cut_in_lht-b029.v3.3.json, birdseye/cut_in_lht-b029.v3.4.png, kpis/cut_in_lht-b029.v3.4.json
