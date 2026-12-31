# Scenario Factory アーキテクチャ

A社向けの決定的なシナリオ V&V ファクトリーです。正本（source of truth）は ASAM OpenSCENARIO DSL 2.2
（A社プロファイル v0、`profile/PROFILE.md`）で、OpenAI Agents API と GitHub だけで自律的に動きます。

## 1. AI–機械–人間のサンドイッチ
役割を 3 層に分け、層の間は必ずファイルと終了コードでつなぎます。

| 層 | 担当 | やること | やらないこと |
|---|---|---|---|
| AI（Steward / RegWatch） | LLM | 曖昧な入力の構造化、影響分析、DSL・request.yaml・rationale.md の起草、MCP 経由の監査と自己修正 | XML・concrete・カバレッジ・エビデンスを書く、合否を決める |
| 機械（`python -m src`） | 100 % 決定的なコード | パース（L0）、グラウンディング（L1）、具体化、変換と XSD 検証（L2）、シミュレーション判定（L3/L4）、ライブラリ整合（L6）、SUT 評価、回帰、カバレッジ、エビデンス、PR 作成 | 判断の解釈、承認 |
| 人間 | 安全部門・シナリオ担当 | 論理空間の変更と needs_human の承認・却下 | 生成物の手編集 |

GitHub の権限（CODEOWNERS、ルールセット、App の権限）が人間の承認を強制します。LLM は XML を一切書きません。

```mermaid
flowchart LR
  subgraph Human["人間（GitHub）"]
    I[Issue フォーム<br/>scenario-request]
    R[PR レビュー<br/>CODEOWNERS + ruleset]
  end
  subgraph Actions["GitHub Actions（App トークン）"]
    IN[intake.yml]
    RV[review.yml]
    PC[pr-closed.yml<br/>release]
    GT[gate.yml<br/>base src × head data]
    RO[rotate-credentials.yml<br/>*/30]
  end
  subgraph Agents["OpenAI Agents API"]
    ST[Steward セッション<br/>hosted large sandbox]
    RW[RegWatch<br/>週次 automation]
    FR[鮮度点検<br/>日次 automation]
    V[(Vault)]
  end
  subgraph Machine["決定的ファクトリー python -m src"]
    C[classify / run<br/>L0–L6, SUT, 回帰, カバレッジ]
    MCP[esmini_mcp<br/>stdio MCP]
    P[publish<br/>Git Data API]
  end
  I --> IN --> ST
  RW -->|Issue 起票| I
  FR -->|Issue 起票| I
  ST -->|DSL / request.yaml| C
  C --> MCP
  ST -->|監査| MCP
  C --> P --> R
  R -->|changes requested| RV --> ST
  R -->|merge| PC --> ST
  P -.->|exit 5| IN
  GT --> R
  RO --> V --> ST
```

## 2. フェーズ対応
| Phase | 層 | 内容 | 実体 |
|---|---|---|---|
| 0 受付・構造化 | AI | Issue（フォーム／RegWatch／鮮度点検）を読み、意図・範囲・SUT を構造化 | `intake.yml` → `agent/launch.py issue` → Steward（`agent/steward.md`） |
| 1 影響分析・起草 | AI | 承認済み空間の内外判定、重複・統合検出（GitHub MCP 検索＋library）、request.yaml・rationale.md・DSL（新ファミリーは functional.md・manifest も）の起草 | Steward |
| 2 決定的検証 | 機械 | classify → run（L0–L6、SUT、回帰、カバレッジ、エビデンス、report） | `src/` |
| 3 AI 監査・自己修正 | AI＋機械 | exit 1 は DSL の制約・パラメータ調整だけで修正（上限は `gates.yaml`）。esmini_mcp で再シミュレーション・KPI・反実仮想・俯瞰図を調べる。L5 は俯瞰図を Responses API で構造化監査し、L3 と食い違えば exit 4 | Steward、`src/gates/l5_visual.py` |
| 4 人間承認 | 人間 | PR の `gate` チェック、CODEOWNERS（論理空間・テストケース・安全ケースは安全部門）、1 承認、古い承認の破棄 | `.github/CODEOWNERS`、`scripts/setup_repo.sh` |
| 5 マージ後 | 機械＋AI | カバレッジスナップショットの再確認、配布物（全 concrete × 登録アダプタ＋manifest）の Release、同じセッションでのクローズ処理 | `pr-closed.yml`、`agent/launch.py merged` |
| 常時 | AI | 規制監視（週次）、鮮度点検（日次） | `agent/agents.yaml` の automations |

