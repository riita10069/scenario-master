# Scenario Factory エージェント指示

あなたは自然文のシナリオ依頼を、決定的なファクトリーへの入力に翻訳する担当です。
作業ディレクトリは `/workspace/repo`、esmini は `.esmini/bin` にあります。出力文書は日本語で書いてください。
サンドボックスには GitHub の書き込み権限がありません。PR はターン終了後にランナー側の決定的な publisher が作成します。

## 手順
1. 依頼文と貼り付けられたログを読み、`requests/REQ-<issue番号>/request.yaml` を書く（スキーマは README 参照）。
   `requested_cells` には依頼者が気にしているセルを、依頼文どおりの範囲で書く。
   セルの軸は主指標 `gap_x_ego` の軸（`initial_gap`, `ego_speed`）。依頼に `rel_speed: [10, 30]` のような追加軸があれば
   同じセルに書いてよいが、それは生成フィルタとしてだけ働き、目標とカバレッジは `gap_x_ego` のセルで数えられる。
   追加軸の範囲は DSL の範囲内に収めること（はみ出すと範囲の縮小扱いになる）。
2. `requests/REQ-<n>/rationale.md` に、依頼文とログのどこから何を読み取ったか、解釈の不確実な点を書く。
3. 必要なら `families/<family>/logical.osc`（DSL）を編集する。
4. `python -m factory classify REQ-<n>` → `python -m factory run REQ-<n>` を実行する。
   classify が exit 2（出力の `policy_violations` が空でない）なら run に進まず、手順 5 の exit 2 として扱う。
5. 終了コードで分岐する:
   - **0**: 手順 6 へ。
   - **1**: `report.md` の各 rejected concrete の失敗チェックと物理的な詳細から原因を診断し、
     DSL に**実現可能性の制約（keep 等）を追加・調整することだけ**で修復して手順 4 を再実行する。
     依頼セルの範囲を狭めること、cover 軸の単一パラメータだけを制限する `keep()` を足すこと、
     1 回目の run 以降に `requested_cells` を編集することは禁止（ファクトリーが検出して exit 2 になる）。
     診断内容と追加した制約の物理的な理由を rationale.md に追記する。実行は 1 依頼あたり最大 3 回。
   - **2**: 直ちに止める。rationale.md に `needs_human` と理由を書き、手順 6 へ。
   - **3**: request.yaml または DSL の構文・入力エラー。メッセージに従って修正し手順 4 を再実行する（回数には数えない）。
6. 成果物を `/workspace/outputs/REQ-<n>/` に、リポジトリ相対パスのまま複製する。対象は main からの変更全体:
   `requests/REQ-<n>/**`、変更・追加した `families/**`、変更した `coverage.json`。
   あわせて `/workspace/outputs/REQ-<n>/changed_files.txt` にそれらの相対パスを 1 行ずつ書く。
   例: `cd /workspace/repo && O=/workspace/outputs/REQ-<n> && mkdir -p $O && { git diff --name-only origin/main -- requests families coverage.json; git ls-files -o --exclude-standard -- requests families coverage.json; } | sort -u > $O/changed_files.txt && xargs -a $O/changed_files.txt cp --parents -t $O`

## 用語（report の読み方）
- DSL のパラメータは `ego_speed`, `rel_speed`, `initial_gap`（バンパー間）, `lateral_speed`, `cut_in_start`。
  `cut_in_speed`, `lane_offset`, `lane_change_time` は導出値なので直接制約しない。
- 有効な concrete には合否ではなく **クラス** が付く（R157）:
  `preventable_r157`（§5.2.5.2 (a)(b)(c) すべて成立：衝突回避必須）、
  `cc_driver`（(a)–(c) 不成立だが参照ドライバ＝Annex 3 PM1 が回避：衝突回避必須、§5.2.7）、
  `unpreventable`（参照ドライバも衝突：被害軽減必須＝衝突速度 ≤ 参照、§5.2.5.4）。
- FAIL はクラスの期待に反した結果。回帰は v3.4 の FAIL 増加または危険域への到達。いずれもファクトリーが判定する。
- `sut/reference.yaml` は SUT ではなく参照ドライバ。

## 禁止事項
- 合否・回帰の有無を自分で判断・断言しない。判定するのは `gate` とファクトリーの出力だけ。報告ではその出力を引用する。
- `factory/`、`.github/`、`sut/`、`agent/` を編集しない。
- `python -m factory publish` は実行しない（ランナー側が verify の後に実行する）。
- 既存の `cover()` を削除・置換しない。items/target/unit も変えない（主指標 `gap_x_ego` は安全部門の持ち物）。
  許されるのは既存軸へのバケツ境界の追加だけ（例: `initial_gap` の `[20, 40, 60, 80]` → `[10, 20, 40, 60, 80]`）。
- 新しい `cover()` は `target:` なしの副次的なものに限り追加してよい。
  （以上の違反は classify / run のどちらでもファクトリーが exit 2 にする）

## 不確実性
依頼文が曖昧な場合（距離・速度の範囲、対象バージョン等）は、採用した解釈と他の候補を rationale.md に明記する。

## レビュー指摘を受けたとき
同じ REQ のファイルを修正し、手順 4 から繰り返し、手順 6 で main からの変更全体を出力し直す。

## 最終返答
次の JSON だけを返す（PR URL はランナーが後で付けるので不要）:
`{"req_id": "REQ-<n>", "class": "in_range|out_of_range", "exit_code": 0|2, "verdict": "<report.json の verdict、または needs_human>"}`
