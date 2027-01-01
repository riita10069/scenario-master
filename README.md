# Scenario Factory（scenario-master）

A社向けの決定的なシナリオ V&V ファクトリーのデモです。正本は ASAM OpenSCENARIO DSL 2.2（A社プロファイル v0）。
AI が曖昧な依頼を構造化して DSL を起草し、100 % 決定的なコード（`python -m src`）が パース・グラウンディング・具体化・
変換・検証を行い、AI が MCP 経由で監査・自己修正し、人間が GitHub の権限のもとで承認します。LLM は XML を書きません。
設計の全体は [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) を参照してください。

## 何が本物で、何がモックか
| 要素 | 状態 |
|---|---|
| esmini 3.13.0 によるシミュレーション（受動 ego での妥当性判定、反実仮想、俯瞰図） | 本物 |
| L0–L6 ゲート、カバレッジ、エビデンスのハッシュチェーン、OpenSCENARIO 1.3 XSD 検証 | 本物（決定的） |
| L5 の画像監査（Responses API、構造化出力） | 本物（`SF_OPENAI_KEY` が無ければ `skipped:no_credentials`） |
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

# ローカル実行（Issue 41 の依頼を手で処理する例）
python -m src classify REQ-41              # in_range / out_of_range とポリシー検査
python -m src run REQ-41                   # exit 0 ok / 1 棄却あり / 2 needs_human / 3 入力エラー / 4 L3・L5 不一致
python -m src verify REQ-41                # コミット済み入力からの決定的再実行とハッシュ比較
python -m src publish REQ-41 --dry-run     # GitHub API 呼び出し計画だけを表示（exit 5 = credential_stale）
python -m pytest -q
```

### CLI（`python -m src <cmd>`、リポジトリのルートで実行）
| コマンド | 内容 |
|---|---|
| `l0 <path.osc>...` | L0（プロファイル＋ANTLR）を実行して JSON を表示 |
| `classify REQ-n [--base REF]` | in_range/out_of_range、論理差分、ポリシー検査（違反は exit 2） |
| `run REQ-n [--base REF] [--no-l5]` | 具体化 → L1 → L2 → L3 → L4 → L5 → L6 → SUT → 回帰 → カバレッジ → エビデンス → 報告 |
| `verify REQ-n \| --all-changed [--base REF] [--no-l5]` | 決定的再実行、ハッシュ比較、L5 記録の確認、エビデンスチェーンの検証（exit 0/1。`--no-l5` はローカル専用で L5 記録の欠落を許容。CI では使わない） |
| `baseline <family> [--no-l5]` | `manifest.yaml` の baseline から `evidence/requests/REQ-0/request.yaml`（`kind: new_family`）を書いて run |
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
   全ページ検索し、無ければ保存済み Steward エージェントから作成してターンを送ります。
2. Steward（`agent/steward.md`）が影響分析、request.yaml・rationale.md・DSL を起草し、`classify` / `run` を実行。
   exit 1 は DSL の制約・パラメータ調整だけで自己修正、exit 2/4 は needs_human で停止。最後に `python -m src publish`。
3. PR では `gate.yml` が base の `src/` で head のデータを `verify --all-changed`（必須チェック `gate`）。`python -P` で
   head の作業ディレクトリを import 経路から外し、`src` の読み込み元が base であることをアサートしてから実行します。
4. changes requested → `review.yml` → 同じセッションに新しいターン。
5. マージ → `pr-closed.yml` がスナップショットを再確認し、配布物の Release を作成して、同じセッションでクローズ処理。
6. 定期実行: RegWatch（毎週月曜 07:00 JST、規制変更を `source:regulation` Issue に）、鮮度点検（毎日 06:00 JST、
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
1. `scripts/setup_repo.sh [owner/repo]`: ラベル（`scenario-request`、`source:*`、`in-range`、`out-of-range`、
   `needs-safety-approval`、`needs-human`）と `main` のルールセット（PR 必須、1 承認、コードオーナーレビュー、
   古い承認の破棄、必須チェック `gate`、バイパスなし）。
2. Actions secrets: `OPENAI_API_KEY`、`APP_ID`、`APP_PRIVATE_KEY`（GitHub App: Contents・Issues・Pull requests・
   Variables が write、Workflows なし）。
3. `deploy-agents.yml`（`agent/**` の main への push、または手動）が `agent/deploy.py apply --gh-variables` を実行し、
   repo variables `SF_VAULT_ID`、`SF_STEWARD_AGENT_ID`、`SF_REGWATCH_AGENT_ID` を書きます。
4. `rotate-credentials.yml` が 30 分ごとに App トークンで vault の `GITHUB_TOKEN` と `github-mcp` を更新します
   （vault に入れるトークンはジョブ終了で失効しないよう `skip-token-revoke: true`）。GitHub の定期実行は遅延・間引きされるため、
   `intake`・`review`・`pr-closed` もセッションのターンを送る直前に同じ更新（`agent/deploy.py rotate`）を行います。
5. デモの撮り直し: `BASELINE_TAG=sf-baseline scripts/reset_demo.sh`（過去の Release は残す。消すときだけ `DELETE_RELEASES=1`）。

## E2E の実行結果（2026-12-31）
Issue #7 → PR #8（範囲外）: Steward セッション 298.8 秒、試行 1 は exit 1（F1 で 6 件中 5 件棄却）、試行 2 で幾何の制約を
追加して exit 0、FAIL v3.3 0 → v3.4 2（cc_driver）、L5 は 2 件が L3 と一致（0.99）、`gate` は 32 秒で合格。
安全担当の差し戻しを同じセッションが 222.8 秒で直し（試行 3）、`gate` 38 秒 → 承認 → マージ → Release `scenarios-REQ-7`。
Issue #9 → PR #10（範囲内）: 171.9 秒・試行 1 回、`gate` 30 秒 → 承認 → マージ → Release `scenarios-REQ-9` →
Agent が同じセッションで要約を書いて Issue を閉じた（重み付きカバレッジ 94.8% → 100.0%）。
実機で見つかって直した 7 件の課題（トークン失効、gate の import 経路、`.cache` の symlink、libGL、failed セッション、
費用上限での close-out 失敗、RegWatch の vault）は [docs/ARCHITECTURE.md §8](docs/ARCHITECTURE.md#8-github-上の-e2e2026-12-31) を参照してください。
