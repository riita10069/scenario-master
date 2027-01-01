# Scenario Factory アーキテクチャ

A社向けのシナリオ V&V ファクトリーです。正本（source of truth）は ASAM OpenSCENARIO DSL 2.2
（A社プロファイル v0、`profile/PROFILE.md`）で、OpenAI Agents API と GitHub だけで自律的に動きます。

## 1. AI–機械–人間のサンドイッチ（v2）
役割を 4 つに分け、間は必ずファイルと終了コードでつなぎます。v2（2027-01-01）で、ファミリー固有の判定を機械から AI に移しました。

| 担い手 | やること | やらないこと |
|---|---|---|
| AI（Steward） | 依頼の構造化、影響分析、DSL・request.yaml・rationale.md の起草。**esmini を走らせて鳥瞰図・KPI・軌跡を見て、試験として意味があるか（`validity.yaml`）と SUT の合否・回帰（`verdict.yaml`）を判断**。足りなければ DSL を直す | XML・concrete・カバレッジ・証拠を書く。SUT の結果を見た後に有効性を変える |
| AI（独立審査） | Agents API outcome の評価モデルが、会話を見ずに証拠ファイルだけで Steward の判断を審査（pass / needs_revision） | 判定ファイルを書く |
| 機械（`python -m src`） | **ファミリーによらない汎用部だけ**: L0 構文、L1 空間（地図への配置・到達可能性・重複）、具体化、L2 XML＋XSD、esmini 実行、L3 シミュレーションの健全性、L4 ライブラリ整合（パラメータごとの出所を含む）、カバレッジ、証拠、PR 作成、レビュー動画 | 意味や合否の判断 |
| 人間 | 鳥瞰図と esmini の実行動画を見て PR を承認・却下、needs_human の判断 | 生成物の手編集 |

GitHub の権限（CODEOWNERS、ルールセット、App の権限）が人間の承認を強制します。LLM は XML を一切書きません。
v1（2026-12-31）では、割り込みの意図（L3）・反事実（L4）・画像監査（L5）・R157 の期待クラス・SUT の合否と回帰をコードで
判定していましたが、ファミリーごとに専門知識をコードに書く必要がありスケールしないため、v2 で AI の判断に置き換えました。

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
    C[run / evaluate / finalize<br/>L0–L4・esmini・証拠]
    MCP[esmini_mcp<br/>stdio MCP]
    P[publish<br/>Git Data API]
  end
  I --> IN --> ST
  RW -->|Issue 起票| I
  FR -->|Issue 起票| I
  ST -->|DSL / request.yaml / validity / verdict| C
  C --> MCP
  ST -->|実行・画像・軌跡| MCP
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
| 1 影響分析・起草 | AI | 承認済み空間の内外判定、重複・統合検出（GitHub MCP 検索＋library）、request.yaml・rationale.md・DSL の起草 | Steward |
| 2 生成と実行 | 機械 | `run`: 具体化 → L0–L3 → 受動の自車と基準ドライバーを esmini で実行 → 鳥瞰図 → `facts.json` | `src/` |
| 3 試験の意味の判断 | AI | 鳥瞰図・KPI・`sample_trajectory`・反事実で各具体シナリオを判断し `validity.yaml`。`evaluate` が意味のある具体シナリオだけ SUT で実行（ここで validity を凍結）。足りなければ DSL に実現可能性の制約を足して run から（最大 3 回） | Steward、esmini_mcp |
| 4 合否と回帰の判断 | AI＋機械 | SUT の鳥瞰図・KPI を見て `verdict.yaml` → `finalize`（L4、ライブラリ、カバレッジ、証拠）→ `videos`（esmini のビューアを録画）→ `publish` | Steward、`src/` |
| 5 独立審査 | AI | outcome の評価モデルが証拠だけで審査。needs_revision なら Steward が直す（最大 2 回の評価）。結果を PR にコメントし `ai-review:*` ラベル | `agent/launch.py` |
| 6 人間承認 | 人間 | PR の `gate`（base の src で head のデータを再実行）、CODEOWNERS、1 承認、古い承認の破棄 | `.github/CODEOWNERS`、`scripts/setup_repo.sh` |
| 7 マージ後 | 機械＋AI | カバレッジスナップショットの再確認、配布物の Release、同じセッションでのクローズ処理 | `pr-closed.yml`、`agent/launch.py merged` |
| 常時 | AI | 規制監視（週次）、鮮度点検（日次） | `agent/agents.yaml` の automations |

終了コード: 0 ok / 1 汎用ゲート不合格・意味のある具体シナリオが不足（AI が DSL を修正）/ 2 ポリシー違反（needs_human）/
3 入力エラー（AI ファイルの不足を含む。試行に数えない）/ 4 AI が人の判断を求めた / 5 credential_stale（publish のみ）。