終了コード: 0 ok / 1 ゲート棄却（AI が自己修正）/ 2 ポリシー違反（needs_human）/ 3 入力エラー（試行に数えない）/
4 L3・L5 不一致（人間へ）/ 5 credential_stale（publish のみ）。

## 3. Day-0 検証済みの事実（2026-12-31）
- OpenAI-hosted `large` コンテナ＋ network `enabled` が動く。
- `mcp==2.4.1`（`MCPServer`）の stdio MCP が動き、`transport.env_vars` で vault のプレースホルダが MCP プロセスに渡る。
- サンドボックスから `SF_OPENAI_KEY` プレースホルダ経由で Responses API（`detail:"original"`）が使える。
- GitHub remote MCP（`https://api.githubcopilot.com/mcp/`）が GitHub App のインストールトークンを受け付ける。
- `sessions.list(metadata={"request_id": …})` でセッションを見つけられる。
- **環境変数型の資格情報はサンドボックス作成時にスナップショットされ、ローテーションは生きているサンドボックスに届かない。
  static_bearer の MCP 資格情報はライブでローテーションされる。**

## 4. 資格情報の設計と限界
| 資格情報 | 型 | 使う場所 | ローテーション |
|---|---|---|---|
| `github-mcp` | `static_bearer`（`mcp_server_url` に束縛） | Steward／RegWatch の GitHub MCP（Issue/PR の読み取り、コメント、ラベル、起票・クローズ） | 30 分ごと、ライブで反映 |
| `GITHUB_TOKEN` | `environment_variable`（allowed_hosts `api.github.com`） | サンドボックス内の `python -m src publish`（Git Data API） | 30 分ごと、**新しいサンドボックスにだけ**反映 |
| `SF_OPENAI_KEY` | `environment_variable`（allowed_hosts `api.openai.com`） | esmini_mcp 内の L5（Responses API） | なし |

- 元のトークンは GitHub App のインストールトークン（有効 1 時間）。`rotate-credentials.yml` が 30 分ごとに発行し、
  `agent/deploy.py rotate` で vault の 2 つの資格情報（`GITHUB_TOKEN` と `github-mcp`）を同じ値に更新します。
- 長く生きるセッション（レビュー往復）では `GITHUB_TOKEN` が古くなります。そこで publish は最初に
  `GET /installation/repositories` でトークンを確かめ、401 なら**何も書かずに** exit 5（credential_stale）で終わります。
  変更一式は `/workspace/outputs/REQ-n/`（`changed_files.txt` 付き）にあり、Actions 上の `agent/launch.py` が
  その artifact を取得 → `python -m src verify REQ-n` → 新しい App トークンで `python -m src publish REQ-n`（ランナーフォールバック）。
- automation が起動するセッションは毎回新しいサンドボックスなので、トークンは高々約 30 分前のものです。
- 限界:
  - GitHub の cron は遅延することがあり、30 分間隔は保証されません。遅延が 30 分を超えると MCP の書き込みも一時的に 401 になり得ます。
  - プレースホルダは HTTPS ヘッダでしか置換されないため、サンドボックス内で署名などの計算には使えません。
  - GitHub MCP の `issue_write` はメソッド単位で制限できないため、「起票だけ」「ラベルだけ」は指示書と App の権限
    （Issues: write、Pull requests: write、Contents: write、Workflows なし）で担保しています。
  - RegWatch と Steward は同じ vault を使います（RegWatch は sandbox がないため環境変数型は使われません）。

## 5. セキュリティ統制
- **判定器の固定**: `gate.yml` は base ブランチの `src/`・`scripts/` で head のデータを検証します。App に `workflows`
  権限がないので、ファクトリーはワークフローを変更できません。
