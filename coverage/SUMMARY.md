# カバレッジ サマリー

有効な具体シナリオ（AI が試験として意味ありと判定し、人が承認したもの）のみ計上。重み = 暴露重み（manifest.yaml exposure、【仮定】の合成値）× 危険度重み（AI が付けた期待クラスの構成、gates.yaml coverage.classes、【仮定】）。

## highway/cut_in_lht（主指標 `gap_x_ego`、目標 3 件/セル、基準日 2026-12-28）

- 重み付きカバレッジ **0.0%**（重みなし 0.0%、目標達成 0/6 セル）
- 鮮度: 陳腐化セル 0 件（最新ビルド v3.4）
- 暴露重みの前提: 【仮定】合成値。実走行データ（ISMR 等）による暴露頻度ではありません。主セル（initial_gap × ego_speed）ごとの相対重み。

| セル | 有効 | 目標 | 重み | 最終評価ビルド | 評価日 | 陳腐化 |
|---|---|---|---|---|---|---|
| initial_gap 20–40 m × ego_speed 80–100 kph | 0 | 3 | 0.66 | — | — | — |
| initial_gap 20–40 m × ego_speed 100–120 kph | 0 | 3 | 0.36 | — | — | — |
| initial_gap 40–60 m × ego_speed 80–100 kph | 0 | 3 | 0.72 | — | — | — |
| initial_gap 40–60 m × ego_speed 100–120 kph | 0 | 3 | 0.42 | — | — | — |
| initial_gap 60–80 m × ego_speed 80–100 kph | 0 | 3 | 0.54 | — | — | — |
| initial_gap 60–80 m × ego_speed 100–120 kph | 0 | 3 | 0.3 | — | — | — |

### 穴（重み × 不足件数の降順）

1. initial_gap 40–60 m × ego_speed 80–100 kph: 0/3（不足 3、優先度 2.16）
2. initial_gap 20–40 m × ego_speed 80–100 kph: 0/3（不足 3、優先度 1.98）
3. initial_gap 60–80 m × ego_speed 80–100 kph: 0/3（不足 3、優先度 1.62）
4. initial_gap 40–60 m × ego_speed 100–120 kph: 0/3（不足 3、優先度 1.26）
5. initial_gap 20–40 m × ego_speed 100–120 kph: 0/3（不足 3、優先度 1.08）
6. initial_gap 60–80 m × ego_speed 100–120 kph: 0/3（不足 3、優先度 0.9）
