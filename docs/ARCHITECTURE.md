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
  `agent/deploy.py rotate` で全 vault のローテーション対象（Steward の `GITHUB_TOKEN` と `github-mcp`、RegWatch の `github-mcp`）を同じ値に更新します。
  GitHub の定期実行は遅延・間引きされる（実測: 12-31 の 16 時間で 3 回）ため、`intake`・`review`・`pr-closed` もターンを送る直前に
  同じ `rotate` を実行します。`actions/create-github-app-token` は既定でジョブの終わりにトークンを失効させるため、vault に入れる
  トークンを発行するこれらのワークフローと `deploy-agents.yml` は `skip-token-revoke: true` にしています（§8）。
- 長く生きるセッション（レビュー往復）では `GITHUB_TOKEN` が古くなります。そこで publish は最初に
  `GET /installation/repositories` でトークンを確かめ、401 なら**何も書かずに** exit 5（credential_stale）で終わります。
  変更一式は `/workspace/outputs/REQ-n/`（`changed_files.txt` 付き）にあり、Actions 上の `agent/launch.py` が
  その artifact を取得 → `python -m src verify REQ-n` → 新しい App トークンで `python -m src publish REQ-n`（ランナーフォールバック）。
- Actions 起点のターンは直前に更新したトークンを使います。automation が起動するセッションは毎回新しいサンドボックスで、
  トークンは最後の `rotate` 時点のものです。
- 限界:
  - GitHub の cron は遅延・間引きされ、30 分間隔は保証されません。automation 起点のセッション（RegWatch、鮮度点検）は
    最後の `rotate` から 1 時間を超えると MCP の書き込みが 401 になり得ます（Actions 起点のターンは直前に更新するため影響なし）。
  - プレースホルダは HTTPS ヘッダでしか置換されないため、サンドボックス内で署名などの計算には使えません。
  - GitHub MCP の `issue_write` はメソッド単位で制限できないため、「起票だけ」「ラベルだけ」は指示書と App の権限
    （Issues: write、Pull requests: write、Contents: write、Workflows なし）で担保しています。
  - vault はエージェントごとに分けます。環境変数型の資格情報はサンドボックスのあるセッションでしか受け付けられないため、
    サンドボックスのない RegWatch の vault には GitHub MCP のトークンだけを入れます（課題 7）。

## 5. セキュリティ統制
- **判定器の固定**: `gate.yml` は base と head を別々に checkout し、`PYTHONPATH=base` で `python -P -m src verify --all-changed`
  を実行します。`-P` で作業ディレクトリ（head）を `sys.path` から外し、実行前に `src` の読み込み元が base であることを
  アサートします。固定したスキーマは symlink ではなくコピーで head に渡します（記録のパスをリポジトリ相対に保つため）。
  App に `workflows` 権限がないので、ファクトリーはワークフローを変更できません。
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
- **冪等性**: セッションは `metadata.request_id = "<repo>#issue-<n>"` で全ページ検索して再利用（`failed` で終わった
  セッションはターンを受けられないので除外）。実行中のターンがあれば終わるまで待ち、`budget_reached` のセッションには
  送らずに、マージのクローズ処理を決定的に行うか needs-human に回します。Actions は `concurrency` で同じ依頼を直列化。
  `deploy.py` は名前・メタデータで照合して更新します。

## 6. 決定性の保証
- LLM は XML・concrete を書きません。`concrete/*.osc`、`maps/*.xodr`、`coverage/*`、`evidence/**`（`request.yaml`
  と `rationale.md` を除く）は `src` が生成し、CI がバイト列とハッシュを再生成して比較します。
- シードは `int(sha256(f"{family}:{request_id}:{salt}")[:12], 16)`。ハッシュ対象に時刻を入れず、キーとリストはソートします。
- 日付は `evidence/index.jsonl` の `recorded_at` だけ（内容ハッシュからは除外、チェーンハッシュには含む）。
- XSD は `scripts/bootstrap.sh` が sha256 固定で取得、esmini は v3.13.0 固定。
- L5（AI 監査）は判定を上書きしません。L3 の決定的判定との一致を確認するだけで、不一致は人間へ（exit 4）。

## 7. 拡張経路（CarMaker / CARLA / Foretify / Applied）
デモの実装は **esmini だけ**です。CarMaker・Foretify・Applied は商用のためデモの対象外で、提案書では A社が現在使っている
ツールとして扱います。他のツールは実装もスタブもありません。拡張は 2 つの差し込み口で行います。

1. **アダプタレジストリ**（`src/adapters/base.py: ADAPTERS`）: 共通 IR（`ir/1`）から各ツールの入力を作る `Adapter`
   （`name`、`osc_version`、`emit(ir) -> bytes`、`xsd()`）を登録します。実装済みは `xosc_esmini`（OpenSCENARIO XML 1.3 ＋
   `ValueConstraintGroup`）だけです。拡張の例:
   - CarMaker: OpenSCENARIO XML 1.2 の部分集合（CarMaker 14 は 1.2 まで）
   - CARLA: OpenSCENARIO XML 1.0 の部分集合（ScenarioRunner）
   - Foretify / Applied: OpenSCENARIO DSL（ヘッダを各ツールの版に書き換え。DSL 2.2 の名前空間対応は【未検証】）
   登録すれば `python -m src dist build` が全 concrete × 全アダプタの出力を配布物に含めます。
