# Scenario Factory（scenario-master）

A社向けのシナリオ V&V ファクトリーのデモです。正本は ASAM OpenSCENARIO DSL 2.2（A社プロファイル v0）。
AI（Steward）が曖昧な依頼を構造化して DSL を起草し、esmini を MCP 経由で実際に走らせ、鳥瞰図と KPI を見て
**試験として意味があるか**と **SUT の合否・回帰**を自分で判断します。機械（`python -m src`）が受け持つのは、ファミリーに
よらない汎用ゲート（L0 構文、L1 空間、L2 XML＋XSD、L3 シミュレーションの健全性、L4 ライブラリ整合）と、再現できる成果物・
証拠だけです。AI の判断は、会話を見ない別の評価モデル（Agents API outcome）が同じ証拠ファイルで審査し、最後に人が GitHub の
権限のもとで承認します。LLM は XML を書きません。設計の全体は [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) を参照してください。

## 何が本物で、何がモックか
| 要素 | 状態 |
|---|---|
| esmini 3.13.0 によるシミュレーション（受動の自車・基準ドライバー・SUT、鳥瞰図） | 本物 |
| 汎用ゲート L0–L4、カバレッジ、エビデンスのハッシュチェーン、OpenSCENARIO 1.3 XSD 検証 | 本物（決定的） |
| 意味の判定・期待クラス・SUT の合否・回帰（`validity.yaml`、`verdict.yaml`） | 本物（Steward が画像と KPI を見て書く） |
| 独立審査（Agents API outcome、`ai-review:*` ラベル） | 本物 |
| OpenAI Agents API（保存済みエージェント、hosted sandbox、stdio MCP、vault、automations） | 本物 |
| GitHub（Issue フォーム、Actions、App トークン、ruleset、CODEOWNERS、Release） | 本物 |
| SUT（`sut/v3.3.yaml`, `sut/v3.4.yaml`） | **モック**: esmini `ALKS_R157SM_Controller` の `lateralTrigDistance` 違い（0.3 / 2.0） |
| 露出重み（`manifest.yaml` の `exposure`） | 合成値【仮定】 |
| 依頼文・評価ログ | 合成データ |
| CarMaker / CARLA / Foretify / Applied | **未実装**。デモのシミュレータは esmini のみ（商用ツールは対象外）。拡張経路（アダプタレジストリ＋MCP の `SimulatorClient`）は ARCHITECTURE.md §7 に記述のみ |

## クイックスタート
```bash
# 依存（Python 3.12 venv + requirements.txt、Linux なら esmini、XSD を sha256 固定で取得）
scripts/bootstrap.sh --venv .venv
source .venv/bin/activate
export ESMINI_BIN=/path/to/esmini/bin      # macOS などローカル esmini。Linux は ./.esmini/bin が既定

# ローカル実行（Issue 41 の依頼を手で処理する例。AI の代わりに人が validity.yaml / verdict.yaml を書く）
python -m src classify REQ-41              # in_range / out_of_range / new_family とポリシー検査
python -m src run REQ-41                   # 生成・L0–L3・受動の自車と基準ドライバーの実行・鳥瞰図 → facts.json
#   evidence/requests/REQ-41/validity.yaml を書く（各具体シナリオが試験として意味があるか、期待クラス）
python -m src evaluate REQ-41              # 意味のある具体シナリオだけ SUT で実行 → sut_facts.json
#   evidence/requests/REQ-41/verdict.yaml を書く（SUT ごとの合否、回帰）
python -m src finalize REQ-41              # L4・ライブラリ・カバレッジ・レポート・証拠
python -m src verify REQ-41                # 機械の全段階を、コミット済みの AI ファイルで再実行してハッシュ比較
python -m src publish REQ-41 --dry-run     # GitHub API 呼び出し計画だけを表示（exit 5 = credential_stale）
python -m pytest -q
```

### CLI（`python -m src <cmd>`、リポジトリのルートで実行）
| コマンド | 内容 |
|---|---|
| `l0 <path.osc>...` | L0（プロファイル＋ANTLR）を実行して JSON を表示 |
| `classify REQ-n [--base REF]` | in_range/out_of_range/new_family、論理差分、ポリシー検査（違反は exit 2） |
| `run REQ-n [--base REF]` | 具体化 → L0–L3 → 受動の自車と基準ドライバーを esmini で実行 → 鳥瞰図 → `facts.json`（exit 0 / 1 汎用ゲートで空間が壊れている / 2 ポリシー / 3 入力） |
| `evaluate REQ-n` | `validity.yaml` の形式と件数 → 意味のある具体シナリオを SUT で実行 → `sut_facts.json`（`validity.yaml` を凍結。exit 1 は件数不足） |
| `finalize REQ-n` | `verdict.yaml` の形式、L4、ライブラリ・カバレッジ・レポート・証拠（exit 4 は AI が人の判断を求めた） |
| `verify REQ-n \| --all-changed [--base REF]` | 機械の全段階の再実行、ハッシュ比較、AI ファイルの改変検出、エビデンスチェーンの検証（exit 0/1） |
| `baseline <family> [--issue N]` | `kind: new_family` の request.yaml（`REQ-N`、無ければ manifest の baseline id）を書いて run |
| `publish REQ-n [--dry-run]` | Git Data API で PR を作成・更新（トークンが古ければ何も書かずに exit 5） |
| `coverage snapshot \| freshness \| holes` | カバレッジのスナップショット、鮮度、穴の一覧 |
| `safety-case report` | `coverage/safety_case.md` |
| `dist build --out build/dist` | 全 concrete × 登録アダプタの出力と manifest |
| `map gen` | `maps/highway_lht_2lane.xodr` の再生成 |