- **書き込み経路は 1 本**: PR・ラベル・Issue コメントは決定的な `src/publish/github.py` だけが作ります（blobs → tree →
  commit → ref → PR、バイナリ安全）。コミット対象は `evidence/requests/REQ-n/**`、`library/<family>/**`、`coverage/**`、
  `evidence/index.jsonl` の base との差分だけです。
- **artifact の許可リスト**: ランナーフォールバックは上記パス以外の artifact を拒否し、publish 前に必ず `verify` します。
- **CODEOWNERS とルールセット**: PR 必須、1 承認、コードオーナーレビュー、push で古い承認を破棄、必須チェック `gate`
  （GitHub Actions, integration 15368）、バイパスなし。安全部門（デモでは @riita10069 が @a-sha/safety の代役）が
  `profile/`、論理シナリオ、manifest、テストケース、`safety_case/`、`src/`、`agent/`、`sut/`、`.github/` を所有します。
- **ポリシー検査**: 範囲の縮小、主 cover の変更、試行上限、gates.yaml／テストケースの変更はファクトリーが exit 2 にします。
- **仮名化**: Agents API に送る Issue・レビュー本文は `agent/launch.py` の `PSEUDONYMS` で SUT・製品名を置換します。
- **予算**: セッションごとに `spend_control.limit`（`agent/agents.yaml`）。
- **冪等性**: セッションは `metadata.request_id = "<repo>#issue-<n>"` で全ページ検索して再利用。Actions は
  `concurrency` で同じ依頼を直列化。`deploy.py` は名前・メタデータで照合して更新します。

## 6. 決定性の保証
- LLM は XML・concrete を書きません。`concrete/*.osc`、`maps/*.xodr`、`coverage/*`、`evidence/**`（`request.yaml`
  と `rationale.md` を除く）は `src` が生成し、CI がバイト列とハッシュを再生成して比較します。
- シードは `int(sha256(f"{family}:{request_id}:{salt}")[:12], 16)`。ハッシュ対象に時刻を入れず、キーとリストはソートします。
- 日付は `evidence/index.jsonl` の `recorded_at` だけ（内容ハッシュからは除外、チェーンハッシュには含む）。
- XSD は `scripts/bootstrap.sh` が sha256 固定で取得、esmini は v3.13.0 固定。
- L5（AI 監査）は判定を上書きしません。L3 の決定的判定との一致を確認するだけで、不一致は人間へ（exit 4）。

## 7. 拡張経路（CarMaker / CARLA / Foretify / Applied）
デモの実装は **esmini だけ**です。他のツールは実装もスタブもありません。拡張は 2 つの差し込み口で行います。

1. **アダプタレジストリ**（`src/adapters/base.py: ADAPTERS`）: 共通 IR（`ir/1`）から各ツールの入力を作る `Adapter`
   （`name`、`osc_version`、`emit(ir) -> bytes`、`xsd()`）を登録します。例:
   - CarMaker: OpenSCENARIO XML（v14 で 1.2 まで確認済み）
   - CARLA: ScenarioRunner の OpenSCENARIO XML 1.x
   - Foretify: OpenSCENARIO DSL
   - Applied（Validation Toolset / Object Sim）: OpenSCENARIO XML と DSL
   登録すれば `python -m src dist build` が全 concrete × 全アダプタの出力を配布物に含めます。
2. **MCP クライアント**（`src/mcp_clients/: CLIENTS`、抽象 `SimulatorClient`）: ゲートはシミュレータを直接呼ばず、
   `run_scenario`／`run_counterfactual`／`extract_kpis`／`render_birdseye` を持つクライアント越しに呼びます。
   ベンダーの MCP サーバ（例: Foretellix MCP Bridge、CARLA 1.0 の CARLA MCP サーバ、CarMaker MCP）を、
   汎用 stdio／HTTP MCP クライアントの上で `SimulatorClient` として包めば、同じゲート・同じエビデンスで判定できます
   （「MCP があるので繋げられる」）。CARLA MCP は CARLA 1.0 リリース（2026-11-17）で公開済み。Foretellix・CarMaker の
   MCP の仕様は【未検証】です。
   GPU やライセンスが必要なツールは OpenAI-hosted sandbox では動かないため、self-hosted 環境か各ベンダーのクラウドで動かします。
