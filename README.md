# Scenario Factory デモ（scenario-master-demo）

自然文のシナリオ依頼（GitHub Issue）を、LLM エージェントが決定的なファクトリーへの入力に翻訳し、
決定的なゲートが合否を判定し、人間の安全承認者が論理空間の変更を承認する ― という分業のデモです。

## 何が本物で、何がモックか
| 要素 | 状態 |
|---|---|
| esmini 3.13.0 によるシミュレーション、ゲート判定（受動 ego 実行） | 本物 |
| OpenAI Agents API セッション（OpenAI-hosted sandbox、ネットワーク制限、artifacts） | 本物 |
| PR 作成（Actions 上の決定的 publisher が GitHub App bot として作成） | 本物 |
| GitHub Actions / ruleset / CODEOWNERS による承認フロー | 本物 |
| SUT（`sut/v3.3.yaml`, `sut/v3.4.yaml`） | **モック**：esmini の ALKS コントローラのパラメータ違い |
| Issue の依頼文・評価ログ | 合成データ |

## 流れ
1. Issue に `scenario-request` ラベル → `intake.yml` が `agent/launch.py start` を実行し、Agents API セッションを作成。
2. エージェントが `requests/REQ-<n>/request.yaml` と `rationale.md` を書き、DSL を編集し、`python -m factory run` を実行。
3. ゲートが不成立の concrete を棄却 → エージェントは実現可能性の制約追加のみで修復（依頼セルの縮小はファクトリーが検出して拒否）。
4. エージェントは成果物を `/workspace/outputs/REQ-<n>/` に出力して終了（ターン完了時に不変の artifact として公開される）。
5. Actions ランナー上の `launch.py` が artifact をチェックアウトへダウンロードし、`python -m factory verify` で再検証してから
   `python -m factory publish` を実行。Git Data API で PR を作成し、ラベル付与と Issue へのコメントを行う。
   ファクトリーの結果が `ok` 以外（needs_human 等）のときは PR を作らず、Issue に人間の判断が必要な旨をコメントします。
6. PR では `gate.yml` が **base ブランチの** ファクトリーで head のデータを再検証（必須チェック `gate`）。
7. `logical.osc` の変更は CODEOWNERS により安全承認者の承認が必須。changes requested のレビューは `review.yml` が
   同じセッションへ新しいターンとして送り、同様に artifact 取得 → verify → publish で PR を更新します。

LLM は合否を判断しません。判断はゲートとファクトリーの出力だけです（`agent/instructions.md`）。

## ローカル実行
```bash
export ESMINI_BIN=/path/to/esmini/bin      # 既定: ./.esmini/bin
python -m factory classify REQ-41
python -m factory run REQ-41               # exit 0=OK, 1=gate 棄却あり, 2=needs_human
python -m factory publish REQ-41 --dry-run # API 呼び出し計画のみ表示
python agent/launch.py start --issue 41 --dry-run   # セッション作成ペイロードを表示（API は呼ばない）
python agent/launch.py review --pr 7 --dry-run
APP_ID=... python agent/launch.py mint-token        # ~/.config/github/agent_app.pem から installation token を発行（要 PyJWT）
```

## request.yaml スキーマ
```yaml
id: REQ-41
issue: 41
family: cut_in_lht
kind: extend_space        # または fill_coverage
summary: "..."            # 日本語 1 行
requested_cells:          # 縮小禁止チェックの基準（目標・カバレッジは主指標 gap_x_ego のセルで数える）
  - {initial_gap: [10, 20], ego_speed: [80, 120], rel_speed: [10, 30]}   # rel_speed は生成フィルタのみ（DSL 範囲内）
logical_changes:
  - "initial_gap: [20m..80m] -> [10m..80m]"
regression_check: {baseline: v3.3, candidate: v3.4}
```

## 仮名化（データ区分ルール）
Agents API に送るのは Issue のタイトルと本文だけです。送信前に `agent/launch.py` の `PSEUDONYMS` 表で
SUT・製品名を置換します（単語単位、大文字小文字を区別）。

| 実名 | 仮名 |
|---|---|
| E2E | SUT-A |
| ProPilot | PRODUCT-X |
| Highway Assist | FEATURE-H |

バージョン番号（v3.3 / v3.4）は回帰比較に必要なため残します。

## セキュリティ設計
- エージェントは **GitHub の書き込み権限を一切持ちません**。サンドボックスには資格情報を渡さず、ネットワークは
  `github.com`（公開リポジトリの clone）と `release-assets.githubusercontent.com`（esmini）のみ許可。
- PR・ラベル・コメントは、Actions 上で動く決定的な publisher（`factory/publish.py`）が GitHub App bot として作成します。
  トークンは各ワークフロー実行で `actions/create-github-app-token` が発行する短命のものです。
- artifact は `requests/REQ-<n>/`、`families/`、`coverage.json` 配下のパスだけを受け付け、publish 前にランナーで `verify` します。
- セッション予算は 300 セント（`spend_control`）。
- ゲートは base ブランチのコードで実行されるため、PR が自分の判定器を書き換えることはできません。

## リポジトリ設定
`scripts/setup_repo.sh` がラベルと `main` の ruleset（PR 必須、1 承認、コードオーナーレビュー、古い承認の破棄、必須チェック `gate`、バイパスなし）を作成します。
Actions secrets: `APP_ID`, `APP_PRIVATE_KEY`, `OPENAI_API_KEY`。