### エージェント層（API は呼ばない確認）
```bash
python agent/deploy.py apply --dry-run     # vault・資格情報・保存済みエージェント・automations のペイロード（秘密は伏字）
python agent/deploy.py rotate --dry-run
python agent/launch.py issue --number 41 --dry-run
python agent/launch.py review --pr 7 --dry-run
python agent/launch.py merged --pr 7 --dry-run
```

## 流れ
1. Issue フォーム（`scenario-request`）→ `intake.yml` → `agent/launch.py issue`。`metadata.request_id` でセッションを
   全ページ検索し、無ければ保存済み Steward エージェントから作成します。ターンの前に outcome（独立審査の基準）を設定します。
2. Steward（`agent/steward.md`）が影響分析、request.yaml・rationale.md・DSL を起草し、`run` → 鳥瞰図と KPI を見て
   `validity.yaml` → `evaluate` → `verdict.yaml` → `finalize` → `python -m src publish`。意味のある具体シナリオが足りなければ
   DSL に実現可能性の制約を足して `run` からやり直します（最大 3 回）。ポリシー違反は needs_human で停止します。
3. ターンの後、outcome の評価モデルが証拠ファイルを見て pass / needs_revision を返し、needs_revision なら Steward が直します。
   最終的な評価を PR にコメントし、`ai-review:pass` / `ai-review:needs-revision` ラベルを付けます。
4. PR では `gate.yml` が base の `src/` で head のデータを `verify --all-changed`（必須チェック `gate`）。`python -P` で
   head の作業ディレクトリを import 経路から外し、`src` の読み込み元が base であることをアサートしてから実行します。
5. changes requested → `review.yml` → 同じセッションに新しいターン（再び独立審査）。
6. マージ → `pr-closed.yml` がスナップショットを再確認し、配布物の Release を作成して、同じセッションでクローズ処理。
7. 定期実行: RegWatch（毎週月曜 07:00 JST、規制変更を `source:regulation` Issue に）、鮮度点検（毎日 06:00 JST、
   stale なセルを `source:freshness` Issue に）。

## 仮名化（データ区分ルール）
Agents API に送る Issue・レビュー本文は、送信前に `agent/launch.py` の `PSEUDONYMS` 表で SUT・製品名を置換します
（単語単位、大文字小文字を区別）。

| 実名 | 仮名 |
|---|---|
| E2E | SUT-A |
| ProPilot | PRODUCT-X |
| Highway Assist | FEATURE-H |

バージョン番号（v3.3 / v3.4）は回帰比較に必要なため残します。

## リポジトリ設定
1. `scripts/setup_repo.sh [owner/repo]`: ラベル（`scenario-request`、`source:*`、`in-range`、`out-of-range`、`new-family`、
   `needs-safety-approval`、`needs-human`、`ai-review:pass`、`ai-review:needs-revision`）と `main` のルールセット（PR 必須、
   1 承認、コードオーナーレビュー、古い承認の破棄、必須チェック `gate`、バイパスなし）。
2. Actions secrets: `OPENAI_API_KEY`、`APP_ID`、`APP_PRIVATE_KEY`（GitHub App: Contents・Issues・Pull requests・
   Variables が write、Workflows なし）。
3. `deploy-agents.yml`（`agent/**` の main への push、または手動）が `agent/deploy.py apply --gh-variables` を実行し、
   repo variables `SF_VAULT_ID`、`SF_STEWARD_AGENT_ID`、`SF_REGWATCH_AGENT_ID` を書きます。
4. `rotate-credentials.yml` が 30 分ごとに App トークンで vault の `GITHUB_TOKEN` と `github-mcp` を更新します
   （vault に入れるトークンはジョブ終了で失効しないよう `skip-token-revoke: true`）。GitHub の定期実行は遅延・間引きされるため、
   `intake`・`review`・`pr-closed` もセッションのターンを送る直前に同じ更新（`agent/deploy.py rotate`）を行います。
5. デモの撮り直し: `scripts/reset_demo.sh`（既定 `BASELINE_TAG=sf-baseline-v2`: 空のライブラリ。過去の Release は残す。
   消すときだけ `DELETE_RELEASES=1`）。

## 実行結果
v2（2027-01-01）: Issue #20（空のライブラリのベースライン作成）→ Steward セッション 1,129 秒・試行 3 回 → PR #21
（`new-family`）。32 件を esmini で実行し、鳥瞰図を見て 29 件を意味あり・3 件を意味なし（割り込みが成立しない）と判定、
各セル目標まで 16 件を SUT で評価して v3.3 の不合格 0 件 → v3.4 4 件（REGRESSION_SUSPECTED）。独立審査は 1 回目
needs_revision（b011 は前方への割り込みではなく側面接触なのに「意味あり」と判定していた）→ Steward が意味なしに直して
やり直し → 2 回目 pass。PR に 16 件分の esmini 動画（MP4、不合格を含む 4 件はインライン GIF）と鳥瞰図。セッション費用 7.22 ドル。
先行の Issue #17 → PR #18 では、独立審査が「KPI は衝突なし、判定は衝突あり」という矛盾を指摘し、原因は機械側の接触判定
（軸平行の箱）のバグだった。向き付きの箱に直して esmini の衝突ログと 96/96 一致させ、PR #18 は閉じて #20 でやり直した。
v1（2026-12-31、割り込みの判定をコードで書いた版）の記録: Issue #7 → PR #8、Issue #9 → PR #10、Issue #14 → PR #15。
実機で見つかって直した課題は [docs/ARCHITECTURE.md §8](docs/ARCHITECTURE.md#8-github-上の-e2e) を参照してください。