## 3. Day-0 検証済みの事実（2026-12-31）
- OpenAI-hosted `large` コンテナ＋ network `enabled` が動く。
- `mcp==2.4.1`（`MCPServer`）の stdio MCP が動き、`transport.env_vars` で vault のプレースホルダが MCP プロセスに渡る。
- （v1 で L5 に使った）サンドボックスから vault のプレースホルダ経由で Responses API が呼べる。v2 は L5 を廃止し、この資格情報も外した。
- GitHub remote MCP（`https://api.githubcopilot.com/mcp/`）が GitHub App のインストールトークンを受け付ける。
- `sessions.list(metadata={"request_id": …})` でセッションを見つけられる。
- **環境変数型の資格情報はサンドボックス作成時にスナップショットされ、ローテーションは生きているサンドボックスに届かない。
  static_bearer の MCP 資格情報はライブでローテーションされる。**
- （2027-01-01）Steward も outcome の評価モデルもサンドボックス内の PNG を画像として見られる（`view_image`）。outcome は
  needs_revision のとき自動で修正ターンを起こし、`max_iterations` で打ち切られる（2 で 1 回の修正）。
- （2027-01-01）ホスト型サンドボックスで esmini のビューア（xvfb＋mesa のソフトウェア描画）を録画できる（230 フレーム）。

## 4. 資格情報の設計と限界
| 資格情報 | 型 | 使う場所 | ローテーション |
|---|---|---|---|
| `github-mcp` | `static_bearer`（`mcp_server_url` に束縛） | Steward／RegWatch の GitHub MCP（Issue/PR の読み取り、コメント、ラベル、起票・クローズ） | 30 分ごと、ライブで反映 |
| `GITHUB_TOKEN` | `environment_variable`（allowed_hosts `api.github.com`） | サンドボックス内の `python -m src publish`（Git Data API） | 30 分ごと、**新しいサンドボックスにだけ**反映 |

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
- **範囲の出所**: 範囲を持つ独立パラメータはすべて `manifest.yaml` の `provenance` のどれかの項目（`parameters`）に載っていること
  （L4）。範囲を変える依頼は、承認済みの版にない出所の項目（条項、または Issue と評価ログ）を足さないと exit 3
  （classify・run・gate の verify）。条項と範囲の値が合っているかは人と独立審査が確かめます（`profile/PROFILE.md` §14）。
- **判断の後出し防止**: `evaluate` が `validity.yaml` の sha256 を `sut_facts.json` に記録し、`finalize` は一致しなければ拒否します。
  SUT の結果を見た後で、都合の悪い試験を「意味なし」に変えることはできません。
- **仮名化**: Agents API に送る Issue・レビュー本文は `agent/launch.py` の `PSEUDONYMS` で SUT・製品名を置換します。
- **予算**: セッションごとに `spend_control.limit`（`agent/agents.yaml`）。
- **冪等性**: セッションは `metadata.request_id = "<repo>#issue-<n>"` で全ページ検索して再利用（`failed` で終わった
  セッションはターンを受けられないので除外）。実行中のターンがあれば終わるまで待ち、`budget_reached` のセッションには
  送らずに、マージのクローズ処理を決定的に行うか needs-human に回します。Actions は `concurrency` で同じ依頼を直列化。
  `deploy.py` は名前・メタデータで照合して更新します。

## 6. 決定性の保証
- LLM は XML・concrete を書きません。`concrete/*.osc`、`maps/*.xodr`、`coverage/*`、`evidence/**`（AI が書く
  `request.yaml`・`rationale.md`・`validity.yaml`・`verdict.yaml` と、レビュー用の `video/` を除く）は `src` が生成し、
  CI がバイト列とハッシュを再生成して比較します（`verify` は機械の全段階を、コミット済みの AI ファイルで再実行）。
- シードは `int(sha256(f"{family}:{request_id}:{salt}")[:12], 16)`。ハッシュ対象に時刻を入れず、キーとリストはソートします。
- 日付は `evidence/index.jsonl` の `recorded_at` だけ（内容ハッシュからは除外、チェーンハッシュには含む）。
- XSD は `scripts/bootstrap.sh` が sha256 固定で取得、esmini は v3.13.0 固定。
- AI の判断は再現しません（LLM）。再現するのは判断の材料（facts・KPI・鳥瞰図）と判断後の計算で、判断そのものは
  manifest の inputs にハッシュで記録し、改変を検出します。レビュー動画は GPU 描画のため証拠に含めません。
- 接触判定は向き付きの箱（分離軸定理）で行い、esmini 自身の衝突ログと一致します（v1 の軸平行の判定は車線変更中の接触を
  見落とし、独立審査が REQ-17 で矛盾として指摘した）。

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
   `run_scenario`／`run_counterfactual`／`extract_kpis`／`render_birdseye_png`／`record_video` を持つクライアント越しに呼びます。
   ベンダーの MCP サーバ（例: CARLA 1.0 の CARLA MCP サーバ、Foretellix、CarMaker）を、
   汎用 stdio／HTTP MCP クライアントの上で `SimulatorClient` として包めば、同じゲート・同じエビデンスで判定できます
   （「MCP があるので繋げられる」）。CARLA MCP は CARLA 1.0 リリース（2026-11-17）で公開済み。Foretellix・CarMaker の
   MCP の仕様は【未検証】です。
   GPU やライセンスが必要なツールは OpenAI-hosted sandbox では動かないため、self-hosted 環境か各ベンダーのクラウドで動かします。

## 8. GitHub 上の E2E
v1（2026-12-31、判定をコードで書いた版）の記録です。v2 の記録は README の「実行結果」を参照してください。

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
