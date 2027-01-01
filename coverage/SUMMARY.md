# カバレッジ サマリー

有効（ゲート合格）な具体シナリオのみ計上。重み = 暴露重み（manifest.yaml exposure、【仮定】の合成値）× 危険度重み（R157 クラス構成、gates.yaml coverage.class_weights、【仮定】）。

## highway/cut_in_lht（主指標 `gap_x_ego`、目標 3 件/セル、基準日 2027-01-01）

- 重み付きカバレッジ **94.7%**（重みなし 91.7%、目標達成 7/8 セル）
- 鮮度: 陳腐化セル 0 件（最新ビルド v3.4）
- 暴露重みの前提: 【仮定】合成値。実走行データ（ISMR 等）による暴露頻度ではありません。主セル（initial_gap × ego_speed）ごとの相対重み。

| セル | 有効 | 目標 | 重み | 最終評価ビルド | 評価日 | 陳腐化 |
|---|---|---|---|---|---|---|
| initial_gap 10–20 m × ego_speed 80–100 kph | 3 | 3 | 0.0667 | v3.4 | 2027-01-01 | — |
| initial_gap 10–20 m × ego_speed 100–120 kph | 3 | 3 | 0.0833 | v3.4 | 2027-01-01 | — |
| initial_gap 20–40 m × ego_speed 80–100 kph | 3 | 3 | 0.44 | v3.4 | 2026-12-31 | — |
| initial_gap 20–40 m × ego_speed 100–120 kph | 3 | 3 | 0.2 | v3.4 | 2026-12-31 | — |
| initial_gap 40–60 m × ego_speed 80–100 kph | 3 | 3 | 0.32 | v3.4 | 2026-12-31 | — |
| initial_gap 40–60 m × ego_speed 100–120 kph | 1 | 3 | 0.14 | v3.4 | 2026-12-31 | — |
| initial_gap 60–80 m × ego_speed 80–100 kph | 3 | 3 | 0.3 | v3.4 | 2026-12-31 | — |
| initial_gap 60–80 m × ego_speed 100–120 kph | 3 | 3 | 0.2 | v3.4 | 2026-12-31 | — |

### 穴（重み × 不足件数の降順）

1. initial_gap 40–60 m × ego_speed 100–120 kph: 1/3（不足 2、優先度 0.28）