2. **MCP クライアント**（`src/mcp_clients/: CLIENTS`、抽象 `SimulatorClient`）: ゲートはシミュレータを直接呼ばず、
   `run_scenario`／`run_counterfactual`／`extract_kpis`／`render_birdseye_png` を持つクライアント越しに呼びます。
   ベンダーの MCP サーバ（例: CARLA 1.0 の CARLA MCP サーバ、Foretellix、CarMaker）を、
   汎用 stdio／HTTP MCP クライアントの上で `SimulatorClient` として包めば、同じゲート・同じエビデンスで判定できます
   （「MCP があるので繋げられる」）。CARLA MCP は CARLA 1.0 リリース（2026-11-17）で公開済み。Foretellix・CarMaker の
   MCP の仕様は【未検証】です。
   GPU やライセンスが必要なツールは OpenAI-hosted sandbox では動かないため、self-hosted 環境か各ベンダーのクラウドで動かします。

## 8. GitHub 上の E2E（2026-12-31）
- Issue #7（合成の AI エンジニアの文面＋評価ログ CSV）→ intake → Steward セッション（sandbox `large`）が 298.8 秒で
  PR #8 を作成（作成者 `app/scenario-factory-agent`、ラベル `out-of-range`・`needs-safety-approval`、承認まで BLOCKED）。
  - 試行 1: exit 1（L1 の F1 が 6 件中 5 件を棄却）。
  - 試行 2: Agent が幾何の制約（車線 3.5 m、車幅 2.0 m、区画線幅 0.15 m、侵入深さ 0.3 m から係数 0.383751）を追加して exit 0。
    FAIL v3.3 0 → v3.4 2（cc_driver）。
  - L5: 2 件が L3 と一致、consistent（信頼度 0.99）。終了済みの REQ-1・REQ-3 を `duplicates_of` に記録。
  - `gate` は Linux で 32 秒で合格。
  - 差し戻し: 安全担当が直書きの係数 0.383751 に Request changes → `review.yml` → 同じセッション（再開）が 222.8 秒で、
    名前付きの導出パラメータ（`target_width`、`mark_width`、`intrusion_depth`、`f1_span`、`intrusion_delay`）と asin の
    9 次テイラー下界（誤差の上界を rationale.md に記載）で制約を書き直し、試行 3 で exit 0 → `gate` 38 秒 → 承認 → マージ。
  - `pr-closed.yml`: スナップショット照合 OK、配布物、Release `scenarios-REQ-7`。クローズ処理のターンは費用上限
    （300 セント、`budget_reached`）で失敗し、修正後のランナーが Issue #7 を閉じた（課題 6）。
- Issue #9（V&V: 40–60 m × 100–120 km/h のセルを埋める）→ intake → 新しいセッションが 171.9 秒・試行 1 回で exit 0
  （`in_range`、`duplicates_of: [REQ-5]`）→ PR #10（`in-range`）→ `gate` 30 秒 → シナリオ担当が承認 → マージ →
  Release `scenarios-REQ-9` → 同じセッションで Agent がクローズ処理（セル 1 → 3 件、目標到達セル 7/8 → 8/8、
  重み付きカバレッジ 94.8% → 100.0%、REGRESSION_SUSPECTED、FAIL v3.3 0 → v3.4 1 件）を書き、Issue を閉じた。
- pytest は 147 件。単体試験はベースラインの論理空間を固定したフィクスチャを使い、承認済みのライブラリ変更で壊れない。
- 実機で見つかり、修正した課題:

| # | 症状 | 対策 |
|---|---|---|
| 1 | `actions/create-github-app-token` がジョブ終了時にトークンを失効させ、vault のトークンが無効になった | deploy / rotate で `skip-token-revoke: true` |
| 2 | `PYTHONPATH=base` でも gate が head の `src` を import していた（判定器を PR が変えられる） | `python -P` ＋読み込み元のアサーション（セキュリティ修正） |
| 3 | symlink した `.cache` のせいで L0 の記録のパスが絶対パスになった | スキーマをコピー |
| 4 | `large` の sandbox に libGL がなく esmini が起動しない（F11） | `packages.system: [libgl1]`、`bootstrap.sh` が `ldd` で不足を検出して即失敗 |
| 5 | `failed` のセッションにターンを送ろうとした | セッション解決時に `failed` を除外 |
| 6 | REQ-7 のマージ後のクローズ処理が、セッションの費用上限（300 セント、`budget_reached`）で失敗した | `launch.py` が実行中のターンの終了を待ち、`budget_reached` ならマージのクローズ処理を決定的に行う（コメント＋Issue クローズ）か needs-human に回す。`spend_limit` を 800 セントに |
| 7 | RegWatch（サンドボックスなし）のセッション作成が 400（`environment_variable` 資格情報は openai_hosted のセッション専用） | エージェントごとに vault を分割（RegWatch は GitHub MCP のトークンのみ）。rotate は全 vault を更新。手動スモークで web_search＋Issue 検索まで確認 |
