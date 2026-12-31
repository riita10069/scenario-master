# A社 安全論証（Safety Case）が網羅すべき「ケース」カタログ

> 作成: 2026-12-30 ／ 位置づけ: `scenario_factory_proposal.md` の付属資料 ／ 対象: A社（架空の国内 OEM）の量産 L2+、次世代 L3（ALKS 型）、2028 年頃の E2E 学習型運転モデル。重点 ODD は日本の自動車専用道路（左側通行）。一般道は後の拡張。
> 依拠資料: JAMA Ver4.0／SAKURA／ISO 34502、UNECE NATM／R185／R157／R171（R79・R152・R131）、PEGASUS／VVM／SET Level／Safety Pool／ISO 34503・34504・21448／ASAM、UL 4600／Waymo／Aurora／ISO 5083・8800・26262／R156／英国・NHTSA・国交省と国内法令。各行の出典欄には、研究ノートが記録した**一次資料の条項**を書く。

---

## 0. 目的・範囲・読み方

### 0.1 目的

A社の safety case が「何について論証しなければならないか（論点）」と「どのシナリオ空間を覆わなければならないか（ケース）」を、参照枠組みの条項に結び付けて一覧にする。Scenario Factory（提案書 §5）が担う範囲と、担えない範囲（シナリオ以外の論点）を分けて示す。

### 0.2 製品 × 規制ルート × ODD

| ID | 製品 | 規制ルート | 拘束条項の要点 | ODD の要点 | 出典 |
|---|---|---|---|---|---|
| P-01 | 量産 L2+ ADAS（DCAS） | UN R171 01 series。02 series は 2026-06-24 採択で、01 との条文差分は【未確認】 | 機能分類（§9.1.1: Positioning in the lane / Driver-initiated LC / Driver-confirmed LC / Other manoeuvres / System-initiated LC）。system-initiated manoeuvre は「Highway（slip road を含む）に限る。HOR 保留中は不可」（§5.3.7.2.4.10）。HOR 保留は Highway かつ 130 km/h 以下（§5.5.4.2.6.5）。AEBS と LDPS または LDWS の装備、および R79/R130/R131/R152 との同等性能（§5.1.5、Annex 4 Table A4/1） | Highway の定義:「a type of road where pedestrians and cyclists are prohibited and which, by design, is equipped with a physical separation that divides the traffic moving in opposite directions」（R171-01 §2.27） | R171-01 §2.27, §5.1.5, §5.3.7.2.4.10, §5.5.4.2.6.5, §9.1.1；提案書 §2.1 |
| P-02 | 次世代 L3（ALKS 型）ルート A | UN R157 01 series | 最高 130 km/h。60 km/h 超は MRM 中の車線変更ができることが条件（§5.2.3.1）。通常 LC は脚注 3「only permitted for a vehicle of Category M1 or N1」（後続 Supplement での扱いは【未確認】）。safety case は Annex 4（§3.4.4 の (i)–(viii)、全体目標およびシナリオ別目標、§3.5 SMS） | 「roads where pedestrians and cyclists are prohibited and which, by design, are equipped with a physical separation」 | R157-01 §2.1, §5.2.3.1, §5.2.6.5.1 脚注3, §6.2.3(g), Annex 4 |
| P-03 | 次世代 L3 ルート B | UN R185 の ADSF-1（fallback user を要する機能、§2.6.1） | 本文 §5–§8 と Annex 1–9。OJ L 2026/2601 は「Date of entry into force: XX January 2027 (TBC)」。国内は保安基準の改正が R8 年 12 月予定、新型車 R9 年 1 月、継続生産車 R10 年 9 月から適用。経過期間中、組織要件は「協定規則第185号と概念上同等な要件を適用」 | §7.3.1.3 の (a) 地理 (b) 道路特性 (c) 環境 (d) 動的要素 | R185 §2.6.1, §1.2；R185-OJ；MLIT-R185 |
| P-04 | E2E 学習型運転モデル（2028 年頃） | 提案書は L2++ として R171 の対象とする。ADS として認可する場合は R185 | R185 Introduction ¶6:「written with the expectation that ADS software does not include the use of online in-vehicle learning that self modifies system behaviour」。JAMA Ver4.0 には学習型の計画・制御の記述がない（JAMA4 表28〜30 の「学習データに含まれず」だけ） | P-01 または P-03 に従う | R185 ¶6；JAMA4 表28〜30；提案書 §1 |
| P-05 | 国内の受け皿（全製品） | 道路運送車両法・保安基準・道路交通法 | 自動運行装置の定義（車両法 第41条第2項）、保安基準 第48条（告示の (1)–(5) と作動状態記録装置）、プログラム改変の許可（車両法 第99条の3）、L4 の許可（道交法 第75条の12・13・16） | 「走行環境条件」として国交大臣が付与 | 車両法；保安基準；道交法；MLIT 報道発表 R2.3.31 |

**L3 のルート選択で論点が変わる箇所**（A社はどちらかを選ぶ）

| 論点 | R157 ルート（P-02） | R185 ルート（P-03） | 出典 |
|---|---|---|---|
| R185 の適用 | ALKS として承認された機能には適用しない。ただし同じ車両に ADS を統合するなら §7.3.2.17 の safety concept が必要 | 全面適用 | R185 §1.2, §7.3.2.17 |
| safety case の形式 | Annex 4 の文書化三部構成（申請書・formal documentation package・機密資料。生産終了から 10 年保持） | §7.3.3 CAE（各 claim に argument、各 argument に evidence、一意ラベル）＋ §7.3.4 独立レビュー | R157-01 Annex 4 §3.1.1；R185 §7.3.3, §7.3.4 |
| 不合理なリスクがないことの立証 | (a) overall validation target（手動運転車よりリスクを増やさない）**および** (b) scenario specific approach（安全上重要なシナリオごと）。01 series の原文は "(a) …; and (b) …; and" | §8.3.1.3 完全性 (a)–(g)、§8.3.1.4 堅牢性 (a)–(h)。手動運転車との比較分析を行った場合はそれと導出指標を safety concept に含める（§7.3.2.16(a)(iii)–(iv)、"Any analysis"） | R157-01 Annex 4 §3.4.4；R185 §8.3.1 |
| シナリオ導出 | Annex 5 の試験 4.1–4.8、§5.3 の追加シナリオ、Annex 6 公道 | §7.3.2.12–.14、Annex 7（nominal / critical / failure、data・knowledge・stochastic） | R157-01 Annex 5, 6；R185 §7.3.2.13 |
| 市場投入後 | Annex 4 §3.5.4（現場監視の閉ループ、critical incident の報告） | §7.1.8 ISMR、§7.4 報告（初期通報・30 日以内の短期報告・年 1 回以上の定期報告）、Annex 3 の 16 事象 | R157-01 Annex 4 §3.5.4；R185 §7.4, Annex 3 |
| 運転者 | DARS（§6.1）、TD（§5.4）、MRM（§5.5） | fallback user の availability（§6.2.2.1.6:「(i) The user is at least awake, and (ii) Correctly seated」）と engagement（§6.2.2.3.8.1） | R157-01 §5.4–§6；R185 §6.2.2 |

### 0.3 凡例

| 記号 | 意味 |
|---|---|
| 無印 | 【事実】。出典欄の一次資料（研究ノートが原文・条項として記録したもの）に書かれている |
| 【推定】 | 本書の導出。行内に理由を書く。研究ノートの [推論] を引き継いだものも【推定】と書く |
| 【未確認】 | 一次資料の本文で確認できていない。研究ノートの【未確認】を引き継いだものを含む |
| ● / ○ / — | ● 明示的要求（shall、MANDATORY/REQUIRED、規範条項）／○ 推奨・ガイダンス・目次のみ／— 該当なし |
| 「」 | 一次資料の原文引用 |

**出典略号**（URL は §7.2）

| 略号 | 資料 | 略号 | 資料 |
|---|---|---|---|
| JAMA4 | JAMA 自動運転の安全性評価フレームワーク Ver4.0（2025-12） | JARI-2026 | 北島ほか「SAKURA Project の活動成果総括」JRJ20261202 |
| JARI-2024 | 中村「ISO 34502 における日本提案の概要」JRJ20240210 | SAKURA-DB | SAKURA シナリオ DB 頁 |
| NATM-MD | ECE/TRANS/WP.29/2021/61 NATM Master Document | NATM-GL | ECE/TRANS/WP.29/2023/44/Rev.1 NATM Guidelines |
| GL-2024 | ECE/TRANS/WP.29/2024/39 FRAV/VMAD 統合ガイドライン | R185 | ECE/TRANS/WP.29/2026/137（UN R185 ADS） |
| R157-01 | R157 01 series（ECE/TRANS/WP.29/2022/59/Rev.1、統合版 Rev.1） | R157-00 | R157 原文（ECE/TRANS/WP.29/2020/81） |
| R171-01 | R171 01 series（ECE/TRANS/WP.29/2025/7、OJ L 2025/1899） | R79 / R152 / R131 | 各 UN 規則（版は §7.2） |
| R156 | R156 SU/SUMS（ECE/TRANS/WP.29/2020/80） | PG-M / PG-SB / PG-SA / PG-SY | PEGASUS Method / Schlussbericht / Safety Argumentation / Symposium 2019 |
| 6LM | Scholtes et al. 6-Layer Model（IEEE Access 2021） | VVM-D08 / D09 / PP / SB | VVM Deliverable 08 / 09 / Position Paper / Schlussbericht |
| AUTO-CP | A.U.T.O. criticality_phenomena.owl（298 CP） | CSP | prostep ivip PSI 11 Part H Credible Simulation Process |
| SP | Safety Pool Scenario Database（サイト・FAQ・文書） | ISO34503 / OODD-B3 | ISO 34503:2023 プレビュー / ASAM OpenODD Annex B.3 YAML |
| ISO34504 | ISO 34504:2024 プレビュー | ISO21448 | ISO 21448:2022 プレビュー |
| NHTSA-SOTIF | DOT HS 812 879（2020） | OL | ASAM OpenLABEL 1.0.0 |
| UL4600 | ANSI/UL 4600 Ed.3（2023）。§6.3 以降は見出しのみ | K-L109 / K-SPI | Koopman 講義 L109 / Koopman・Kane SPI 定義 |
| W-CC / W-SM / W-CAT / W-SR | Waymo の 2023 safety case 論文 / 2020 方法論 / CAT 論文 / 2021 Safety Report | Aurora | Aurora Safety Case Framework 公開 GSN |
| ISO5083 / ISO8800 / ISO26262-2 | 各規格の公式要旨・サンプル（目次レベル） | UK-Act / UK-SoSP | AV Act 2024 s.2 / Statement of Safety Principles 協議 |
| AV-STEP / SGO | NHTSA AV STEP NPRM（撤回済み）/ SGO 2021-01 Third Amended と Data Dictionary | MLIT-GL | 国交省「自動運転車の安全技術ガイドライン」H30.9 |
| 車両法 / 保安基準 / 道交法 / 施行令 / 構造令 | 道路運送車両法 / 保安基準 / 道路交通法 / 同施行令 / 道路構造令 | MLIT-R185 | 車両安全対策検討会 安全-資料3-2（R8.11.4） |
| 提案書 | `scenario_factory_proposal.md`（本書の親文書） | | |

### 0.4 参照枠組みの関係

JAMA Ver4.0 は日本のシナリオ標準で、交通・認識・車両運動の 3 外乱（物理原則、JAMA4 §1.4.3 表1）と C&C ドライバーによる予見可能・防止可能の境界を与える。ISO 34502:2022 はその国際版で、3 分類を採用し、認識外乱と車両外乱の内容は同 Annex C・D に記載された（JARI-2024 §2.2）。高速道路の 24 機能シナリオは JAMA フレームワークの定義である（同 Fig. 3）。ISO 34502 本文に 24 シナリオがあるかは【未確認】。NATM（Master Document → Guidelines → GL-2024）は規制当局側の検証の枠組みで、NATM の 1 カタログ + 5 柱は、R185 では試験環境（§7.2）、safety case（§7.3）、市場投入後（§7.4）、SMS（§7.1）と当局評価（§8）の拘束要件に対応する【推定】sc_unece §1.2 の対応付け。PEGASUS／VVM は欧州の手法で、6 層モデル、論理シナリオ空間、クリティカリティ解析、criticality phenomena（CP）を与える（PG-M、VVM-D08）。UL 4600 と Waymo（と Aurora）は「どう論証するか」を与える。プロンプト要素、pitfall、ODD 除外の論証義務（UL4600 §2.2.2）、ハザード 3 分類、受入基準の 5 次元、Limitations と Counter-argument の列（W-CC §2.2–§4.2）である。本書の読み方は、§1 で claim の骨格を、§2 で論点を、§3 でシナリオ空間を、§4 で十分性の論証を、§5 で証拠と試験手段を、§6 で Scenario Factory への写像を見る。

---

## 1. 安全論証の構造

### 1.1 トップクレーム木

| ID | Claim | サブクレーム | 必要な証拠 | 出典 |
|---|---|---|---|---|
| G0 | A社の各機能は、その ODD において利用者と他の交通参加者に対し不合理なリスクがなく、少なくとも C&C ドライバーの水準にある | G1–G12 の積み上げで G0 になること（R185 §8.3.1.3(c)）。残留リスクの総和が「below the unreasonable risk threshold」。R157 ルートでは (a) 全体の validation target（手動運転車よりリスクを増やさない）**および** (b) 安全上重要なシナリオごとの立証の両方 | 製造者宣言（Information document 1.4.1）、claim–argument–evidence の要約（§7.3.3.3）、受入基準とその根拠。R157 ルートでは AP-06 と AP-07 の両方の証拠 | R185 §5.1, §5.2, §7.3.3.2(a), §8.3.1.4(a)；R157-01 Annex 4 §3.4.4(a)(b)；W-CC §2.1（AUR）；JAMA4 §1.2；MLIT-GL §3；UK-Act s.2(2) |
| G1 | Nominal: ODD 内で DDT 全体を安全に遂行する（Proficient） | §6.1.2.1–.11（衝突を起こさない、リスクに応じた運転、交通流を不当に乱さない、OEDR、緊急車両、交通規則、他者との安全な相互作用、safety-relevant object 回避、状態表示、乗客要求での停止、road safety agent の指示）。Aurora G1.2.3 のサブシステム性能（Perception / Online Maps / Motion planning / Localization / Vehicle Control / System notifications / System timing） | nominal シナリオの試験結果（§3.2 の nominal 行、NATM S.1.x / S.2.1.x / S.3.x）、公道試験（R157 Annex 6） | R185 §6.1.1–§6.1.2；Aurora G1；W-SM 行動層の 3 能力 |
| G2 | Critical: 防止可能な事象は回避し、防止不能な事象は被害を軽減する | (a) JAMA 象限 A（予見可能・防止可能）はすべて回避。(b) 象限 B は被害低減。(c) 衝突後は MRC または停止（§6.1.3.3）。(d) 防止不能だが予見可能なシナリオも選定する（§7.3.2.14(b)） | §3.2 の交通外乱の期待値クラス付き結果、C&C／FSM／NIEON との比較、unavoidable collision シナリオの仮想試験（§8.3.2.4.2.3） | R185 §6.1.3, §7.3.2.14(b)；JAMA4 §1.2 図1, §1.3；R157-01 §5.2.5, Annex 3；W-CAT |
| G3 | Failure: 合理的に予見可能な故障の下でも許容できる（Fail-safe） | 故障の検知（§6.1.4.2）、fallback 応答と起動禁止または性能の適応（§6.1.4.3）、remote termination（§6.1.4.4）。計画外 MRM の頻度、故障緩和の有効性（Aurora G2.1.1–.2） | §3.5 の故障シナリオの故障注入試験（R157-01 Annex 4 §4.1.2）、FMEA/FTA/STPA、診断一覧（§7.3.1.15） | R185 §6.1.4, §7.3.1.15–.16；Aurora G2；W-CC §2.3.4 |
| G4 | ODD 境界: ODD 内でのみ作動し、予見可能な ODD exit に安全に応答する | 条件の認識、起動条件の判定、条件外での起動防止、条件喪失時の fallback（§6.1.5.1–.4）、「anticipate and safely respond to foreseeable exits」（§6.1.5.5）、突然の exit と頻繁な起動・解除を抑える戦略（§7.3.2.8）、ODD 除外事象の論証（UL4600 §2.2.2） | §3.7 の ODD 境界シナリオ、ODD 外での起動拒否試験（R157-01 Annex 6、ISO34503 §7.3） | R185 §6.1.5, §6.1.6, §7.3.2.5–.8；UL4600 §2.2.2；MLIT-GL (2)②；告示 (2)(3) |
| G5 | ユーザーインタラクション: 運転者・fallback user との受け渡しが安全 | L2+: HOR/EOR/DCA と無効化（R171 §5.5.4.2）。L3: TD とエスカレーション、availability、MRM（R157-01 §5.4–§6.4、R185 §6.2.1–.3）。UL 4600 は引継ぎ後のヒューマンファクターを対象外とする（§2.3.1） | §3.6 の HMI シナリオ、運転者監視の性能確認（R171 Annex 3 §4.3） | R185 §6.2；R157-01 §5.4, §6；R171-01 §5.5.4；UL4600 §2.3.1 |
| G6 | その他の車両要件 | DSSAD、R155、R156（§6.3.3.1）、不正アクセス防止、整備インタフェース、他システムの信号、EMC（R10 07 series）、連結車両 | R155/R156 の適合証明、DSSAD の記録試験 | R185 §6.3 |
| G7 | 誤用・乱用・改ざん・避けられない事象に対して頑健（Resilient） | 乗員の誤用、外部からの危害、外部からの車両への乱用（「objects placed on vehicles during operation」）、意図しないオーバーライド、availability 基準の根拠 | 誤用シナリオ（§3.6）、STPA | R185 §7.3.2.7；R157-01 Annex 4 §3.4.4(vi)；Aurora G4；ISO21448 §7.3.4 |
| G8 | SMS をライフサイクル全体に適用した（Trustworthy） | 安全方針・リスク管理・安全保証・安全推進・設計開発・生産・post-deployment（§7.1.2–§7.1.8）、SMS 適合証明（§3.2.1、Annex 9） | SMS 監査（§8.1）、KPI（§7.1.4.5） | R185 §7.1, §7.3.3.4；Aurora G5；R157-01 Annex 4 §3.5 |
| G9 | 試験アプローチは論証と性能要件の実証に適し、試験環境は信頼できる | 仮想・トラック・実路の組合せが説明され結果が整合（§8.3.1.4(d)）、ツールチェーンの適合性（§7.2.1）、再現性（§7.3.3.9.3）、「has not optimised the ADS for a set of known test cases」（§8.3.2.3.3） | §5 の証拠一式、ツールの validation 報告 | R185 §7.2, §7.3.3.6, §7.3.3.9；VVM-PP §2.4 Argument 4 |
| G10 | 継続的改善: 市場投入後も安全性能を監視し、新シナリオと是正に戻す（Continuously Improving） | ISMR の (a)–(h)（§7.1.8.2）、SPI と閾値（§7.1.8.5.5(a)）、ADS が事故を防いだ事象の把握（同 (c)）、シナリオの新設・改訂（同 (h)、§8.4.2(c)） | ISMR 報告、SPI 監視記録、変更管理記録 | R185 §7.1.8, §7.4, §8.4；Aurora G3；UL4600 §16, §17.5 |
| G11 | 論証そのものが信頼できる | 論証の信頼性（AC の妥当性、argument の健全性）、証拠の信頼性（confidence、coverage）、実装の信頼性（SMS ループ、内部監査）。独立レビュー（§7.3.4）。避けるべき誤謬と欠陥パターンの特定（UL4600 §5.3.3–5.3.4） | CCA の記録、独立レビュー記録（§7.3.4.4 の (a)–(e)） | W-CC §4.1；R185 §7.3.4；UL4600 §5.3 |
| G12 | （R157 で ALKS を承認し同じ車両に ADS を載せる場合）ALKS と ADS の統合が安全 | 統合の safety concept | 統合解析 | R185 §7.3.2.17 |

### 1.2 R185 の当局評価基準 → クレームの対応

| 基準 | 内容 | 主に満たすクレーム | 出典 |
|---|---|---|---|
| 完全性 (a) | safety concept が一貫して完全 | G0, G1–G7 | R185 §8.3.1.3 |
| 完全性 (b) | 各要件に claim がある | G0, G1–G6, G8, G9（§7.3.3.7: §7.3.3.2・§7.3.3.4・§7.3.3.6 と製造者定義要件ごとに claim） | R185 §8.3.1.3(b), §7.3.3.7 |
| 完全性 (c) | claim を積み上げると不合理なリスクがない | G0 | 同上 |
| 完全性 (d) | 各 claim に argument | 全 G | 同上 |
| 完全性 (e) | 各 argument に空でない evidence | 全 G | 同上 |
| 完全性 (f) | 指標と受入基準を文書化 | G0, G2, G10 | 同上 |
| 完全性 (g) | 一意ラベルと、要件から evidence への双方向トレーサビリティ | G11 | 同上、§7.3.3.1.2 |
| 堅牢性 (a) | 全リスクが低減・緩和・受容され、残留リスクの総和が閾値未満 | G0 | R185 §8.3.1.4 |
| 堅牢性 (b) | 開発・V&V の integrity level が適切 | G8 | 同上 |
| 堅牢性 (c) | ツールの信頼性と、変動に対する性能の安定性 | G9 | 同上 |
| 堅牢性 (d) | 仮想・トラック・実路の組合せの説明と結果の整合 | G9 | 同上 |
| 堅牢性 (e) | 意図しない機能（インタフェース先システムへの誘発を含む）の抑制 | G1, G3, G6 | 同上 |
| 堅牢性 (f) | evidence の再現 | G9 | 同上、§7.3.3.9.3 |
| 堅牢性 (g) | 予見可能な運用条件・事象の合理的カバー（ODD 内と ODD exit の両方） | G2, G4 | 同上 |
| 堅牢性 (h) | 自己評価と是正 | G11 | 同上、§7.3.4 |

### 1.3 UL 4600 §5 の要求とクレームの書き方

| ID | 要求 | 区分 | A社での書き方 | 出典 |
|---|---|---|---|---|
| UL-1 | safety case は claim・argument・evidence で構成する | ● | 全 G | UL4600 §5.1.1 |
| UL-2 | 避けるべき論理的誤謬、欠陥のある論証構成パターンを特定する | MANDATORY | G11 の下に誤謬リストと pitfall の反駁を置く（T-43） | UL4600 §5.3.3–5.3.4 |
| UL-3 | データ収集戦略、十分性の基準、十分であることの論証 | MANDATORY | 各 evidence に「十分性の基準」列を付ける | UL4600 §5.4.2.1 |
| UL-4 | 反証（counter-evidence）を含める | HIGHLY RECOMMENDED | Waymo 型の Counter Argument 列（§1.4） | UL4600 §5.4.2.3 |
| UL-5 | 非決定的・カオス的な側面を特定する（なければそう書く） | MANDATORY | E2E の非決定性（T-17、S-ML 行） | UL4600 §5.4.3.1 |
| UL-6 | 証拠カテゴリ 11 種（実験データ、解析、手順、プロセス遵守、開発・V&V プロセスデータ、V&V データ、定性的分析、フィールド工学フィードバック、そのプレースホルダー、受容リスク、証拠のない仮定） | HIGHLY RECOMMENDED | evidence の型タグ | UL4600 §5.4.1.3 |
| UL-7 | 完全に緩和しないリスクの受入基準 | MANDATORY | G0 の残留リスク表。unknown risks は「known unknowns」に分類（§5.5.1.6.1） | UL4600 §5.5.1.1 |
| UL-8 | 安全文化の定義と役割 | MANDATORY | G8（T-33） | UL4600 §5.6.1.1 |
| UL-9 | プロンプト一覧は最小集合で、潜在的に不完全 | 規則 | 本書の表も最小集合として扱う | UL4600 §4.1.3(c), §2.1.6 |

### 1.4 Waymo の枠組みをクレームに組み込む

**ハザードの 3 分類**（W-CC §2.2）: Architectural（「potential sources of harm inherently embedded within the platform because of architectural choices」、例: センサの種類・配置による死角）／ Behavioral（「resulting from the ADS's displayed driving behavior, whether intended or unintended/unforeseen」）／ In-service operational（「resulting from the fact that the ADS operates in a complex ecosystem」、例: 積荷の固定不良、悪意ある者による車両アクセス）。因果連鎖は トリガ条件 → 危険挙動 → ハザード顕在化 → 曝露 → 制御可能性 → 危害（W-CC §2.2.1）。

**受入基準（AC）の 5 次元**（W-CC §2.3）

| 次元 | 値 | A社での使い方 |
|---|---|---|
| Severity Potential | AIS、MAIS3+、傷害リスク、法令非遵守 | AC ごとに重大度を付ける |
| Conflict Role | Initiator（「first initiates a surprising behavior」）／ Responder | JAMA §6.1.1 の Responder/Initiator に近い軸（W-CC は法的責任とは別の概念と明記）。自車 LC 行（No9–16, 23–28, 35–40）は主に Initiator【推定】行の定義から導出。No10・No12 等は Responder にもなる |
| Behavioral Capability | regulatory compliance / conflict avoidance / collision avoidance | G1（遵守）、G2（回避） |
| ADS Functionality Status | nominal / degraded | G1–G2 は nominal、G3 は degraded |
| Level of Aggregation | event-level / aggregate-level | 個別シナリオの合否（event）と率（aggregate）を併用する。「aggregate measures … may not draw out some forms of risk」 |

CAT は collision avoidance × responder × nominal × 低〜高重大度 × aggregate に当たり、initiator 役と degraded 状態は覆わない（W-CC §4.2）。

**クレームの表形式テンプレート**（Claim・SC#1・SC#2 は W-CC §4.2 本文の構造、Context 以下は同 Table 1 の列。GSN は使わず自然言語の表で書く）

| 列 | 内容 | 記入例（cut-in、AC の例）【推定】例示のための記入 |
|---|---|---|
| Claim | 「AC [..] provides an explicit criterion to evaluate predicted … performance appropriately mapped to dimensions [..] for the given context」 | AC-CUTIN-01: preventable_r157 クラスで衝突 0 件 |
| SC#1 | 「The stated acceptance criterion is reasonable」 | R157 §5.2.5.2 が回避義務を定める |
| SC#2 | 「Methodology [..] provides credible evidence that the stated acceptance criterion is met」 | 論理空間 LS-HWY-CUTIN-LHT の具体化と esmini 実行、トラック相関 |
| Context | 対象機能、ODD、版 | L3、自専道、≤120 km/h |
| # Argument | 論証の番号付き記述 | — |
| Evidence | 証拠 ID | — |
| Limitations/Scope | 何を主張しないか | 2 台の相互作用のみ。PTW は別 AC |
| Counter Argument | 反論とその処理（確証バイアス対策） | 「試験は既知ケースへの最適化では」→ ランダムサンプリング（R185 §8.3.2.3.3） |

### 1.5 JAMA の論証骨格をクレームに写す

| 要素 | 内容 | 写像先 | 出典 |
|---|---|---|---|
| Safety Goal | 「Automated vehicles shall not cause any non-tolerable risk, meaning that, under their operational domain, shall not cause any traffic accidents resulting in injury or death that are reasonably foreseeable and preventable」 | G0 | JAMA4 §1.2 |
| 4 象限 | A 予見可能・防止可能（すべて回避）／ B 予見可能・防止不可能（被害低減）／ C 予見不可能・防止可能（知見として収集）／ D 予見も防止も不可能（保険等）。評価対象は A のみ（A-2 通常状況、A-1 トリガ状況） | A-2 → G1、A-1 → G2、B → G2(b)、C → G10 | JAMA4 §1.2 図1, §1.3 図3 |
| リスク段階 | Normal → Pre-critical → Critical → Unavoidable。「Critical Condition の発生をトリガ条件と定義し、安全性評価のスコープとする」。Pre-critical は「予測設計であるため競争領域と考え一律の評価は望ましくない」（例: 落下しそうな貨物を積んだ前走車） | Pre-critical の予測挙動は claim の範囲外と明記する（Limitations 列）。ただし R185 §6.1.2.2(a)「リスクの予見」は nominal 要件なので、R185 ルートでは別 claim が要る【推定】JAMA と R185 の範囲の差から導出 | JAMA4 §1.3 図4；R185 §6.1.2.2 |
| 判定の基本構造 | 交通外乱で予見可能範囲と防止可能範囲を定義し、それに認識外乱と車両運動外乱を加えても衝突しないことを検証する | §3.2 を軸に §3.3・§3.4 を掛ける | JAMA4 §3.3 図13 |
| 8 ステップ | 3.1.1.1 ODD 定義 / .2 安全分析とシナリオ DB / .3 安全設計と安全コンセプト / .4 システム開発 / .5 安全 V&V / .6 安全アセスメント（テストケースとのトレーサビリティ）/ .7 リリース前の最終確認（残存リスク、代表と極端条件、BSA、フォールバック、HMI、市場投入後監視）/ .8 インシデント管理（RCA、SW 更新、予見可能・防止可能領域の拡大） | .1 → G4、.2 → T-08/T-30、.3 → G1–G3、.5 → G9、.6 → G11、.7 → G0、.8 → G10 | JAMA4 §3.1 図7 |
| ISO 26262 と 21448 | 「本フレームワークは SOTIF 側の妥当性確認に主眼を置く」。E/E 故障は 26262 | G3 の大半は JAMA の外 | JAMA4 §3.1 |
| 既存手法への反論 | 長距離試験は「95%の有意性で保証するためには 110 億マイル」。データ蓄積型は十分性がデータ量に依存し、誤認識や車両安定性の原因をカバーしない | §4 の統計論証の限界 | JAMA4 §1.4.1–§1.4.2 |

### 1.6 Aurora G1–G5 との対応

| Aurora | 上位ゴール（原文） | 本書のクレーム | 出典 |
|---|---|---|---|
| G1 Proficient | 「acceptably safe during nominal operation」。G1.3.1.5 PHE（potentially harmful events）頻度 < 目標、G1.4 OD ⊂ ODD、G1.5 法令遵守または非遵守の正当化 | G1, G4 | Aurora GSN |
| G2 Fail-Safe | 「acceptably safe in presence of faults and failures」 | G3 | 同上 |
| G3 Continuously Improving | 「All identified potential safety issues … evaluated, and resolved」。SPI（安全文化の SPI を含む） | G10 | 同上 |
| G4 Resilient | 「acceptably safe in case of reasonably foreseeable misuse and unavoidable events」。衝突の検知、公安当局への情報 | G2(c), G7 | 同上 |
| G5 Trustworthy | 「The Self-Driving Enterprise is trustworthy」。独立レビュー・監査 | G8, G11 | 同上 |

### 1.7 受入基準と基準ドライバー

| ID | 基準 | 定義・数値 | 使う場所 | 出典 |
|---|---|---|---|---|
| RD-01 | C&C ドライバー（JAMA） | 「必要な技能・知識を備え、道路交通法を遵守し、常に覚醒状態であり周辺車両等に注意し的確な能力と慎重さを持つ人間ドライバ」。反応遅れ 0.75 s（WHO/GRSP は 1 s）、最大減速度 0.774 G（一般 0.689 G）、到達 0.6 s。カットイン判断閾値 0.375 m、危険判断境界 0.72 m（1.8 m/s × 0.4 s）、縦 TTC 2.0 s。減速: 危険判断 0.4 s、「-1.0G 以下の急減速、もしくは停止車両に対して衝突回避可能」、THW 2.0 s。回避手段はまずブレーキ。AEB モデルの数値は【未確認】 | 防止可能境界（§3.2 の No2/No4/No5 系） | JAMA4 §2.9, §6.1.2, §6.2.1, §6.3.1–§6.3.3 |
| RD-02 | PM1（R157 Annex 3 の CC driver） | 0.375 m、評価 0.4 s、0.75 s、0.6 s で 0.774 g、full wrap 後 0.85 g。制動のみ | `cc_driver` クラス | R157-01 Annex 3 §3.3 Table 1 |
| RD-03 | PM2（FSM） | τ 0.75 s、12.65 m/s³、d1 2 m、b_comf 4、b_max 6、b_cut-in,max 7 m/s²。実装 JRC-FSM | 独立判定 | R157-01 Annex 3 §3.4 Table 3 |
| RD-04 | 難易度区分 | PM1: Avoidable（5 m/s² 未満で回避）/ Difficult / Unavoidable（7.6 m/s² でも不可）。PM2: Easy PFS ≤ 0.85 / Medium / Difficult CFS ≥ 0.9 | 試験選定 | R157-01 Annex 5 App.1 |
| RD-05 | R185 の基準 | §5.1「at least to the level of a competent and careful human driver」。§7.3.2.16(a)(iii) は手動運転車との比較分析を行った場合にそれを safety concept に含めることを求める（"Any analysis"） | G0 | R185 §5.1, §7.3.2.16 |
| RD-06 | NIEON（Waymo） | 「Non-Impaired and Eyes ON the conflict」。反応時間モデル + 回避操作モデル。制動・左回避・右回避の最良。死亡事故再構成の responder 役で重傷リスクの 84% を防止。AC:「as good or better performance compared to the reference behavior model in both the number of collisions … and serious injury events」。重傷閾値 p(MAIS3+) ≥ 5%（車対車）/ 1.5%（子ども歩行者）/ 10%（その他） | 集計レベルの AC の参考 | W-CAT |
| RD-07 | 英国の基準 | 「equivalent to, or higher than, that of careful and competent human drivers」。SoSP 原則 10: 比較データは「representative of comparable locations and circumstances」 | 地域代表性（T-46） | UK-Act s.2(2)；UK-SoSP 原則 10 |
| RD-08 | PEGASUS の人間性能 | 130 km/h、横速度 2.31 m/s の割込みで、衝突確率 50% の境界は TTC 1.38 s。「TTC < 1,3 s kaum vermeidbar…TTC > 1,7 s sehr selten Unfälle」 | 参考値 | PG-SB S.48–49, S.68 |
| RD-09 | PEGASUS のマクロ受容基準 | 利用者要求 2.2·10⁻⁹ kd/km など。ただし「リスク受容基準から安全要求を導くことも、それを証明するシナリオ集合を決めることもできない」 | §4 の限界 | PG-SB 表7, S.77 |
| RD-10 | JAMA と RD-02 の関係 | 「図 11 の C&C モデルは UN Regulation 157 の Appendix に掲載」 | RD-01 と RD-02 は同系統 | JARI-2026 §3.1.3 |
| RD-11 | 定量 AC の書式 | 21448 の acceptance criterion:「criterion representing the absence of an unreasonable level of risk」（定性・定量、例「maximum number of incidents per hour」、ALARP）。ISO 5083 §6.2.6–6.2.7 の定量 RAC（本文【未確認】） | G0 | ISO21448 §3；ISO5083 目次 |

---

## 2. Part I — 論証しなければならない論点（トピックカタログ）

研究ノートの枠組み横断マトリクス（42 行、sc_safety_case §5）を、R185・UL 4600・JAMA・NATM・国内法令の条項で補って展開した。「#」列はマトリクスの行番号。A社注記の記号: L2 = 量産 L2+（R171）、L3 = 次世代 L3（R157 または R185 ADSF-1）、E2E = 2028 年の学習型モデル。◎ 中核、○ 要、△ 一部、— 対象外。

### 2.1 論証の枠と基準

| ID | 論点 | 求められる内容 | 証拠 | 出典 | # | L2 | L3 | E2E | A社注記 |
|---|---|---|---|---|---|---|---|---|---|
| T-01 | CAE 構造の safety case | 各 claim に 1 つ以上の argument、各 argument に 1 つ以上の evidence、一意ラベル。「understandable, logical, correct, and robust」。claim–要件対応の要約 | SC 本体、トレーサビリティ表 | R185 §2.31, §7.3.3.1–.3；UL4600 §5.1.1；ISO26262-2 §6.4.8；MLIT-R185「主張、論証、証拠」；R157-01 Annex 4 §3.4 | 1 | ○ | ◎ | ◎ | R171 は SC 形式を規定しない（Annex 3 の安全分析）。R185 なら必須 |
| T-02 | トップゴールと安全基準 | AUR、C&C 水準、合理的に予見される防止可能な人身事故を起こさないこと | G0 の argument | R185 §5.1–5.2；W-CC §2.1；JAMA4 §1.2；MLIT-GL §3（注2: 故意の飛び出し・整備不良起因は含まない）；UK-Act s.2(2) | 2 | ○ | ◎ | ◎ | 国内の安全目標の文言は MLIT-GL §3 に合わせる |
| T-03 | 受入基準と根拠 | 完全に緩和しないリスクの AC、AC の根拠（§7.3.2.16(c)）、5 次元での配置 | AC 表、根拠文書 | UL4600 §5.5.1.1；R185 §7.3.2.16(c)；R157-01 Annex 4 §3.4.4(c)；W-CC §2.3；ISO21448 §6.5；ISO5083 §6.2 | 3 | ○ | ◎ | ◎ | event と aggregate を併用（W-CC §2.3.5） |
| T-04 | 前提・仮定の明示 | 前提を明示（§7.3.3.5）。ADS 外部に割り当てる前提（利用者訓練、ファーストレスポンダー向け指示） | 前提一覧、ADS 外部要求 | R185 §7.3.3.5；ISO5083 §7.2；UL4600 §5.4.1.3（証拠のない仮定） | 27 | ○ | ◎ | ◎ | 道路が構造令・維持修繕基準を満たす前提（JAMA4 §3.3.3）もここに置く |
| T-05 | システム記述 | 用途、ODD、HW/SW 構成（Sensing/perception、Decision-making、Remote supervision、表示、DSSAD、「Redundancies」）、入出力、ODD 境界への応答、起動・fallback・解除条件、相互作用する道路利用者、相互作用する ADS 利用者、リモート介入、起動・オーバーライド・解除の手段、MRC の終状態、診断可能な故障一覧、**故障すると DDT ができなくなる ADS 以外の車両システム**、故障応答（部分システム、冗長、多様性、機能削除）、視線監視 | 情報文書、構成図 | R185 §7.3.1.2–.17；R157-01 Annex 4 §3.2–§3.3 | — | ○ | ◎ | ◎ | E2E では「Decision-making/planning」の記述に学習モデルの版と入力を含める【推定】§7.3.1.4 の項目から導出 |
| T-46 | 手動運転車との比較と地域代表性 | （実施した場合）同カテゴリの手動運転車との比較分析と、そこから導く指標・目標。比較データの地域代表性 | 比較分析、日本のデータ（ITARDA、JAMA C&C） | R185 §7.3.2.16(a)(iii)–(iv)；UK-SoSP 原則 10；W-SM（人間ベンチマーク）；JAMA4 §6 | 42 | △ | ◎ | ◎ | C&C の数値は日本の実験・判例由来（JAMA4 §6.2.1） |

### 2.2 ODD

| ID | 論点 | 求められる内容 | 証拠 | 出典 | # | L2 | L3 | E2E | A社注記 |
|---|---|---|---|---|---|---|---|---|---|
| T-06 | ODD の定義 | (a) 地理、(b) 道路特性、(c) 環境、(d) 動的要素と、各条件の境界。少なくとも道路の種類、道路内の位置、車速範囲、環境条件。ODD を 3 外乱（物理）に写像。ユーザーへの通知 | ODD 仕様（ISO 34503 書式、§3.1） | R185 §7.3.1.3；JAMA4 §3.1.1.1–.2；MLIT-GL (1)；ISO34503 §8.2；UL4600 §8.2；R171-01 Annex 3 App.3（システム境界） | 9 | ○ | ◎ | ◎ | R171 は「system boundaries」と Highway/Non-Highway の申告で同じ役割 |
| T-07 | ODD exit・境界・**除外の論証** | 条件の有無の判定と依存条件（例「reduced speed in icy weather」）、expected operating conditions と ODD の比較、突然の exit と頻繁な起動・解除の抑制、fallback が要るシナリオの選定。**ODD から除外した事象も「予期せず遭遇する」ケースとして SC に残し、除外がリスクを生まないことを論証する**（例「Snow is excluded from the ODD. Snow is still part of the SAFETY CASE to cover un-forecast snow」）。transient な変化は ODD exit でない場合がある | §3.7 の S-OD 行、除外論証（§3.1 の「要論証」列） | UL4600 §2.2.2；R185 §6.1.5, §7.3.2.5–.6, §7.3.2.8, §7.3.2.14(a), §2.12.1；GL-2024 脚注19；ISO34503 §7.3；MLIT-GL (2)②；告示 (2)(3)；UK-SoSP 原則 9 | 10 | ○ | ◎ | ◎ | 対向・旋回の JAMA セルの除外（§3.2.3）もこの論点 |
| T-49 | 通信・インフラ・オフボード依存 | データ通信とネットワーク、インフラ支援、遠隔介入、地図・V2X、オフボード系の性能 | 依存一覧、劣化時の挙動 | UL4600 §11.2, §11.4；R185 §7.3.1.11；Aurora G1.2.4；MLIT-GL (1)（インフラ協調の要否）；JAMA4 §3.4.2.11–.14 | 34 | △ | ○ | ○ | 地図の鮮度は S-PD 通信外乱と S-FL 地図故障で扱う |

### 2.3 ハザード分析

| ID | 論点 | 求められる内容 | 証拠 | 出典 | # | L2 | L3 | E2E | A社注記 |
|---|---|---|---|---|---|---|---|---|---|
| T-08 | ハザード同定・リスク評価（3 分類） | Architectural / Behavioral / In-service operational の各ハザード一覧と AC。組織・人・技術のリスク（ISO 31000 §6.2–6.5）。reactive と proactive、第三者リスク、全ライフサイクル | ハザードログ、リスク評価 | W-CC §2.2；R185 §7.1.3.1–.2, §7.3.2.1, §8.1.6.1；UL4600 §6.1, §6.3, §6.4；R157-01 Annex 4 §3.4.4(a) | 4 | ○ | ◎ | ◎ | — |
| T-09 | top-down と bottom-up の分析 | FMEA、FTA、STPA または同等。コンセプトレベル HARA とシステムレベル解析。R185 Annex 7 Table 4（STPA 型: Losses / Hazards / UCA / Loss scenario / Causal factors） | 解析報告 | R185 §7.1.6.2(b)(viii), §7.3.2.1.1, Annex 7 Table 4；R157-01 Annex 4 §3.4.4(b)；R171-01 Annex 3 §3.4.4；W-SM | 5 | ○ | ◎ | ◎ | STPA の UCA 例「Braking demand is not provided」（要因: 非検知・誤分類、遮蔽、フュージョン誤り、自己位置） |
| T-10 | E/E 故障と故障モデル（ISO 26262） | 故障モデルの列挙（系統的 i–x、ランダム永久・一時、多重性、検出済み・未検出）。部品レベルの任意故障。故障時の設計対策（部分システム、冗長、機能削除）。単一故障の注入 | 故障モデル、FMEA、故障注入試験 | UL4600 §6.2.1.1–.2, §10.2–§10.4；R185 §6.1.4, §7.3.1.15–.16；R157-01 Annex 4 §3.4.3, §4.1.2；R171-01 §5.4；MLIT-GL (2)④ | 6 | ○ | ◎ | ◎ | Pitfall「Simplistic fault models are prone to being unacceptable」（UL4600 §6.2.1.2(d)）。§3.5 参照 |
| T-11 | SOTIF: 機能不十分とトリガ条件 | triggering condition（「specific condition of a scenario … initiator for a subsequent system reaction contributing to either a hazardous behaviour or an inability to prevent or detect and mitigate a reasonably foreseeable indirect misuse」）、functional insufficiency（仕様の不十分 / 性能の不十分）、4 領域（Area 1 known-safe / 2 known-unsafe / 3 unknown-unsafe / 4 unknown-safe）。sensing / planning / actuation / 統合システムの既知シナリオ評価（§10.3–10.6）と未知シナリオ評価（§11）。operational disturbances（環境の誤認、反応の誤解、不適切な制御、challenging scenarios） | TC 一覧（§3.3 の S-PD 行）、領域ごとの残留リスク | ISO21448 §3.30, §3.8, §4.2.2, §7, §10, §11；NHTSA-SOTIF §2.1；R185 §7.3.2.2(b)；NATM-GL §107(c)；R157-01 Annex 4 §3.4.4(iii) | 7 | ○ | ◎ | ◎ | 21448 序文は ML を明示（「particularly relevant to … machine learning」）。4 領域の規範定義は【未確認】 |
| T-12 | 未知シナリオ・discovery | 「how unknown hazardous scenarios and situations will be managed」。未知を既知にする discovery。known unknowns としての受容 | §4.5 の探索手法、ISMR | R185 §7.3.2.2(d)；ISO21448 §11；W-CC §2.2.1；UL4600 §5.5.1.6.1；PG-M p.26（未解決課題） | 8 | ○ | ◎ | ◎ | — |
| T-20 | 予見可能な誤用・乱用・改ざん | 乗員の誤用、外部からの危害、外部からの車両への乱用、意図しないオーバーライド、availability 基準の根拠、意図的改造 | 誤用分析、§3.6 | R185 §7.3.2.7；R157-01 Annex 4 §3.4.4(vi), §5.1.8；R171-01 Annex 3 §3.4.4(a)(iii)；UL4600 §2.1.5；ISO21448 §7.3.4, §8.3.5；ISO8800 §14.6.3 | 13 | ◎ | ◎ | ○ | R171 の HOR で軽く触れるだけの誤用（§5.5.4.2.6.1.4） |

### 2.4 ML・データ（E2E）

| ID | 論点 | 求められる内容 | 証拠 | 出典 | # | L2 | L3 | E2E | A社注記 |
|---|---|---|---|---|---|---|---|---|---|
| T-13 | ML / AI の能力の論証 | 「The safety case shall argue that any machine learning based approach and other "AI" approaches provide acceptable capabilities」（草案）。AI の assurance argument（構造、証拠カテゴリ、定量目標と定性論証の役割、評価）。ML 開発のベストプラクティス | AI 論証（ISO 8800 Annex B 型） | UL4600 §8.5（草案スニペット、Ed.3 は【未確認】）；ISO8800 §8, Annex B；ISO5083 Annex B；Aurora G1.2.3.1.4, G1.2.3.3.4 | 20 | △ | ○ | ◎ | R185 は ML を明示しない（技術中立） |
| T-14 | データセットのライフサイクル | 訓練・検証・試験データの偏り・不完全性。データセットの安全分析、要求、設計、実装、検証、妥当性確認、保守 | データセット仕様と安全分析 | ISO8800 §11.4.3–11.4.9；UL4600 §2.2.1(c)「biased data, including … machine learning training data」 | 21 | △ | ○ | ◎ | R185 §7.2.1.3 はシミュレーション用データの管理で、ML データではない |
| T-15 | 入力空間・ODD・OOD | 入力空間の定義の精緻化、不確かさの管理、指標と閾値の設計 | 入力空間仕様と ODD の対応 | ISO8800 §9.5.2, §9.5.3, §9.5.5；UL4600 §2.2.2 | 10,21 | — | △ | ◎ | 「distribution shift」「out-of-distribution」の 8800 での扱いは【未確認】。9.5.3 が ODD と OOD の境界に当たるのは【推定】（研究ノートの推論） |
| T-16 | 再訓練・再検証・再承認 | 「re-training, re-validation, re-approval and re-deployment」。運用中の継続的・定期的な論証の再評価。SC の更新 | 再訓練ごとの影響分析と回帰結果 | ISO8800 §14.5, §14.8.3；UL4600 §12.6, §14.6；W-SM（readiness determination） | 37 | △ | ○ | ◎ | T-27（R156）と T-41（変更管理）に接続 |
| T-17 | 非決定性 | 「IDENTIFICATION of any nondeterministic and CHAOTIC aspects of the ITEM with regard to evidence (if none, so state)」。確率モデルの分散と決定論的な再実行（できなければ影響が許容できることを示す）。反復評価 | 反復実行の分散、seed 管理 | UL4600 §5.4.3.1（MANDATORY）；R185 §7.2.1.3, §7.2.1.7, §7.2.1.13；W-CAT（約 10 回反復、P95 変動 衝突 1.5%・重傷 0.6%）；ISO8800 §3.1（AI predictability） | 22 | ○ | ○ | ◎ | 提案書 §5.1-6（再実行の経路に LLM を入れない）はツール側の決定性 |

### 2.5 HMI・運転者・フォールバック

| ID | 論点 | 求められる内容 | 証拠 | 出典 | # | L2 | L3 | E2E | A社注記 |
|---|---|---|---|---|---|---|---|---|---|
| T-18 | L2+: 運転者 disengagement の監視と警報 | 運動的・視覚的 disengagement、HOR/EOR/DCA のタイミング、HOR 保留、無応答時の RMF 停止、30 分の無効化、監視性能の確認、報告項目 | §3.6 の S-HM 行の試験、Annex 3 §4.3 の確認 | R171-01 §5.5.4.2.1–.8, §5.3.7.3, Annex 3 §4.3, §7.2.3 Table 1 | 12 | ◎ | — | ◎ | E2E を L2++ とするなら同じ要件 |
| T-19 | L3: TD と運転者の availability | TD の契機（計画・計画外・故障・在席・availability・入力・起動条件喪失・衝突）、エスカレーション 4 s、10 s 以上後に MRM、availability の 2 基準・30 s・15 s、NDRA の中断、attentiveness。R185: fallback user の availability と engagement、引継ぎ時間の確保 | §3.6 の試験、根拠文書 | R157-01 §5.4, §6.1–§6.4；R185 §6.2.2.1.6, §6.2.2.3.8；MLIT-GL (2)⑤, (4)；告示 (3)(4) | 12 | — | ◎ | △ | UL 4600 は引継ぎ後の HF を対象外（§2.3.1）。21448 と R157 で補う |
| T-21 | MRM・fallback・MRC | MRM の終着（target stop area、§2.28 の候補: emergency lane、hard shoulder、beside the road、slowest lane、own lane）、減速 4.0 m/s² 以下の目標、ハザード点灯、MRM 中の LC（A = 3.7 m/s² 等）、終了と再起動、R185 の MRC 終状態の範囲とリスク評価、R79 RMF | §3.5・§3.7 の MRM 行の試験 | R157-01 §5.5, §5.2.6.7.3；R185 §6.1.6, §7.3.1.14；R79 §2.3.4.5, 04 series §5.1.6.3；MLIT-GL (2)⑤⑥；UL4600 §10.2；W-SR #4, #29 | 11 | ○ | ◎ | ○ | L2 の無応答時は RMF（R171 §5.5.4.2.6.4） |
| T-22 | 衝突回避・緩和と防止不能 | 防止可能は回避、防止不能は緩和（「When a collision cannot be avoided, the ADS shall aim to mitigate its severity」）、防止不能シナリオも試験対象（「not limited to those that are deemed preventable」）、制御戦略を不当に切り替えない | §3.2 の期待値クラス別結果 | R185 §6.1.3.2, §7.3.2.14(b)；R157-01 §5.2.5, §5.2.5.4, Annex 3；NATM-GL §23；R185 Annex 7 §2.3.2；W-CAT | 17 | ◎ | ◎ | ◎ | 提案書のクラス preventable_r157 / cc_driver / unpreventable |
| T-23 | 衝突後の挙動・衝突検知 | 衝突後に MRC または停止、安全確認まで再発進しない、「non-trivial damage」の判定、safety-relevant object との衝突判定、衝突後の TD、事故後挙動（Ed.3 追加） | 衝突検知の試験、手順 | R185 §6.1.3.3, §7.3.2.3–.4；R157-01 §5.1.1.1；UL4600 §10.6.6–10.6.7；Aurora G4.1；MLIT-GL (7)④ | 18 | △ | ◎ | ○ | — |

### 2.6 交通参加者・規則

| ID | 論点 | 求められる内容 | 証拠 | 出典 | # | L2 | L3 | E2E | A社注記 |
|---|---|---|---|---|---|---|---|---|---|
| T-24 | 交通規則の遵守 | 交通規則の遵守、制限速度、標識への反応、車線変更禁止線。行動規則と規則遵守の戦略、安全のための正当な規則逸脱 | 規則一覧と試験（R157 Annex 6「No violation of traffic rules」） | R185 §6.1.2.6；R157-01 Annex 4 §3.4.4(v), Annex 6；MLIT-GL (2)①；UK-SoSP 原則 1；K-L109（§8.2.2 の例） | 15 | ○ | ◎ | ◎ | 進行妨害（道交法 第2条22項）は Initiator の判定に使う（JAMA4 §6.1.1） |
| T-25 | VRU・緊急車両・当局との相互作用 | 他の交通参加者との安全な相互作用、緊急車両への対応、road safety agent の指示、VRU への厳しい基準 | §3.2 の S-HW-36〜39 | R185 §6.1.2.5, §6.1.2.7, §6.1.2.11；UL4600 §7.3, §7.5, §7.6；UK-SoSP 原則 7, 8；W-CAT（VRU 群は厳しい） | 14,16 | ○ | ◎ | ◎ | 自専道でも歩行者（故障車の傍ら等）は起こる（ISO34504 §4.4.4.1） |
| T-53 | 乗客の安全・非衝突事象 | ベルト未着用・着席していない等の乗客リスク、ドア半開など非衝突事象 | 乗員監視の仕様 | R185 §7.3.2.9；W-SR（non-collision safety）, Appendix A #45 | — | △ | ○ | △ | 起動条件（着座・ベルト）は R157-01 §6.2.3(a) |

### 2.7 サイバー・更新・記録・他システム

| ID | 論点 | 求められる内容 | 証拠 | 出典 | # | L2 | L3 | E2E | A社注記 |
|---|---|---|---|---|---|---|---|---|---|
| T-26 | サイバーセキュリティ | R155 適合、サイバー攻撃の分析、セキュリティ計画、運用中の監視 | R155 適合証明 | R185 §6.3.2；R157-01 Annex 4 §3.4.4(viii)；R171-01 Annex 3 §3.4.4(a)(iv)；UL4600 §10.8；ISO5083 §9.2.3；MLIT-GL (6)；告示 (5) | 32 | ○ | ◎ | ◎ | 因果連鎖のトリガに 21434 の悪意ある攻撃を含める（W-CC §2.2.1） |
| T-27 | ソフトウェア更新（R156、第99条の3） | 「the ADS shall support safe and secure software updates」→ R156 01 series 以降。影響分析 §7.1.1.1–.12（特に .5 相互依存、.8 型式承認への影響、.9(b)「Test results no longer cover the vehicle after modification」、.10 他システムへの影響）。更新ごとの記録（§7.1.2.5: 目的、影響系、承認対象か、要求充足への影響、承認パラメータ、申請の有無、実行方法と条件、安全確認、V&V 合格の確認）。走行中 OTA の安全評価（§7.1.4.1）、失敗時のロールバックまたは安全状態（§7.2.2.1.1）、電力（.1.2）、実行中は運転できない（§7.2.2.3）。国内: 特定改造等の許可（基準: 実施能力と体制、改変後の保安基準適合。第5項 管理、第8項 機構審査） | SUMS 証明、更新ごとの影響分析と回帰結果 | R185 §6.3.3–6.3.3.1, §12.2；R156 §7.1.1, §7.1.2.5, §7.1.4.1, §7.2.2；車両法 第99条の3；MLIT-GL (9)；道交法 第75条の16 | 37 | ◎ | ◎ | ◎ | E2E の再訓練版ごとに §7.1.1.9(b) を判定する（S-ML-09）。R156 01 series の追加文言は【未確認】 |
| T-37 | データ記録（DSSAD・作動状態記録装置） | DSSAD の作動（起動条件 §6.2.3(d)）、R185 Annex 8。国内の作動状態記録装置（ON/OFF 時刻、引継ぎ警報の開始時刻、運転者が対応できなくなった時刻などを 6 か月または 2500 回分） | 記録試験 | R185 §6.3.1, Annex 8；R157-01 §6.2.3(d)；UL4600 §11.3；MLIT-GL (5)；告示（作動状態記録装置）；車両法 第41条第2項 | 33 | △ | ◎ | ○ | — |
| T-52 | 他の車両システムとの関係 | 他システム（ブレーキ・操舵）との相互作用、DCAS 装着車の他安全システムとの同等性能、故障すると DDT ができない ADS 以外のシステムの一覧 | 相互作用解析、R79/R131/R152 の試験 | R157-01 Annex 4 §3.4.4(i)；NATM-GL §107(a)；R171-01 §5.1.5, Annex 4 Table A4/1；R185 §7.3.1.15(b), §8.3.1.4(e) | — | ◎ | ○ | ○ | — |
| T-50 | タイミング・遅延 | System timing、latency | 遅延予算、SiL の遅延付与 | UL4600 §8.10, §10.7；Aurora G1.2.3.7；W-CAT（SiL の各モジュールに P95 遅延） | — | ○ | ○ | ◎ | — |
| T-55 | EMC | R10 07 series | EMC 試験 | R185 §6.3 | — | ○ | ○ | ○ | — |

### 2.8 検証手段・十分性

| ID | 論点 | 求められる内容 | 証拠 | 出典 | # | L2 | L3 | E2E | A社注記 |
|---|---|---|---|---|---|---|---|---|---|
| T-28 | シミュレーションとツールの信頼性 | ツールチェーンごとの適合性、データ管理と不確かさ（決定論的な再実行）、要員の力量、リリース管理、記述・適用範囲・前提、criticality 解析、検証（コード・計算・感度）、物理試験との相関による validation、aleatory と epistemic の区別。R171 は Annex 5 の信頼性評価（5 性質、Table A5/1）。SET Level の CSP。ツールの適格性（UL §13） | ツール validation 報告（§5.3） | R185 §7.2.1.1–.14, §8.2.1, §8.3.2.4.2；R171-01 §8.2.1, Annex 5；CSP；VVM-D09；VVM-PP Argument 4；UL4600 §13, §2.2.1(d)；JAMA4 Annex F, Annex G；R157-01 Annex 4 §4.2；AV-STEP（Tool Qualification） | 25 | ◎ | ◎ | ◎ | 提案書 §4.4「妥当性そのものは作れない」 |
| T-29 | 物理試験環境 | トラック: ODD を代表する静的・動的要素、計測機器の校正。実路: 多数の交通参加者・まれなインフラ・異常な環境に出会う確率、ODD 出入り前後の検証 | 試験環境の記述と校正記録 | R185 §7.2.2–§7.2.3, §7.3.2.15；R157-01 Annex 6 | 24 | ○ | ◎ | ○ | — |
| T-30 | シナリオの同定・選定・カバレッジ | behavioural competencies とシナリオの導出（Annex 7 または「equally comprehensive」な代替）、nominal/critical/failure の網羅、data・knowledge・stochastic の 3 手法、代表的な動的要素、全要素の特性、fallback が要るシナリオ、防止不能だが予見可能な状況、パラメータ空間の探索、ODD カバレッジの方法・指標・目標、ランダムサンプリング | シナリオ DB、カバレッジ報告（§3、§4.7） | R185 §7.3.2.12–.16, Annex 7, §8.3.2.3.3；NATM-GL §21–§30；UL4600 §12.3；R157-01 Annex 4 §3.4.4(iv)；W-CAT | 23 | ◎ | ◎ | ◎ | Factory の主対象（§6） |
| T-31 | 証拠の十分性・反証・再現性 | 十分性の基準と論証、反証、再現（同じ SW/HW、ツール、シナリオ、パラメータ）、当局の求めに応じたツールの実行環境の提供 | 証拠管理、再実行記録 | UL4600 §5.4.2；R185 §7.3.3.9.3–.9.3.1；W-CC Table 1（Counter Argument）；PG-SA（完全性を示せないシナリオ空間は result であって evidence ではない） | 26 | ○ | ◎ | ◎ | 提案書 §9.4（Git commit・seed・ツール版から LLM なしで再現） |

### 2.9 組織・ライフサイクル

| ID | 論点 | 求められる内容 | 証拠 | 出典 | # | L2 | L3 | E2E | A社注記 |
|---|---|---|---|---|---|---|---|---|---|
| T-32 | 安全管理システム（SMS） | safety policy（SPI を作るプロセスを含む）、リスク管理、safety assurance（独立監査、サプライチェーン、ギャップ分析、KPI）、safety promotion、設計開発（要求、物理試験環境、仮想ツールチェーンの信頼性、ツール管理、統合、SW/HW 開発保証、FuSa/SOTIF、ヒューマンファクター）、生産、post-deployment、廃止 | SMS 適合証明（Annex 9）、監査 | R185 §7.1.2–§7.1.8, §8.1, §14；R157-01 Annex 4 §3.5；NATM-GL IX.A；AV-STEP（SMS 8 要素） | 28 | ○ | ◎ | ◎ | 国内は経過期間中も組織に R185 同等要件（MLIT-R185） |
| T-33 | 安全文化 | 安全文化の定義とリスク緩和での役割。安全文化の SPI | 安全文化の評価 | UL4600 §5.6.1.1；ISO26262-2 §5.4.2；R185 §7.1.2.2(d)；Aurora G3.1 | 28 | ○ | ○ | ○ | 型式指定不正の再発防止策（開発と認証の分離など、提案書 §2.4）と同じ軸【推定】提案書の記述から接続 |
| T-34 | サプライチェーン・EOOC・COTS | サプライヤー SMS の評価と監査、契約、分散した安全活動。EOOC。COTS・レガシーのリスク緩和 | サプライヤー監査 | UL4600 §5.7.3, §13.4, §14.5；R185 §7.1.4.2.1(a)–(f)；R157-01 Annex 4 §3.5.6 | 29 | ○ | ○ | ◎ | E2E の基盤モデル・学習フレームワーク（ISO8800 §15）もここ |
| T-35 | 生産・品質 | QMS（IATF 16949 / ISO 9001）、生産機能、分散生産、設計から製造への引継ぎ、CoP | QMS 証明 | R185 §7.1.7, §10；UL4600 §14.3–14.4 | 30 | ○ | ○ | ○ | センサ搭載ばらつき（JAMA4 表26）は生産の論点でもある |
| T-36 | 保守・点検・車両状態 | 車両状態不良時に運行しない戦略（タイヤ、ブレーキ、灯火、外部積載、ステアリング）、整備インタフェース、必要な保守・点検、使用者の保守管理 | 保守要件、点検手順 | R185 §7.3.2.10, §6.3；UL4600 §15；ISO5083 §9.2.5；MLIT-GL (9)② | 31 | ○ | ○ | ○ | 整備不良は JAMA の前提（§3.3.3）であり、MLIT-GL §3 注2 で安全目標の外 |
| T-38 | ISMR と当局報告 | ISMR の能力 (a)–(h)、データ取得・保持・アクセス、監視の目的 (a)–(h)、分析技法（定常計測、超過検知、事象分析、統計）、外部情報源。報告: 作動中または「active up to 30 seconds prior」、初期通報、30 日以内の短期報告、年 1 回以上の定期報告。Annex 3 の 16 事象（本節末の表）、Annex 6 の critical 閾値。R171 は §7.2（直前 7 s 以内の作動）。NHTSA SGO のデータ項目 | ISMR 計画、報告様式 | R185 §7.1.8, §7.4, Annex 3–6, §8.4；R171-01 §7.2；R157-01 Annex 4 §3.5.4；SGO；ISO5083 §9.2.2, §9.2.6；ISO21448 §13 | 35,36 | ◎ | ◎ | ◎ | 次表 |
| T-39 | SPI | 「An SPI is a metric supported by evidence that uses a threshold comparison to condition a claim in a safety case」（Koopman/Kane。Ed.3 本文の文言は【未確認】）。閾値のないもの、claim を条件づけないものは KPI。SC 内の仮定の妥当性も測る（例「Tolerates gaps of up to X meters in lane markings」）。指標と閾値の妥当性の評価 | SPI 定義表、監視記録 | UL4600 §16, §4.2.39；K-SPI；K-L109；R185 §7.1.2.2(b), §7.1.8.5.5(a), §7.1.8.7(b)；Aurora G3.1；AV-STEP | 35 | ○ | ◎ | ◎ | 提案書の「判定までの日数」は KPI であり SPI ではない【推定】閾値で claim を条件づけないため |
| T-40 | フィールドフィードバックとシナリオの更新 | ISMR の知見をシナリオの新設・改訂に戻し、当局がそれを確認する。フィードバック対象: 実装欠陥、設計欠陥、ツールのギャップ、ODD のギャップ、ML 訓練データのギャップ。プロンプト一覧そのものへのフィードバック | DB 更新記録、RCA | R185 §7.1.8.2(e), §7.1.8.5.5(h), §8.4.2(c), Annex 7 §2.2（data-based (e)）；UL4600 §17.5, §4.1.1(d)；K-L109；JAMA4 §3.1.1.8；NATM-MD §83；PG-SB S.130（出所フラグ付きで DB に戻す） | 35 | ○ | ◎ | ◎ | 提案書 §5.2 の入力「市場不具合・安全分析」 |
| T-41 | 変更管理 | 主要な設計判断、ADS の設計変更、主要人員の変更、安全検証のツールと閾値の変更。item レベルの影響分析。運用段階の変更管理。readiness determination の契機（「a software upgrade, a major hardware change, progression to a new operating mode … or any significant expansion of our ODD」） | 変更記録、影響分析 | R185 §7.1.6.2(c)(i)–(iv), §9；ISO26262-2 §6.4.3；ISO5083 §9.2.4；W-SM；UL4600 §8.2.4（草案: ODD 変化の追跡） | 37 | ○ | ◎ | ◎ | Factory の論理空間変更は (c)(iv)「ツールと閾値」に当たる【推定】ゲート閾値が検証閾値であるため |
| T-42 | 評価の独立性 | 独立レビュー（「free from conditions that would threaten their ability to review … without bias」、内部でも外部でも可）、記録 (a) 資格 (b) 期間と版 (c) 方法 (d) 再現した evidence (e) ギャップ・低信頼領域・未知、是正。独立評価、適合監視 | レビュー記録 | R185 §7.3.4.2–.5, §8.3；UL4600 §17.3–17.4；Aurora G5.1.4；W-CC §5；R157-01 Annex 4 §3.5.5；MLIT（型式指定の審査、第99条の3 第8項の機構審査） | 38 | ○ | ◎ | ◎ | 提案書 §1: 認証／品質保証が月次で抜き取り監査 |
| T-47 | 利用者・ファーストレスポンダーへの情報 | 作動条件、ODD、機能限界、運転者のタスク、運転以外の行為、HMI 表示、異常時の挙動、保守・更新。R185 §6.2.4 は §7.3.3.2(b) の claim 対象から除かれる | 取扱説明書、教育 | R185 §6.2.4, §7.3.3.2(b)；MLIT-GL (10)；UL4600 §7.2；ISO5083 §7.2.4–7.2.5；R171-01 §5.3.7.2.4.11（取扱説明の確認） | 40 | ○ | ○ | ○ | — |
| T-48 | 廃止・退役 | decommissioning、廃止後に起動させない戦略 | 廃止計画 | R185 §7.1.8.8, §7.3.2.16(e)；UL4600 §14.8 | 41 | △ | ○ | ○ | — |
| T-51 | R157 ALKS と R185 ADS の統合 | 統合の safety concept | 統合解析 | R185 §7.3.2.17 | — | — | △ | △ | P-02 を選び、同じ車両に ADS を載せる場合のみ |
| T-54 | 段階的導入・規模 | 「purposeful gradualism」、Sought deployment scale、規模拡大に伴う統計的信頼度の増加 | 展開計画 | W-SM；W-CC §3.1 | 39 | △ | ○ | ○ | — |

**R185 Annex 3 の報告対象 16 事象**（T-38 の展開。S-FL・S-OD の行が ISMR のどこに出るかを示す）

| # | 区分 | 事象（原文） | 通報 | 短期 | 定期 | 関係するシナリオ行 |
|---|---|---|---|---|---|---|
| 1 | Critical | Critical occurrences（医療を要する傷害または死亡、閾値を超える物損、不可逆な拘束装置・VRU 保護装置の展開または delta-V） | X | X | X | S-HW 全般 |
| 2 | Significant | ADS operation outside its ODD | | X | X | S-OD |
| 3 | Significant | ADS failure to achieve a mitigated risk condition when necessary | | X | X | S-FL-30〜 |
| 4 | Significant | Failure to meet the ADS requirements under paragraph 6 | | X | X | 全行 |
| 5 | Significant | Performance issues constituting an unreasonable risk to safety | | X | X | 全行 |
| 6 | Other | Uncompleted system-initiated deactivation processes to manual driving | | | X | S-HM |
| 7 | Other | Communication issues affecting the safety of the ADS | | | X | S-FL（通信）, S-PD（通信外乱） |
| 8 | Other | Cybersecurity issues affecting the safety of the ADS | | | X | S-FL-26 |
| 9 | Other | System failures that compromise the capability of the ADS to perform the entire DDT | | | X | S-FL |
| 10 | Other | Maintenance or repair issues affecting the ADS's intended functionality | | | X | S-PD（搭載・軸ずれ）, T-36 |
| 11 | Other | Unauthorized modifications to ADS | | | X | S-HM（改ざん） |
| 12 | Other | Manoeuvres performed to reach MRC | | | X | S-FL, S-OD |
| 13 | Other | Emergency Manoeuvres | | | X | S-HW |
| 14 | Other | Active ADS feature required remote interaction | | | X | T-49 |
| 15 | Other | Fallback user unavailability | | | X | S-HM |
| 16 | Other | Prevention of takeover under unsafe conditions | | | X | S-HM |

出典: R185 Annex 3。critical の閾値は Annex 6（救急車の臨場、tow-away、importance-based（緊急車両との衝突、信号・標識の機能喪失、通信設備、道路区間の通行不能、火災、road safety agent の臨場）、拘束装置展開または EDR delta-V）。定期報告（Annex 5）は機能別の累積距離・時間（国、時間帯、天候、路面で任意に分割）、衝突相手の種別などを含む。

**NHTSA SGO のデータ項目**（シナリオのパラメータ化と使用中監視の項目に流用できる。出典 SGO Data Dictionary 2026-12-15。報告閾値は【未確認】）: Roadway Type 9 値（Highway/Freeway ほか）、路面状態（劣化、区画線の欠落・劣化、先行する交通事象〔救急活動、事故、故障車、落下物〕、湿潤、工事区間など）、天候 11 値（Severe Wind、Dust Storm を含む）、Crash With 17 値、CP Pre-Crash Movement（Merging、Traveling Wrong Way を含む）、Highest Injury Severity 11 値。

### 2.10 論証品質（UL 4600 の pitfall）

| ID | 論点 | 求められる内容 | 出典 |
|---|---|---|---|
| T-43 | Pitfall と誤謬 | PITFALL は「If X is true, then ITEM is prone to increased RISK of Y」。「the SAFETY CASE is considered invalid unless epistemic defeater Y has been explicitly ARGUED to be false」。対応は (1) 前提 X が真でないことの論証、(2) Y によるリスクが緩和されていることの論証。例「Simplistic fault models are prone to being unacceptable」（clean fail-stop semantics の仮定）。プロンプトの区分（MANDATORY は逸脱不可、REQUIRED は本質的に非適合の場合のみ記録して逸脱可、HIGHLY RECOMMENDED は根拠を記録して省略可、RECOMMENDED は記録不要）。逸脱は要素ごとに追跡（§4.1.3(f)） | UL4600 §4.1.1 Table 4.1, §4.1.3, §5.3.3–5.3.4, §6.2.1.2(d) |

**A社が特に反駁を書くべき pitfall 候補**（UL 4600 の形式に当てはめた【推定】。各行の Y は出典の記述による）

| ID | X（前提） | Y（増えるリスク） | Y の出典 |
|---|---|---|---|
| T-43a | 故障モデルが fail-stop だけ | 故障の記述が不十分 | UL4600 §6.2.1.2(d) |
| T-43b | 長距離の実走だけで十分性を主張 | 95% で 110 億マイル必要、要因の網羅も保証されない | JAMA4 §1.4.1 |
| T-43c | データ蓄積型の DB だけで十分性を主張 | 誤認識や車両安定性の原因を覆わない | JAMA4 §1.4.2 |
| T-43d | 既知の試験ケースだけを繰り返す | 既知ケースへの最適化 | R185 §8.3.2.3.3；NATM-GL §30；提案書 §4.2③ |
| T-43e | aggregate の率だけで判定 | 単一シナリオの event-level リスクを見落とす | W-CC §2.3.5 |
| T-43f | ODD から除外したので論証不要 | 予期せぬ遭遇（未予報の雪など） | UL4600 §2.2.2 |
| T-43g | シミュレーション結果を validation なしで evidence にする | 「The value of these simulations rests their validity」 | VVM-D09 §1；R185 §7.2.1.14 |
| T-43h | 完全性を示せないシナリオ空間を evidence とする | それは result であって evidence ではない | PG-SA |
| T-43i | ML の訓練データが ODD を代表すると仮定 | 偏り・不完全なデータの影響 | UL4600 §2.2.1(c) |
| T-43j | 単一センサの非検知を他センサが必ず補うと仮定 | 「Correlated camera and lidar false negative rate」を SPI で監視すべき仮定 | K-L109 |

### 2.11 国内ガイドラインと法令

| ID | 論点 | 求められる内容 | 出典 |
|---|---|---|---|
| T-44 | MLIT 安全技術ガイドラインの 10 項目 | (1) ODD の設定（道路・地理・環境・その他）(2) ADS の安全性（①交通ルール ②「設定された ODD の範囲内にあるかどうか確実に認識し、当該範囲内においてのみ」作動 ③運転者の意思で作動 ④制御系・センサ系の冗長性 ⑤L3: 介入警告、引継ぐまでのフォールバック、引継ぎの判別、引継がれない場合の MRM ⑥L4: MRM）(3) 保安基準の遵守 (4) HMI（L3: 作動状況、ドライバーモニタリング、引継ぎ要求、引継ぎの判別）(5) データ記録装置 (6) サイバー（OTA 前提）(7) 無人移動サービス (8) 安全性評価「シミュレーション、テストコース又は路上試験を適切に組み合わせた検証」(9) 使用過程の安全（ソフトウェア更新、保守）(10) 使用者への情報提供 | MLIT-GL §3–§4 |
| T-45 | 国内法令 | 車両法 第41条第2項（自動運行装置: 走行環境条件で「操縦に係る認知、予測、判断及び操作に係る能力の全部を代替する機能」と作動状態の記録装置）／保安基準 第48条第2項（告示の基準。概要 (1) 条件内で安全を妨げない (2) 条件外で作動しない (3) 条件を外れる前に引継ぎ警報、引継ぐまで安全運行、引継がれなければ安全に停止 (4) ドライバーモニタリング (5) サイバー、作動状態記録装置）／車両法 第99条の3（特定改造等の許可）／道交法 第75条の12・13（特定自動運行、許可基準 5 号）・第75条の16（計画変更の許可）／施行令 第27条（高速自動車国道 100 km/h、大型貨物等 90 km/h）。120 km/h は道交法 第22条第1項による標識指定区間・第27条の3（最低速度 50 km/h）／構造令 第5条（第1種第1級の車線 3.5 m、必要に応じ 3.75 m）／道交法 第2条22項（進行妨害）。細目告示の本文と R157・R185 との対応条文は【未確認】 | 車両法；保安基準；MLIT 報道発表 R2.3.31；道交法；施行令；構造令；JAMA4 §6.1.1 |

---

## 3. Part II — シナリオ空間（中核）

### 3.0 共通規則

- **3 外乱 + 故障 + 人 + ODD 境界。** JAMA／ISO 34502 の 3 外乱（交通 3.2、認識 3.3、車両運動 3.4）に、R185 が独立カテゴリにした failure（3.5）、ユーザーインタラクション（3.6）、ODD 境界（3.7）を加える。R185 §2.33–2.34 の nominal / critical / failure の各行へのタグは、どの節に属するかと独立に付ける。
- **タグ付けの規則。** NATM-MD/GL（2021/2023）では「react to a system failure」は critical に含まれていたが、GL-2024 と R185 は failure を第 3 カテゴリに分けた。故障中のカットインのように両方にまたがる行は、failure を主タグ、critical を副タグとする【推定】研究ノート sc_unece §1.3 の推論「タグ付けの規則を明示する必要」を具体化。
- **抽象度。** Functional / Abstract / Logical / Concrete の 4 階層（R185 §2.34.4–2.34.7、NATM-GL §27）。本章の行は Functional（一部は Logical のパラメータ）である。
- **相互作用の数。** JAMA の図23 は「2 つの車両間の相互作用」。3 台以上は §3.4.1.7 と Annex C（本書 S-HW-28/29、S-GR-30 以降）。

### 3.1 ODD 属性木（ISO 34503 / ASAM OpenODD YAML を日本の自専道で具体化）

属性名は OODD-B3（ISO 34503:2023 準拠の YAML）。ISO 本文の規範文言と数値境界との突合は【未確認】（ISO34503 プレビュー範囲外）。**「A社案」列（IN = ODD 内、OUT = ODD 外、COND = 条件付き）は本書が提案する設計値で、【推定】である**（値域と出典欄は事実）。「要論証」は UL4600 §2.2.2 に従い、除外がリスクを生まないことの論証が要る属性に ● を付ける。

| ID | 属性（OpenODD パス） | 日本の自専道での値域・事実 | A社案 | 要論証 | 関係行 | 出典 |
|---|---|---|---|---|---|---|
| ODD-01 | scenery_elements.zone.region_or_states | 日本。左側通行。追越車線は右側 | IN | — | 全行 | OODD-B3；施行令（cutin_regulation §5.1） |
| ODD-02 | zone_type.dynamic_zone（traffic_management_zone、mobile_work_zone） | 交通規制区間・移動規制 | COND | ● | S-HW-44, S-OD-06 | OODD-B3；R171-01 Annex 3 App.4 §2.1 |
| ODD-03 | zone_type.interference_zone（urban_canyon、overhead_wires、dense_foliage） | GNSS・電波の干渉域。JAMA の通信外乱の静的エンティティ（建物、樹木、トンネル、陸橋） | COND | — | S-PD-65〜66, S-FL-17 | OODD-B3；JAMA4 §3.4.2.13 図67 |
| ODD-04 | drivable_area_type: motorways_or_highways_or_interstates | 「pedestrians and cyclists are prohibited and which, by design, is equipped with a physical separation that divides the traffic moving in opposite directions」。JAMA の道路形状は本線（単路）・合流路・分岐路の 3 つ（交差路を除く） | IN | — | S-HW-01〜24 | R171-01 §2.27；R157-01 導入部；JAMA4 §3.4.1.2 |
| ODD-05 | drivable_area_type: slip_roads_or_off-ramps | 構成要素は本線、速度変更レーン、ランプウェイ、ノーズ・ビシニシティの 4 要素。パラメータは道路構造令に基づき各シナリオの厳しい値（表A-2 の数値は【未確認】）。R171 の system-initiated manoeuvre は slip road を含む Highway に限る | COND | ● | S-HW-09〜24, S-HW-56 | JAMA4 Annex A.1；R171-01 §5.3.7.2.4.10 |
| ODD-06 | drivable_area_type: primary / radial / distributor / minor_or_local / parking_space / shared_space | 一般道・駐車場 | OUT（§3.10 で拡張） | ● | S-OD-01, S-GR | OODD-B3；JAMA4 §3.4.1.2（駐車場は今後 Annex を追加予定） |
| ODD-07 | drivable_area_type_classification: with_active_traffic_management | 可変標識・車線信号（NATM ODD タグ「Variable lane signage」） | COND | — | S-HW-51, S-HW-52 | OODD-B3；NATM-MD Annex II S.3.B |
| ODD-08 | drivable_area_geometry.horizontal_plane（straight_lines、curves） | 設計速度 100 km/h で R = 460 m（暫定措置では 380 m。JAMA4 §3.4.3.4.1）。100 km/h ではウェットでも横加速度 0.11 G 未満になる R。R171 の試験線形は S 字（R787 と R374） | IN（R ≥ 460 m）／ COND（それ未満） | ● | S-VM-03, S-HW-30 | JAMA4 §3.3.3, §3.4.3.4.1；R171-01 Annex 4 §4.2.4.1 |
| ODD-09 | transverse_plane.transverse_plane_type（divided、undivided、pavements） | divided は Highway 定義の条件。undivided は R157 Annex 5 §5.3(f)「no longer divided」で ODD 外の扱い候補 | divided: IN ／ undivided: OUT | ● | S-OD-12 | OODD-B3；R157-01 Annex 5 §5.3(f) |
| ODD-10 | transverse_plane.superelevation_banking | 曲線部の片勾配（車体入力）。カント路は認識外乱の要因 | IN | — | S-VM-01, S-PD-20 | JAMA4 §3.4.3.1 図71；表26 |
| ODD-11 | longitudinal_plane（up-slope、down-slope、level_plane） | 縦断勾配（上り坂は後方、下り坂は前方に力）。縦断勾配で前後に死角（周辺位置 1, 2, 3, 5, 6, 8）。数値上限は【未確認】（表A-2） | IN | — | S-VM-02, S-PD-58 | JAMA4 §3.4.3.1, §3.4.2.10 |
| ODD-12 | drivable_area_lane_specification.lane_dimensions | 第1種第1級 3.5 m（必要に応じ 3.75 m）。狭幅員（CP_65 Small Lane Width、工事区間は CP_75 Narrow Construction Site Passage） | IN（3.25 m 以上などの下限は A社が申告）【推定】下限値は資料にない | ● | S-HW-44 | 構造令 第5条；AUTO-CP |
| ODD-13 | lane_marking（clear、blurred、no、temporary） | 区画線の摩耗・消失（R157 Annex 5 §5.3(d)「Faded/erased/hidden lane markings」）。舗装工事中で一時的に未舗装となった区画線のない道路（UL4600 §2.2.2 直後の EXAMPLE。Ed.1 では §2.2.3。Ed.3 の番号は【未確認】）。区画線の認識は R130 01 series Annex 3 | clear: IN ／ blurred: COND ／ no・temporary: OUT | ● | S-OD-08, S-PD-40 | OODD-B3；R157-01 Annex 5 §5.3(d)；UL4600 §2.2.2；R171-01 §5.3.7.2.5.3 |
| ODD-14 | lane_type（bus、traffic、cycle、tram、emergency、shared、other_special_purpose） | MRM の停止先候補: emergency lane、hard shoulder、beside the road、slowest lane、own lane。R171 の system-initiated LC は制限車線（バス・タクシー等）を避ける | traffic: IN ／ emergency: MRM 用 ／ cycle・tram: OUT | — | S-FL-31, S-FL-33 | R157-01 §2.28, §5.5.1；R171-01 §6.2.9.2.2 |
| ODD-15 | direction_of_travel（right-hand、left-hand） | left-hand。Safety Pool は「Convert Driving Side」で左右通行を変換できる | left-hand: IN | — | 全行 | OODD-B3；SP（database 頁） |
| ODD-16 | speed_limit | 高速自動車国道 100 km/h、標識で 120 km/h、大型貨物 90 km/h、最低 50 km/h。R157 は最高 130 km/h（60 超は MRM LC が条件）。R171 の HOR 保留は 130 km/h 以下 | IN（A社の申告最高速度以下） | — | 全行（F8） | 施行令 第27条（100 km/h、大型貨物等 90 km/h）・第27条の3（最低 50 km/h）；道交法 第22条第1項（120 km/h の標識指定）；R157-01 §5.2.3.1；R171-01 §5.5.4.2.6.5 |
| ODD-17 | drivable_area_signs（regulatory、warning、information ／ movable、fixed） | 制限速度標識（例 80→60）、反応が要る標識を 3 種以上（R157 Annex 6） | IN | — | S-HW-51 | OODD-B3；NATM S.3.A；R157-01 Annex 6 |
| ODD-18 | drivable_area_edge（line_markers、snowbanks、solid_barriers、temporary_line_marker、none） | R171 の境界の種類（区画線、道路端、片側線のみ）。ロードエッジの段差有無 | barriers・markers: IN ／ snowbanks: OUT ／ none: OUT | ● | S-PD-42, S-PD-43 | OODD-B3；R171-01 Annex 4 §4.2.5.1.1；JAMA4 表14–15 |
| ODD-19 | drivable_area_shoulder（paved or gravel、grass） | 路肩への MRM。路肩の幅が足りなければ区画線上での停止も可。路肩への LC では接近車を 80 km/h または速度差 40 km/h の低い方と仮定 | paved or gravel: IN（砂利路肩の扱いは A社が別途申告） | — | S-FL-33 | R157-01 §5.2.6.6.6, §5.2.6.7.3.2 |
| ODD-20 | drivable_area_surface.drivable_area_surface_type | アスファルト、コンクリート（材質は認識外乱の要因）。部分的な砂利で μ が急変 | asphalt・concrete: IN ／ gravel: OUT | — | S-VM-08, S-PD-22 | OODD-B3；JAMA4 §3.4.3.2.1, 表26 |
| ODD-21 | drivable_area_surface.drivable_area_surface_features.damages（cracks、potholes、ruts、swells） | 維持修繕の目標値以下（例: 轍 25 mm、段差 30 mm、ポットホール 20 cm）。段差 15 cm 以上は補修対象（認識外乱の範囲設定例）。表31 の数値は【未確認】 | 目標値以下: IN ／ 超過: COND | ● | S-VM-10〜13 | JAMA4 §3.3.3, §3.3.2 |
| ODD-22 | drivable_area_surface.drivable_area_included_surface_condition（wet、standing_water、icy、snow_on_surface、flooded、surface_contamination） | μ 0.3（ロック μ）以上が要件。雨量 20 mm/h 未満ではハイドロプレーニングが起きず μ 0.3。凍結・積雪は μ 0.2 以下で制御可能域外。冠水は「想定外の極端な環境」として除外 | wet: IN ／ standing_water: COND ／ icy・snow: OUT ／ flooded: OUT | ●（icy・snow・flooded） | S-VM-05〜09, S-OD-03 | JAMA4 §3.3.3, §3.4.3.4.3, §3.4.3.3.1；UL4600 §2.2.2（除外の論証義務）と直後の雪の EXAMPLE（Ed.1 では §2.2.4。Ed.3 の番号は【未確認】） |
| ODD-23 | junctions（intersection の grade_separated を含む） | 自専道に交差路は基本的に存在しない。PEGASUS は Autobahnkreuze（ジャンクション）と Auffahrten（流入路）を ODD から除外した（他に Baustellen、Mautstationen。PG-SB 表3）。合流部（ODD-05、S-HW-09〜16）は PEGASUS の評価範囲外。NATM S.4.a Interceptor は「only applicable for limited countries or regions」 | intersection: OUT ／ JCT（分岐+合流）: COND | ● | S-HW-55, EX-03 | JAMA4 §3.4.1.2；PG-SB 表3；NATM-MD Annex II |
| ODD-24 | basic_road_structures（building、streetlight、street_furniture、vegetation） | 路側の反射・遮蔽（ガードレール、防音壁、ラバーポール、ワイヤーロープ、看板、街路樹など） | IN | — | S-PD-25〜28 | OODD-B3；JAMA4 表26 |
| ODD-25 | special_structures（bridge、tunnel、toll_plaza、automatic_access_control_barrier、pedestrian_crossing、rail_crossing） | トンネル（GPS と自然光の喪失）、料金所、橋（横風、金属のつなぎ目）。歩行者横断・踏切は自専道にない | bridge・tunnel: IN ／ toll_plaza・barrier: COND ／ 横断・踏切: OUT | ●（toll） | S-HW-41, S-HW-53 | OODD-B3；NATM S.3.C, S.3.D；JAMA4 表26 |
| ODD-26 | temporary_drivable_area_structures（construction_site_detour、road_work、signage） | 工事のコーン（NATM S.3.E）、Long-Term Construction zone、Temporary lane ending（R171 App.4 で境界の扱いを申告） | COND | ● | S-HW-44, S-HW-45 | OODD-B3；NATM S.3.E；R171-01 Annex 3 App.4 §2.1 |
| ODD-27 | environmental_conditions.ambient_air_temperature | 数値範囲は資料になし【未確認】。気候・温度・粉塵・水・着氷の影響を解析（R157 Annex 4 §3.4.4.2）。カメラの CMOS とレンズの温度変化 | COND | — | S-PD-07 | R157-01 Annex 4 §3.4.4.2；JAMA4 表28 |
| ODD-28 | weather.wind（no_wind 〜 hurricane_force。YAML のコメントは ≥ 32.7 m/s、値は ≥ 32.6 m/s） | 横風 10 m/s 未満（速度規制なし）で走行を継続できること。できないなら ODD として定義（例「横風 5m/s 以上は不可」） | IN（< 10 m/s、または A社の宣言値未満） | ● | S-VM-04 | JAMA4 §3.3.3；OODD-B3 |
| ODD-29 | weather.rain（light < 2.5 / moderate 2.5–7.6 / heavy 7.6–50 / violent 50–100 / cloudburst > 100 mm/h） | 20 mm/h 未満でハイドロプレーニングなし。雨・少／多／巻き上げは認識外乱 | light・moderate: IN ／ heavy: COND ／ violent 以上: OUT | ● | S-VM-05, S-PD-32〜34 | OODD-B3；JAMA4 §3.4.3.4.3, 表26 |
| ODD-30 | weather.snowfall（light 視程 > 1 km / moderate 0.5–1 km / heavy < 0.5 km） | 雪・少／多（吹雪）／巻き上げは認識外乱。積雪路は車両運動で制御可能域外 | OUT | ● | S-OD-03 | OODD-B3；JAMA4 表26, §3.4.3.4.3；UL4600 §2.2.2（除外の論証義務）と直後の雪の EXAMPLE（Ed.1 では §2.2.4。Ed.3 の番号は【未確認】） |
| ODD-31 | particulates.type（sand、dust、smoke_and_pollution、volcanic_ash、water_spray、non-precipitating_water_droplets（mist/fog）、blowing_debris） | 視程 50 m 以下では通行止め（認識外乱の範囲設定例）。黄砂・PM2.5、霧・濃霧、水しぶき（CP_61 Gischt）、飛来物（種子類、大量の虫） | 濃霧・視程不足: OUT ／ その他: COND | ● | S-PD-30〜38 | OODD-B3；JAMA4 §3.3.2, 表26；AUTO-CP |
| ODD-32 | illumination（day ≥ 2000 lux / low_ambient 1–2000 / night ≤ 1 lux、streetlights、oncoming_vehicle_lights、elevation/position_of_the_sun） | R152/R131 の条件は 1000 lux 以上。逆光（西日）、対向車ヘッドライト、トンネル出入口の明暗変化。PEGASUS は低い太陽を実路で誘導 | IN（夜間は A社が申告） | — | S-PD-39〜, S-HW-53 | OODD-B3；R152 §5.2.1.4；R131 §5.2.1.4；JAMA4 表28；PG-M p.9 |
| ODD-33 | connectivity（V2V / V2I / V2N、cellular、positioning: GPS / QZSS ほか） | GNSS の途絶・誤認。PEGASUS の起動禁止条件「keine Verkehrs-, Karten- oder GNSS-Daten verfügbar」 | 依存の有無を A社が宣言 | — | S-FL-16〜19 | OODD-B3；JAMA4 §3.4.2.14 図68；PG-SB 表3 |
| ODD-34 | dynamic_elements.traffic_agents.agent_type: motor_vehicle | 乗用車、バス、トラック、トレーラー牽引車、特殊車両など（ISO 34504 §4.4.4.1 の vehicle タグ 24 種）。二輪車（motorcycle）は ISO 34504 では cyclist の下位タグ | IN | — | S-HW 全般 | OODD-B3；ISO34504 §4.4.4.1 |
| ODD-35 | traffic_agents（vulnerable_road_users、non-motor_vehicle、animals） | 自専道は歩行者・自転車が禁止だが、故障車の傍らの人、作業員、動物は合理的に予見可能。「Unsafe behaviours of other road users … if reasonably foreseeable within the appropriate ODD— should be included」 | IN（予見可能な事象として） | ● | S-HW-36, S-HW-37 | ISO34504 §4.4.4.1；NATM-GL §23；R185 Annex 7 §2.3.2 |
| ODD-36 | presence_of_special_vehicles（ambulances、police_vehicles、work_vehicles） | 緊急車両の接近、緊急車両用の通路 | IN | — | S-HW-39 | OODD-B3；R157-01 Annex 5 §5.3(c), §5.2.1.2 |
| ODD-37 | 交通量（OpenODD には明示の属性なし） | Free flow ／ lightly congested（平均 > 55 km/h）／ heavily congested（平均 15〜55 km/h）。「reasonably expected traffic level and composition」 | IN | — | S-HW-25, S-HW-26 | R157-01 Annex 6 §2.3–2.5；GL-2024 Annex 3 §16 |
| ODD-38 | dynamic_elements.subject_vehicle（pre_defined_routes、weight） | 総重量・重量バランス（車両運動）、不均一な荷重による傾斜（認識）、外部積載（R185 §7.3.2.10）。ISO 34503 §11.2 の他の項目は【未確認】 | COND | — | S-VM-16, S-PD-01 | OODD-B3；JAMA4 §1.4.3；R185 §7.3.2.10 |
| ODD-39 | 地理・時間（geofence、都市部・山間部、時間帯） | MLIT-GL (1) の地理・環境条件。季節影響（葉の増減、太陽角、季節的な行動パターン、季節行事） | 申告 | — | S-OD | MLIT-GL (1)；K-L109（UL4600 §8.2.2 の例。2022 年時点の版） |
| ODD-40 | 道路イベント（accidents、congestion、road works） | R171 Annex 3 App.3 の Road events。SGO の「先行する交通事象」 | COND | ● | S-HW-45 | R171-01 Annex 3 App.3；SGO |
| ODD-41 | 気象による規制（速度規制・通行止め・チェーン規制） | JAMA は「日本の自動車専用道路における気象状況に対する速度規制例」の表を持つが数値は【未確認】。チェーン装着は周期的振動としてカメラの要因 | COND | ● | S-OD-03, S-PD-04 | JAMA4 §3.3.3, 表28 |
| ODD-42 | 地震・災害時の通行止め・緊急停止要請 | 資料になし。JAMA は「想定外の極端な環境（冠水、災害級の暴風雨など）」を除外しているが、地震は記載がない | OUT | ● | S-OD-15 | 【推定】日本の自専道で起こりうる ODD exit で、UL4600 §2.2.2 の「除外にも論証義務」を適用 |
| ODD-43 | 対面通行区間（暫定 2 車線など） | 資料になし。R157/R171 の Highway 定義は「physical separation」を要件とするため、分離のない区間は定義から外れる | OUT | ● | S-OD-12 | 【推定】Highway 定義（R171-01 §2.27、R157-01）と ODD-09 からの導出。区間の実在と扱いは A社が確認 |

**ODD の書式**: INCLUDE / EXCLUDE / CONDITIONAL IF / MODE（Permissive / Restrictive / Default）、範囲指定 `[1:4]`（SP odd-documentation、SP creating-an-odd-definition。ISO 34503 §12.2・§12.4 は見出しのみ確認し、本文は【未確認】）。ODD 条件と ADS の能力は区別する（「An ADS may be designed to manage transient changes … where such transient changes do not represent an ODD exit」GL-2024 脚注19）。

### 3.2 交通外乱（自専道）の統合カタログ

**列の意味**

| 列 | 内容 |
|---|---|
| JAMA | JAMA4 図23 の No。高速道路 24 件は SAKURA-DB の FY24 実装リストから No.42・52 を除いたものと JARI-2024 の「24」を突き合わせた研究ノートの推論で、Ver3.0 の Fig.3 原図とは未照合【未確認】。各セルの具体的な意味（どの車がどう動くか）も図の絵柄からの読み取りで【未確認】。SAKURA-DB の番号は Ver3.0 の 58 パターンの番号で、Ver4.0 図23 と同じ番号体系であることは【未確認】（Ver1.0 は別の番号体系） |
| PG | PEGASUS の安全関連論理シナリオ 9 型（PG-SB 表5: A 低速の先行車 / B 低速で割り込む車 / C 追い越して割り込む車 / D 低速で幅寄せ / E 横並びで幅寄せ / F 追い越しながら幅寄せ / G 相対的に遅れる追突車 / H 後方に割り込む追突車 / I 後方からの追突車）。**対応付けは衝突部位 × 初期位置 × 経路の定義からの【推定】** |
| NATM | NATM-MD Annex II / GL-2024 Annex 4 App.1 の ID。**JAMA との対応は名称からの【推定】**。NATM の「24 functional scenarios」の個別名称は図中のみで【未確認】 |
| R157 | R157-01 Annex 5 の試験 §（4.1–4.8）と §5.3 |
| R171 | R171-01 Annex 4 の試験 §（4.2.5.x）と Annex 3 App.4 |
| SP | Safety Pool の該当セット候補。「Ready-made sets for UN R157, LSAD and DCAS」があるが、収録シナリオはログインが必要で【未確認】。記号 SP-R157 / SP-DCAS |
| パラメータ・予見可能範囲 | JAMA4 表35 の記号（Ve0、Vo0、Vf0、dx0、dy0、dy0_f、dx0_f、dfy、doy、dox、Vy、Gx_max、dG/dt、車線数、車線幅）と既知の範囲 |
| 期待値クラス規則 | 提案書 §5.5 のクラス（preventable_r157 / cc_driver / unpreventable）。自車が Initiator の行は、本書が追加する **initiator** クラス（判定は「進行妨害とならない余裕」と規則値。JAMA4 §6.1.1）【推定】提案書のクラスが Responder 前提のため |
| 指標 | クリティカリティ指標（PG-SB S.20, S.91, S.100–101, S.115; R157-01 §5.2.5.2, Annex 3）。WTTC の閾値は 1 s 以上を推奨（PG-SB S.91） |

#### 3.2.1 JAMA 高速道路 24 シナリオ（背骨）

| ID | JAMA | 機能シナリオ | PG | NATM | R157 | R171 | SP | パラメータ・予見可能範囲 | 期待値クラス規則 | 指標 | 出典 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S-HW-01 | No1 | 本線・自車レーンキープ・後続車の接近／加速 | I | —（S.1.1.a の nominal に背景として） | 4.6.4（後方 PTW の検知範囲） | — | SP-R157 | Ve0、後続車の速度と ac、dx0 | 防止可能境界は資料になし【未確認】。自車は衝突を起こさない（R185 §6.1.2.1）、不要な制動をしない（Annex 6 §7.3.3「Phantom-breaks」） | TTC（後方）、THW | JAMA4 図23；PG-SB 表5；R157-01 Annex 5 §4.6.4, Annex 6 §7.3.3 |
| S-HW-02 | No2 | 本線・LK・先行車の減速 | A | S.2.2.g, S.2.2.h | 4.3（全速度域、乗用車と PTW、変動速度、直線とカーブ、先行車の横位置、**平均 6 m/s² 以上で停止まで**） | 4.2.5.2.4（50 km/h 追従、4 m/s²）、4.2.5.2.3（速度差 50 km/h） | SP-R157 / SP-DCAS | Ve0、Vo0、dx0、Gx_max、dG/dt。C&C: 危険判断 0.4 s、「-1.0G 以下の急減速、もしくは停止車両に対して衝突回避可能」、追従 THW 2.0 s。60 km/h 以下では Preventable Boundary が現れない | cc_driver（PM1/PM2 で回避可能）／ unpreventable | TTC、THW、TTB、必要減速度、DTC | JAMA4 §6.3.3, §6.4.3；R157-01 Annex 3 §2.2, Annex 5 §4.3；R171-01 Annex 4 §4.2.5.2.3–.4 |
| S-HW-03 | No4 | 本線・LK・隣接車のカットイン | B（相手が速い場合は C → F2 で別クラス） | S.2.2.I | 4.4（TTC・距離・相対速度、回避可能と不可能、定速・加速・減速、横速度・横加速度、乗用車と PTW） | 4.2.5.2.6（Type 1: 50/10 km/h TTC 0 s、Type 2: 120/70 km/h TTC 1.5 s、経路偏差 ±0.2 m） | SP-R157 / SP-DCAS | 抽出条件: 相手が遅い、dx0 ≤ 100 m、Vy が 0 から単調増減して 0 に戻る、隣接車線から自車線へ、間に他車なし。Vy 0.17–1.8 m/s（3σ、n = 911）、dy0 = 1.6 m、0.375 m / 0.72 m / TTC 2.0 s。Ve0−Vo0 の上限は Ve0 依存（境界数値は【未確認】）。日本（本書の推奨【推定】、施行令の最高・最低速度から）: Ve0 50–120 km/h、Vo0 50–100 km/h | preventable_r157（§5.2.5.2 (a)(b)(c)）／ cc_driver ／ unpreventable（§5.2.5.4: 制御戦略を不当に切り替えない）。F1–F15 で無効を除外 | TTC_LaneIntrusion > v_rel/12 + 0.35 s、WTTC、THW、Time-to-Steer、CI = v²/TTC、PFS/CFS | JAMA4 §5.2, §6.3.1, §6.4.1；R157-01 §5.2.5.2, Annex 3, Annex 5 §4.4, App.1；R171-01 Annex 4 §4.2.5.2.6；cutin_regulation §5.3 |
| S-HW-04 | No5 | 本線・LK・先行車のカットアウトと先々行車（+1） | A + 動的遮蔽（テンプレート） | S.2.2.J（(b) on highway lanes） | 4.5（静止乗用車、PTW、静止歩行者、blocked lane、連続障害物） | 4.2.5.2.5（VUT 70 / 先行 50 km/h、TTC 3 s、1.5 m/s²、LC 長 44 m、旋回半径 130 m、±0.2 m、ウインカーなし） | SP-R157 / SP-DCAS | dx0、dx0_f、Vf0、ac_f、dfy、doy、dox。判断条件はカットインと同じ。先々行車を危険と判断するまで 0.4 s。対象は「全ての減速（停止）車」（故障、渋滞末尾など） | cc_driver ／ unpreventable | TTC（+1 車）、必要減速度、DTC | JAMA4 §6.3.2, §6.4.2；PG-SB S.64–66 図22；R157-01 Annex 5 §4.5；R171-01 Annex 4 §4.2.5.2.5 |
| S-HW-05 | No9 | 本線・自車 LC・目標車線の後方車（加速） | I／F | S.2.1.A | 4.7(a)(c)(d)（後方接近車で不可、等速の後続車で不可） | 4.2.5.1.2(b)、4.2.5.1.3(b) | SP-R157 / SP-DCAS | 接近車なしの仮定: R157「allowed maximum speed + 30km/h or 160km/h, whichever is lower」（§5.2.6.7.2.2）／ R171 driver-initiated「allowed maximum speed or 130 km/h, whichever is lower」（§6.2.4.2(b)）、driver-confirmed・system-initiated「allowed maximum speed + 10% or 130 km/h, whichever is lower」（§6.2.9.1.2、§6.2.9.2.1）。接近車を 3.0 m/s² を超えて減速させない、後続車の 1.0 s 走行分以上の距離 | initiator（R157 §5.2.6.7.2.1–.3、R171 §6.2.4.1 を満たさなければ LCP を開始しない・中止して戻る） | 後続車の必要減速度、THW（後方） | JAMA4 §6.1.1；R157-01 §5.2.6.7.2, Annex 5 §4.7；R171-01 §6.2.4.1, §6.2.4.2, §6.2.9.1.2, §6.2.9.2.1 |
| S-HW-06 | No10 | 本線・自車 LC・目標車線の前方車（減速） | A（LC 後） | S.2.1.D（occupied lane） | 4.7(b) | 4.2.5.1.2、Extended（先行車あり） | SP-R157 / SP-DCAS | LC 中の減速は 2 m/s² 以下（衝突回避と MRM を除く）、完了後 2 s は減速率を上げない | initiator | TTC、THW（LC 後） | R157-01 §5.2.6.7.4–.6 |
| S-HW-07 | No12 | 本線・自車 LC 中に他車も LC（同じ空間） | E／F | — | 4.7(g)「reacts to another vehicle that starts changing into the same space within the target lane」 | 4.2.5.1.2.2.1(d)、Table A4/1 | SP-R157 / SP-DCAS | 周辺車両が前方・後方・横方向にいる場合、車線数による経路差を展開（JAMA 図24） | initiator（「not cause a collision with another vehicle changing into the target lane on a conflicting trajectory」、PVPA でウインカー判定不能なら LCM を開始しない） | 横方向 TTC、側方距離 | JAMA4 §3.4.1.5 図24；R157-01 §5.2.6.6.5.1–.2, Annex 5 §4.7(g)；R171-01 Annex 4 §4.2.5.1.2 |
| S-HW-08 | No13 | 本線・LC 先で他車が LC（2 車線先から、vcy） | C／E | — | 4.7(g) | (d) | SP-R157 | 「no other vehicle in the second to next lane expected to change lanes on a conflicting trajectory」 | initiator | 横方向 TTC | R157-01 §5.2.6.6.2 |
| S-HW-09 | No17 | 合流部・LK・後続車の接近 | I | — | — | — | SP-R157 | No1 に加えて速度変更レーンの道路パラメータ（表A-2【未確認】） | No1 と同じ | TTC（後方） | JAMA4 図23, Annex A.1 |
| S-HW-10 | No18 | 合流部・LK・先行車の減速（合流待ちの減速など） | A | S.2.2.g | 4.3 | 4.2.5.2.4 | SP-R157 | No2 と同じ + 合流部の形状 | cc_driver ／ unpreventable | TTC、THW | JAMA4 図23 |
| S-HW-11 | No20 | 合流部・LK・合流車のカットイン | B | （B-1-b は自車側の合流） | 4.4 | 4.2.5.2.6 | SP-R157 | No4 と同じ + 合流車線からの横速度。合流の譲り合い違反（CP_169 Missachtung des Reißverschlussverfahrens）、CP_314 Auffahren auf die Autobahn | preventable_r157 ／ cc_driver ／ unpreventable | No4 と同じ | JAMA4 図23；R157-01 Annex 6（合流車線からの合流 M）；AUTO-CP；W-SR #32 |
| S-HW-12 | No21 | 合流部・LK・カットアウト（+1） | A + 遮蔽 | S.2.2.J | 4.5 | 4.2.5.2.5 | SP-R157 | No5 と同じ | cc_driver ／ unpreventable | No5 と同じ | JAMA4 図23 |
| S-HW-13 | No23 | 合流部・自車 LC（本線への合流を含む）・目標車線の後方車 | I／F | B-1-b Merging at highway entry（「No description provided」） | 4.7 | 4.2.5.1.3 | SP-R157 | 合流部・分岐部の後続車は PVPA 規定の例外。本線合流は R157 Annex 6 で M | initiator | 後続車の必要減速度 | JAMA4 図23；NATM-MD Annex II B-1-b；R157-01 §5.2.6.6.5.1.2, Annex 6；W-SR #2 |
| S-HW-14 | No24 | 合流部・自車 LC・目標車線の前方車 | A | S.2.1.D | 4.7(b) | 4.2.5.1.3 | SP-R157 | No10 と同じ | initiator | TTC | JAMA4 図23 |
| S-HW-15 | No26 | 合流部・自車 LC 中に他車も LC | E／F | — | 4.7(g) | (d) | SP-R157 | No12 と同じ | initiator | 横方向 TTC | JAMA4 図23 |
| S-HW-16 | No27 | 合流部・LC 先で他車が LC | C／E | — | 4.7(g) | (d) | SP-R157 | No13 と同じ | initiator | 横方向 TTC | JAMA4 図23 |
| S-HW-17 | No29 | 分岐部・LK・後続車の接近 | I | — | — | — | SP-R157 | No1 + 分岐部の形状 | No1 と同じ | TTC（後方） | JAMA4 図23 |
| S-HW-18 | No30 | 分岐部・LK・先行車の減速（出口へ向かう減速） | A | S.2.2.g | 4.3 | 4.2.5.2.4 | SP-R157 | No2 と同じ | cc_driver ／ unpreventable | TTC、THW | JAMA4 図23 |
| S-HW-19 | No32 | 分岐部・LK・カットイン | B | S.2.2.I | 4.4 | 4.2.5.2.6 | SP-R157 | No4 と同じ | preventable_r157 ／ cc_driver ／ unpreventable | No4 と同じ | JAMA4 図23 |
| S-HW-20 | No33 | 分岐部・LK・カットアウト（出口へ） | A + 遮蔽 | S.2.2.J（(a) to highway exit） | 4.5 | 4.2.5.2.5 | SP-R157 | No5 と同じ。R157 Annex 6「Cut-out（高速出口など、M）」 | cc_driver ／ unpreventable | No5 と同じ | JAMA4 図23；NATM-MD Annex II B-2-f；R157-01 Annex 6 |
| S-HW-21 | No35 | 分岐部・自車 LC（出口への車線変更を含む）・後方車 | I／F | — | 4.7 | 4.2.5.1.3 | SP-R157 | No9 と同じ。分岐部の後続車は PVPA 例外 | initiator | 後続車の必要減速度 | JAMA4 図23；R157-01 §5.2.6.6.5.1.2 |
| S-HW-22 | No36 | 分岐部・自車 LC・前方車 | A | — | 4.7(b) | 4.2.5.1.3 | SP-R157 | No10 と同じ | initiator | TTC | JAMA4 図23 |
| S-HW-23 | No38 | 分岐部・自車 LC 中に他車も LC | E／F | — | 4.7(g) | (d) | SP-R157 | No12 と同じ | initiator | 横方向 TTC | JAMA4 図23 |
| S-HW-24 | No39 | 分岐部・LC 先で他車が LC | C／E | — | 4.7(g) | (d) | SP-R157 | No13 と同じ | initiator | 横方向 TTC | JAMA4 図23 |

**24 件に共通の掛け算**: 各行は他車の位置（前方・後方・横）と車線数で展開する（JAMA4 §3.4.1.5 図24）。左右からの侵入は同じ振る舞いとして扱う（同 §3.4.1.5）。ロジカルシナリオの因子は「initial speed of ego vehicle, size, initial position, initial speed, acceleration of other vehicles/objects), perception factor (e.g. weather, brightness, blind spot, false positive factor, blinkers of other vehicles) and vehicle stability factors (e.g. curve, slope, road surface μ, wind, etc.)」（NATM-MD Annex II §IV）。他車の種別は乗用車と PTW（R157 Annex 5 §4.3–4.4）、HDV（R157 Annex 6 で M）。

#### 3.2.2 JAMA の 24 件に入らない高速道路のケース

| ID | 機能シナリオ | PG | NATM | R157 | R171 | SP | パラメータ・範囲 | 期待値クラス規則 | 指標 | 出典 |
|---|---|---|---|---|---|---|---|---|---|---|
| S-HW-25 | 渋滞末尾への接近 | A | S.2.2.h | 4.3、Annex 6「stop&go への接近（初速を変えて 10 回以上、M）」 | 4.2.5.2.1–.3 | SP-R157 | PEGASUS の論理例: 車線幅 2–4 m、R 0.6–0.9 km、標識位置 0–200 m、渋滞末尾 10–200 m、渋滞速度 0–30 km/h、自車距離 50–300 m、自車速度 80–130 km/h、気温 10–40 °C、雨滴径 20–100 µm、雨 0.1–10 mm/h | cc_driver ／ unpreventable | TTC、必要減速度 | PG-SY slide 20；PG-SB S.69；R157-01 Annex 6；AUTO-CP CP_288 |
| S-HW-26 | 渋滞内の stop&go 追従と低速カットイン | A／B | S.2.2.g | 4.3 | 4.2.5.2.6 Type 1（50/10 km/h、TTC 0 s） | SP-R157 | heavily congested（平均 15〜55 km/h）、R171 Type 1 | No2 / No4 と同じ | THW、TTC | R157-01 Annex 6 §2.4–2.5；R171-01 Annex 4；W-SR #7 |
| S-HW-27 | カットアウト後に停止車・落下物が現れる（遮蔽） | A + 動的遮蔽 | S.2.2.J | 4.5 | 4.2.5.2.5 | SP-R157 | カットアウト先の停止車には「故障、渋滞末尾など」。遮蔽は導出量（6LM は actor 依存の遮蔽を層に含めない） | cc_driver ／ unpreventable | TTC（出現時点）、可視時間 | JAMA4 §6.3.2；PG-SB 図22；6LM §IV-E |
| S-HW-28 | 複数の challenger（例: 側方の幅寄せと追突が同時） | 複合 | — | 4.2(g)（ALKS→PTW→car の連続障害物） | — | — | 時間関係を保存する。回避領域へのカットイン（Annex C） | 個別クラスの組合せ（自動判定できない場合は専門家判断）【推定】PG-SB BSA Stufe 3 の扱いから | 個別指標 | PG-SB S.64–66, S.138；JAMA4 §3.4.1.7, Annex C |
| S-HW-29 | 作用連鎖（2 台前の急制動が先行車を challenger に変える） | A（連鎖） | — | 4.3 | — | — | Vf0、dx0_f、ac_f（JAMA 表35） | cc_driver ／ unpreventable | TTC（先行・先々行） | PG-SB S.64–66；JAMA4 表35 |
| S-HW-30 | 車線内の静止車両（直線・カーブ） | A | S.2.2.e | 4.2(a)(h) | 4.2.5.2.1（オフセット 0.5 m 以下、反応の 4 s 以上前から）、4.2.5.2.2（カーブ） | SP-R157 / SP-DCAS | 自車速度は最高速度まで。App.4 の申告（5 m/s² 以下で回避できる最高速度） | cc_driver ／ unpreventable | TTC、必要減速度 | R157-01 Annex 5 §4.2；R171-01 Annex 4, Annex 3 App.4 §1；W-SR #8 |
| S-HW-31 | 部分的に車線にかかる静止物・車線内回避 | — | S.2.2.e | 4.2(f) | 4.2.5.2.15（non-highway 環境の試験。App.4 §4。道路端側に 50% オーバーラップ、隣接車線の対向車 30 km/h 以上）。自専道の ODD には直接対応しない | SP-R157 | 一部はみ出しての回避は 1.0 m/s² 以下、1.0 m を超えて越えるなら目標車線の評価 | cc_driver（制動）。回避操舵は Initiator 判定を伴う【推定】JAMA がステアリング回避を二次衝突リスクのため将来課題とするため | 側方距離、TTC | R157-01 §5.2.1.3, Annex 5 §4.2(f)；R171-01 Annex 4 §4.2.5.2.15；JAMA4 §6.1.2 |
| S-HW-32 | 静止 PTW・連続する障害物 | A | S.2.2.e | 4.2(b)(g)、4.5(b)(e) | — | SP-R157 | PTW の幅と RCS（低 RCS は CP_220） | cc_driver ／ unpreventable | TTC | R157-01 Annex 5 §4.2, §4.5 |
| S-HW-33 | 通過可能物（マンホール蓋など）での誤制動 | — | S.2.2.f（試験パラメータに「false positive」） | 4.8（先行車なし / 乗用車 / PTW。5 m/s² 超の制動をしない） | — | SP-R157 | 金属物（CP_217、CP_218 Gullydeckel）、R131 の誤作動試験（4.5 m 間隔の 2 台の静止車の間を 50 km/h で通過） | 誤作動しない（5 m/s² 超の制動なし） | 最大減速度 | NATM-MD Annex II B-2-b；R157-01 Annex 5 §4.8；R131 §6.10；AUTO-CP |
| S-HW-34 | 路上の落下物・debris（静止） | — | S.2.2.e | 4.2(e) | — | — | 落下物の種類: 段ボール、タイヤ、ブルーシート、絨毯、反射材、金属、ガラス、透明素材、LED 式発煙筒、ビニール袋。車両部品（CP_327）、積荷・ごみ（CP_10） | cc_driver（停止物と同じ）／ 通過可能なら S-HW-33 | TTC | R185 Annex 7 Table 1（Debris: Static in lane）；JAMA4 表29；AUTO-CP；SGO（落下物） |
| S-HW-35 | 落下中・飛来中の物体（積荷の落下、LKW 屋根の氷板、飛散するシート） | — | — | — | — | — | 「転がる・飛ぶ速さと向き」、moving obstacle（「blowing debris like a tumbleweed or a plastic tarp」）、CP_254 Eisplatten auf LKW Dach、CP_281 Insecured Load Of Non-Ego-TP。落下しそうな貨物を積んだ前走車は JAMA では Pre-critical（一律評価の対象外） | 出現後は cc_driver ／ unpreventable。予測挙動は競争領域（JAMA）だが R185 では §6.1.2.2(a) リスクの予見 | TTC（出現時点） | JAMA4 表29, §1.3；ISO34504 §4.4.4.1 NOTE 3；AUTO-CP；R185 §6.1.2.2 |
| S-HW-36 | 動物（車線内静止・横断・路肩） | — | edge case「unexpected animal type on a highway」 | — | — | — | 小 < 0.5 m、大 > 1 m（ISO 34504）。動物の体勢、速度、鳥（画角上方）、小型で速い動物 | cc_driver ／ unpreventable | TTC | R185 Annex 7 Table 1；NATM-MD Annex I（edge case）；ISO34504 §4.4.4.1 NOTE 5；JAMA4 表29；AUTO-CP CP_83；W-SR #35 |
| S-HW-37 | 高速道路上の歩行者・作業員（静止、横断、故障車の傍ら） | — | S.2.2.e（VRU を含む） | 4.2(c)(d)、§5.3(h)（横断 5 km/h、自車 60 km/h 超）、4.5(c)、4.6 | — | SP-R157 | 「motorists on the roadside (e.g. person next to stranded vehicle, changing tire)」、road-works crew、police officer on foot | cc_driver ／ unpreventable。VRU は厳しい基準（W-CAT） | TTC、側方距離 | R157-01 Annex 5 §4.2, §5.3(h)；ISO34504 §4.4.4.1；NATM-GL §23；W-SR #27 |
| S-HW-38 | 逆走車（対向） | — | S.5.a（Critical。「whether this kind of scenarios should be covered should be discussed」） | §5.3(g) | — | — | 「strategies to react … with the aim of mitigating the effects」。CP_98 Falschfahrer | unpreventable が中心（緩和）。予見可能な違反として選定対象 | TTC（対向） | R157-01 §5.2.8, Annex 5 §5.3(g)；NATM-GL §23；AUTO-CP；SGO（Traveling Wrong Way） |
| S-HW-39 | 緊急車両の接近・緊急車両用の通路 | — | — | §5.3(c)、Annex 6（緊急車両の接近、R） | — | — | 意図的な区画線越え（緊急車両用の通路）。CP_117、CP_170 Blaulicht und Sirene、CP_291 Rescue alley formed on wrong side | nominal（R185 §6.1.2.5 の対応） | 側方距離、譲り時間 | R185 §6.1.2.5；R157-01 §5.2.1.2, Annex 5 §5.3(c), Annex 6；AUTO-CP；W-SR #24 |
| S-HW-40 | 交通誘導員・警察・作業員の指示 | — | — | §5.3(e) | — | — | 「Emergency/Service personnel directing traffic」。person directing traffic。手信号の誤解釈（CP_41） | nominal（R185 §6.1.2.11 road safety agent の指示） | — | R157-01 Annex 5 §5.3(e)；R185 §6.1.2.11；ISO34504；AUTO-CP；W-SR #20–21 |
| S-HW-41 | 料金所・ETC ゲート | — | S.3.D（ODD タグ「Toll booth」） | Annex 6（Toll station、R） | App.4 §2.1（Toll station を境界として申告）、§5.3.7.2.5.3.1 | — | PEGASUS は Mautstationen を ODD から除外。CP_319 Mautstelle。automatic_access_control_barrier | ODD 境界なら S-OD の扱い。ODD 内なら nominal | — | NATM-MD Annex II；R157-01 Annex 6；R171-01 Annex 3 App.4；PG-SB 表3；OODD-B3 |
| S-HW-42 | 車線終端・車線減少での合流 | B（相手側）／ 自車 Initiator | B-1-c Merging at lane end（「No description provided」） | Annex 6（終端車線からの合流、終端車線での合流） | App.4（Permanent lane ending）、§5.3.7.2.5.3.1（lane reductions） | SP-R157 | CP_315 Merging at lane end。R171 §6.1.2.1「detect situations where the current lane of travel merges into another lane」 | initiator（自車が合流）／ No4 系（相手が合流） | THW、TTC | NATM-MD Annex II；R157-01 Annex 6；R171-01 §6.1.2.1, App.4；AUTO-CP |
| S-HW-43 | 織り込み区間（合流と分岐が近接し、交差する車線変更が重なる） | C／E／F | — | 4.7(g) | — | — | 資料に独立の記述なし。JAMA の合流・分岐の行（No17–40）と S-HW-07/08 の組合せで表す | initiator と No4 系の組合せ | 横方向 TTC | 【推定】日本の自専道のインターチェンジ・JCT 近傍で起こる構造。JAMA の道路形状（合流・分岐）と R157 4.7(g) の組合せとして導出 |
| S-HW-44 | 工事区間・車線規制（長期・移動規制・コーン・狭幅員・仮設の対向車線） | — | S.3.E（Conventional obstacles） | Annex 6（Work zone、閉鎖車線への反応、R） | App.4（Long-Term Construction zone、Temporary lane ending）、§5.3.7.2.5.3.1（work zones、lane closures） | — | CP_63 Lane Closure、CP_75 Narrow Construction Site Passage、CP_76 Temporary Opposite Lane、CP_74 工事残骸、CP_77 手動の交通整理。PEGASUS は Baustellen を ODD から除外 | ODD 境界（S-OD-06）または nominal | 側方距離 | NATM-MD Annex II；R157-01 Annex 6；R171-01 App.4；AUTO-CP；PG-SB 表3；R152 Annex 3 App.2 #4 |
| S-HW-45 | 故障車・事故現場による一時的な車線閉塞 | A | S.2.2.e | 4.2(e) blocked lane | App.4（Temporary lane ending (broken down car)） | — | CP_85 Immobilized Vehicle、CP_24 Accident Site、CP_84 Unprotected Accident Site。SGO の「先行する交通事象（救急活動、事故、故障車、落下物）」 | cc_driver ／ unpreventable、または ODD 境界 | TTC | R171-01 App.4；R157-01 Annex 5 §4.2(e)；AUTO-CP；SGO；W-SR Appendix B（故障車） |
| S-HW-46 | 側方の並走・幅寄せ | D／E／F | — | 4.1(d)（隣接車線の近接並走） | — | SP-R157 | ESF の (a)(i)「Drifting towards the path of the subject vehicle」 | cc_driver（縦方向制動）。横方向回避は【推定】JAMA がブレーキ回避を先に扱うため | 側方距離、側方 TTC | PG-SB 表5；R157-01 Annex 5 §4.1(d), Annex 6；R79 §2.3.4.3 |
| S-HW-47 | 先行車のスワービング（車線内ふらつき） | A | S.2.2.K（「lateral speed of other vehicle」） | 4.1(c) | — | SP-R157 | 0.375 m 以内は通常のふらつき（50%ile 0.75 m、95%ile 1.59 m、99%ile 2.02 m、n = 5244） | 誤ってカットインと判定しない／ 0.375 m 超はカットイン扱い | 横偏差 | NATM-MD Annex II B-2-g；R157-01 Annex 5 §4.1(c)；JAMA4 Figure 102 |
| S-HW-48 | 二輪車（車線内の同一車線併走、すり抜け、後方からの接近、PTW 先行） | A／B／D／E【推定】 | — | 4.3(b)、4.4(d)、4.6（前方・側方・後方の検知範囲 9 m） | App.4 §3（二輪車に応答できる距離） | SP-R157 | JAMA4 Annex B（[L][R]）の (a)–(g)（各国法規に依存）。すり抜け（K-L109 の特殊な道路利用者）、CP_100 Non-Ego-TP Drängelnder Motorradfahrer（割り込む二輪車） | No2 / No4 / initiator と同じ | 側方距離 | JAMA4 Annex B；R157-01 Annex 5 §4.6；R171-01 Annex 3 App.4 §3；K-L109；AUTO-CP |
| S-HW-49 | 大型車（HDV）の先行・隣接 | A | — | — | — | — | Annex 6 で HDV の先行車は M。大型車が位置 1/3/4 にいるときの死角（S-PD-55〜57） | No2 / No4 と同じ | TTC、THW | R157-01 Annex 6；JAMA4 §3.4.2.8 |
| S-HW-50 | 本線上で後退する車両・U ターン（違反） | — | — | — | — | — | W-SR Appendix B に「後退する他車」。CP_110 Illegitimate U-turn。JAMA は U ターン列を自専道で除外 | unpreventable が中心【推定】予見可能な違反（NATM-GL §23）として残す | TTC | W-SR Appendix B；AUTO-CP；NATM-GL §23 |
| S-HW-51 | 制限速度の変化・可変速度標識 | — | S.3.A（例 80→60 kph） | Annex 6（制限速度の遵守、60 km/h 超での繰り返し変化、反応が要る標識 3 種以上、M） | 4.3（Speed limit assistance、§5.3.7.4） | — | 標識の国・地域差、LED の点滅（JAMA 表29） | nominal（規則遵守） | 速度超過量 | NATM-MD Annex II；R157-01 Annex 6；R171-01 Table A4/1；W-SR #1 |
| S-HW-52 | 車線信号・車線運用の可変（車線閉鎖の矢印、路肩の一時開放） | — | S.3.B（ODD タグ「Variable lane signage」） | §5.3(b) Traffic lights | — | — | 目標車線には「一時的に開放された路肩」を含む | nominal | — | NATM-MD Annex II；R157-01 §5.2.6.5.1(b), Annex 5 §5.3(b) |
| S-HW-53 | トンネル（GNSS と自然光の喪失、出入口の明暗） | — | S.3.C（「ego velocity, light conditions」） | Annex 6（Tunnel、R） | — | — | CP_67 Tunnel、CP_19 明暗の変化 | nominal（知覚・測位の劣化は S-PD / S-FL） | — | NATM-MD Annex II；R157-01 Annex 6；AUTO-CP |
| S-HW-54 | Y 字分岐 | — | — | §5.3(a) | — | — | 「Y-split of highway lanes」 | ODD 内なら nominal、外なら S-OD | — | R157-01 Annex 5 §5.3(a) |
| S-HW-55 | 交差点（interceptor） | — | S.4.a（「only applicable for limited countries or regions」） | §5.3(f)（intersection に変わる） | — | — | 日本の自専道には基本的に交差路がない（JAMA） | OUT（EX-03 で論証） | — | NATM-MD Annex II；JAMA4 §3.4.1.2 |
| S-HW-56 | SA/PA・本線料金所付近の低速合流・分岐 | B／自車 Initiator | — | — | — | — | 資料に独立の記述なし。合流路・分岐路（JAMA）として扱い、低速の合流車と短い加速車線をパラメータで表す | No4 系 ／ initiator | TTC、THW | 【推定】日本の自専道の施設。JAMA の道路形状 3 類型の範囲で表現できるため独立の機能シナリオにはしないが、パラメータ範囲を別に持つ |
| S-HW-57 | 本線上の低速車（最低速度未満、作業車、特殊車両） | A | S.2.2.h | 4.3 | 4.2.5.2.3（速度差 50 km/h） | — | CP_148 Unnecessary Slow Driving、ISO 34504 の「special convoy, slow-moving vehicle」「street sweeper」。最低速度 50 km/h | cc_driver ／ unpreventable | TTC | ISO34504；AUTO-CP；施行令 第27条の3；W-SR Appendix B（低速で定速の先行車） |
| S-HW-58 | 自車の追い越し（追越車線への LC と走行車線への復帰） | 自車 Initiator | S.2.1.A | 4.7(b) | 4.2.5.1.3 | SP-R157 | 通常 LC の理由（現車線の継続不能、追い越し、法令）。連続 LC は個別の操作として知覚できること | initiator | 後続車の必要減速度 | R157-01 §5.2.6.5.1(a), §5.2.6.6.4；PG-SB 表2（Überholen） |

#### 3.2.3 自専道で除外する JAMA のセル（除外の論証項目）

除外の根拠は共通で、(1) JARI-2024 §2.2（自専道では自車は車線維持・車線変更、他車は加減速・カットイン・カットアウト、道路は本線・合流・分岐）、(2) JARI-2026 §3.1.1「その領域で遭遇しないシナリオは58パターンの評価対象から除外できる」、(3) NATM-GL §22（ODD に合わないシナリオは不要）、(4) Highway 定義（歩行者・自転車禁止、物理的分離）。UL4600 §2.2.2 により除外は論証が要る。**どの 16 セル（対向・スワービング・U ターン）を除外するかの選別は、JAMA4 §3.4.1.4 図21（対向は 1 方向）・§3.4.1.5 図23 と JARI-2024 §2.2 からの研究ノートの導出で【推定】**（JAMA 本文にセル単位の除外リストはない）。

| ID | JAMA セル | 内容 | 除外理由 | 残す論証（除外がリスクを生まないこと） | 出典 |
|---|---|---|---|---|---|
| EX-01 | No3, 11, 19, 25, 31, 37 | 対向車（On coming の直進） | 物理的分離により対向車線がない | 逆走車は S-HW-38 として残す（NATM-GL §23、R157 §5.2.8）。分離のない区間（ODD-43）は ODD 外として S-OD-12 で論証 | JAMA4 §3.4.1.4 図21, §3.4.1.5 図23；JARI-2024 §2.2；JARI-2026 §3.1.1；R157-01 §5.2.8（除外の選別は研究ノート sc_jama_akura §2.4.3 の【推定】） |
| EX-02 | No6, 14, 22, 28, 34, 40 | 対向車のスワービング | 同上 | 同方向のスワービングは S-HW-47 で残す | JAMA4 図23；NATM S.2.2.K |
| EX-03 | No41–58 | 交差点（18 セル） | 自専道に交差路は基本的にない | ODD 外への遷移（自専道の終端 S-OD-01）と、例外的な交差構造（S-HW-55）を論証 | JAMA4 §3.4.1.2；NATM-GL §22 |
| EX-04 | No7, 15 | 先行車・周辺車の U ターン | 「ADS は一般的な U ターンを行わないとする」。自専道で U ターンは通常起きない | 違反の U ターン・後退は S-HW-50 で残す | JAMA4 §3.4.1.3；AUTO-CP CP_110 |
| EX-05 | No8, 16 | 対向車の U ターン | 対向車線がない | EX-01 と同じ | JAMA4 図23 |
| EX-06 | 合流・分岐行の旋回列 | 図23 で斜線（該当なし） | 原図で定義なし | 不要 | JAMA4 図23 |
| EX-07 | 歩行者 8 パターン、自転車 | 交通弱者シナリオ | 自専道は歩行者・自転車禁止 | 予見可能な歩行者（故障車の傍らなど）は S-HW-37 で残す | JAMA4 §3.4.1.8；ISO34504；NATM-GL §23 |

### 3.3 認識外乱

**構成**: 認識外乱シナリオ = 認識外乱（センサ外乱）+ 死角（Obstructed view）+ 通信外乱（JAMA4 §3.4.2 図28）。外乱は「不検知（False Negative）」と「誤検知（False Positive）」に分ける。判定は「個別のセンサ単位ではなく、センサフュージョンを含むシステム全体で実施」し、「認識性能が部分的に低下しても、システム全体で C&C Driver と同等以上の回避性能を維持できること」を確認する（JAMA4 §3.3.2）。範囲の設定は「1: 道路構造、道路交通法、その他の法律・規制などで定義される範囲」と「2: 統計データから、ある一定の確率であり得ると判断される範囲」（同）。組合せは影響が「互いに強め合う」原理どうしだけ（§3.4.2.5 図46）、複数センサは単体シナリオの「合体版のシナリオリスト」（§3.4.2.6）。

**列の記号**: R = ミリ波レーダ（JAMA4 表26）、L = LiDAR（表27）、C = カメラ（表28〜30）。● 表に行がある（表27 は ja.txt で行ごとに確認済み）／ — 該当なし（ミリ波の信号・標識・路面標示は原文で「該当なし」）／ ? 表に行がない、または行の有無を確認できない。表4〜25 のセル単位の Influence / Principle の全文は【未確認】。**「21448」列（ISO 21448 の該当箇所）と「ODD」列の対応付けは本書の【推定】**（21448 は目次レベルしか確認できないため、§7.3.3 センサの機能不十分、§10.3 Sensing の既知シナリオ評価、§10.6 統合システムに振り分けた）。

| ID | 記号 | 要因（JAMA 原文） | R | L | C | 影響の例（原文があるもの） | 21448 | ODD 属性 | 出典 |
|---|---|---|---|---|---|---|---|---|---|
| S-PD-01 | a 自車両 | 車両状態起因・半恒久的（タイヤ空気圧不足など）／一時的（車内の荷重変動など）。不均一な荷重による傾斜、自転車ラックによる遮蔽 | ● | ● | ● | — | §7.3.3 | subject_vehicle.weight | JAMA4 §1.4.3, 表26 |
| S-PD-02 | a 自車両（姿勢） | 通常走行の姿勢変化（移動・積載。整備不良を含む） | — | ? | ● | — | §7.3.3 | subject_vehicle | JAMA4 表28 |
| S-PD-03 | a 自車両（姿勢） | 単発振動（段差乗り越え） | — | ? | ● | — | §7.3.3 | surface_features | JAMA4 表28 |
| S-PD-04 | a 自車両（姿勢） | 周期的振動（タイヤチェーン装着） | — | ? | ● | — | §7.3.3 | ODD-41（チェーン規制） | JAMA4 表28 |
| S-PD-05 | a 自車両（姿勢） | 旋回（特に小 R）、直進高速（特に左右の近い位置の対象物）、地上高（タイヤ等の交換） | — | ? | ● | — | §7.3.3 | horizontal_plane, speed_limit | JAMA4 表28 |
| S-PD-06 | b センサ | センサ表面物劣化・センサ本体（電子部品）劣化・外来ノイズによる電気性能低下（いずれも故障検知不成立レベル） | ● | ● | ●（経年変化） | — | §7.3.3【推定】（故障検知が成立しない劣化を認識外乱として扱うのは JAMA の整理。電子部品劣化は ISO 21448 §1 により ISO 26262 の範囲、外来ノイズは 21448 表1 で 21448 と 26262 の両方） | — | JAMA4 表26, §3.1；S-FL-06 と対 |
| S-PD-07 | b センサ（カメラ） | 経年変化（レンズ透過率・色: 黄変）、温度変化（CMOS、レンズ歪）、画素不良、鏡筒内反射（強光源の映り込み）、シェーディング（暗所の画像周辺部） | — | — | ● | — | §7.3.3 | ambient_air_temperature | JAMA4 表28 |
| S-PD-08 | b センサ（処理） | 演算処理能力限界（画像の複雑さ、高温で多数の対象）。ミリ波の認識処理起因（処理能力、U の誤検出・S の未検出、点群のグルーピング、追跡、識別） | ● | ●（点群分布、追跡、識別） | ● | — | §7.3.3, §10.6 | 交通量（ODD-37） | JAMA4 表26–28 |
| S-PD-09 | b 搭載 | 搭載バラツキ: 軸ずれ（軸調範囲内、軸ズレ検知不成立）／軸ずれ（軸調範囲外、軸ズレ検知までの間）。カメラは位置・向きのばらつき | ● | ● | ● | — | §7.3.3 | — | JAMA4 表26, 表28；R171-01 §5.4（misalignment） |
| S-PD-10 | c センサ前面 | 水×均一、水×SPOT（水滴）。カメラは屈折（水滴） | ● | ● | ● | — | §10.3 | rain | JAMA4 表26, 表28 |
| S-PD-11 | c センサ前面 | 氷×均一、氷×SPOT（氷粒）、雪×均一（例: 吹雪後）、雪×SPOT | ● | ● | ● | — | §10.3 | snowfall, temperature | JAMA4 表26 |
| S-PD-12 | c センサ前面 | 乾燥 泥・埃×均一／SPOT、湿潤 泥・埃×均一／SPOT | ● | ● | ● | — | §10.3 | particulates | JAMA4 表26 |
| S-PD-13 | c センサ前面 | 洗車 WAX×均一（拭き忘れ）／SPOT（拭き残し）、異物（虫・鳥糞）×SPOT。カメラはワイパーによる遮蔽 | ● | ● | ● | — | §10.3（洗車後の拭き残しを予見可能な誤用とみなす場合は §7.3.4【推定】） | — | JAMA4 表26, 表28 |
| S-PD-14 | c センサ前面 | センサ表面破損（ひび、歪み）、センサ表面物交換（エイミング後のバラツキ）。CP_251–253 センサカバーの欠落・損傷 | ● | ● | ● | — | §7.3.3 | — | JAMA4 表26；AUTO-CP |
| S-PD-15 | c センサ前面（フロントガラス） | 経年変化（透過率の明るさ・色）、破損（ヒビ = ノイズ、曲がり = 屈折）、製品ばらつき（透過率、色合い、屈折）、映り込み（ダッシュボード） | — | — | ● | — | §7.3.3 | — | JAMA4 表28 |
| S-PD-16 | d-1 路面（形状） | 上り勾配、下り勾配 | ● | ● | ● | カメラ:「下り手前で視界から外れて、未検知」 | §10.3 | longitudinal_plane | JAMA4 表7, 表26 |
| S-PD-17 | d-1 路面（状態） | 水たまり（反射係数差 + 凹部） | ● | ● | ● | カメラ:「水たまり等への映り込みを誤認識」 | §10.3 | standing_water | JAMA4 表7, 表26 |
| S-PD-18 | d-1 路面（状態） | アイスバーン、積雪、部分凍結 | ● | ● | ● | — | §10.3 | icy, snow_on_surface | JAMA4 表26, 表28 |
| S-PD-19 | d-1 路面（状態） | 道路修復跡（線状・凸の補修後）、轍（白線にほぼ平行する凹路面）、消去後の車線、ガードレール・防音壁の影 | ● | ● | ● | — | §10.3（区画線の誤認） | damages, lane_marking | JAMA4 表26, 表28 |
| S-PD-20 | d-1 路面（形状） | カント路 | ● | ● | ? | — | §10.3 | superelevation_banking | JAMA4 表26 |
| S-PD-21 | d-1 路面（反射） | 逃げ水、凍結、強雨の水膜（路面全体の反射） | — | ? | ● | — | §10.3 | wet, rain | JAMA4 表28 |
| S-PD-22 | d-1 路面（材質） | アスファルト、コンクリート、砂利、砂、薄層舗装、石畳、カラー舗装、路面粒度 | ● | ● | ● | — | §10.3 | surface_type | JAMA4 表26, 表28 |
| S-PD-23 | d-1 路面（スポット） | マンホール、つなぎ目（金属接合: 橋脚上など）、つなぎ目（アスファルト系接合）、鏡などの落下物 | ● | ● | ● | カメラ:「マンホールなどを落下物と誤認識する」。ミリ波の金属物（CP_217、CP_218） | §10.3（FP） | special_structures.bridge | JAMA4 表7, 表26；AUTO-CP |
| S-PD-24 | d-1 路面（標示） | 路面標示、スポット表示 | — | — | ● | カメラ:「路面標識を区画線と誤認識」 | §10.3（FP） | lane_marking | JAMA4 表7, 表28 |
| S-PD-25 | d-2 路側（反射） | ガードレール、建築物、橋の欄干、道路標識、防音壁、ラバーポール、ワイヤーロープ、看板、街路樹、低木、芝・雑草 | ● | ●（表27 の路側反射行はカーブミラー。S-PD-26） | ●（鏡面以外の反射） | — | §10.3 | basic_road_structures, edge.solid_barriers | JAMA4 表26, 表28 |
| S-PD-26 | d-2 路側（鏡面） | カーブミラー | — | ●（表27 で追加） | ● | — | §10.3 | street_furniture | JAMA4 表27, 表28 |
| S-PD-27 | d-2 路側（遮蔽） | 建築物、ブロック塀、他（TBD）。カメラは非透過物（街路樹・建築物・たて看板）と透過物（電話 Box、透明板の停留所） | ● | ● | ● | — | §10.3（FN） | basic_road_structures | JAMA4 表26, 表28 |
| S-PD-28 | d-2 路側（背景） | 背景の色・形状（人物や障害物と誤認識） | ● | ?（表27 に背景の行なし） | ● | — | §10.3（FP） | — | JAMA4 表26, 表28 |
| S-PD-29 | d-3 上方構造物 | 反射: 橋梁、トンネル、建築物、道路標識、ミラー、看板、上方信号機。遮蔽: 信号機、標識、案内板。カメラ: 高木の枝葉、橋梁、上方設置看板、**下り坂の先の構造物を障害物と誤認識**。CP_244 跨道構造物の高さ誤分類、CP_245。LiDAR はカーブミラーの反射（表27） | ● | ● | ● | — | §10.3（FP: 誤制動） | special_structures（bridge、tunnel） | JAMA4 表26, 表28；AUTO-CP；R131 §5.2.1.4（上方構造物なし を条件） |
| S-PD-30 | e 空間 | 雪・少（視界低下）、雪・多（吹雪、視界不良）、雪・巻き上げ | ● | ● | ● | — | §10.3 | snowfall | JAMA4 表26–28 |
| S-PD-31 | e 空間 | 霧・少、霧・多（濃霧）。視程 50 m 以下で通行止め | ● | ● | ● | — | §10.3 | particulates.mist/fog | JAMA4 表26–28, §3.3.2；AUTO-CP CP_13 |
| S-PD-32 | e 空間 | 雨・少 | ● | ● | ● | — | §10.3 | rain（light、moderate） | JAMA4 表26–28 |
| S-PD-33 | e 空間 | 雨・多（大雨） | ● | ● | ● | — | §10.3 | rain（heavy 以上） | JAMA4 表26；AUTO-CP CP_295 |
| S-PD-34 | e 空間 | 雨・巻き上げ（前走車の水しぶき） | ● | ?（表27 は雨のみ。巻き上げの行なし） | ● | — | §10.3 | water_spray | JAMA4 表26；AUTO-CP CP_61 Gischt |
| S-PD-35 | e 空間 | 砂・空間浮遊 少／多（黄砂、PM2.5 など）、砂・巻き上げ。カメラは砂嵐・桜吹雪 | ● | ● | ● | — | §10.3 | particulates.sand, dust | JAMA4 表26–28 |
| S-PD-36 | e 空間 | その他の空間浮遊（飛来物: 種子類）、虫（大量発生時）、大型飛来物、半透明のビニール袋 | ● | ● | ● | — | §10.3（FP/FN） | blowing_debris | JAMA4 表26, 表28 |
| S-PD-37 | e 空間（カメラ） | 反射性浮遊物（アルミ箔、氷）、煙に映る模様、背景（雪・霧） | — | ? | ● | — | §10.3 | particulates.smoke | JAMA4 表28 |
| S-PD-38 | e 空間中の電波 | 直射波×他車（他車→自車の波形 H/L、レーダなど）、直射波×インフラ（オービスなど）、直射波×自然（太陽光など）、回折波×自車（自車の別センサの回折）。CP_235 Sensor Crosstalk、CP_234 Electromagnetic Interference | ● | ●（直射波 3 行。回折波の行は表27 になし） | — | — | §7.3.3 | connectivity（干渉域） | JAMA4 表26；AUTO-CP |
| S-PD-39 | e 空間中の光（カメラ） | 点光源の色（街灯、太陽光、自車ヘッドライト）、順光、逆光（西日、対向車ヘッドライト）、反射光（水面）、環境光の色（偏ったスペクトル）、明るい（強い散乱光、雷光、炎天下）、暗い、明暗混在（炎天下 + 日陰）、不可視の外乱光源（赤外線投影機、太陽光、近赤外の散乱光）。CP_20 太陽光による眩惑、CP_192 ハイビーム眩惑、CP_256–258 フリッカ | — | ?（不可視光源） | ● | — | §10.3 | illumination | JAMA4 表28；AUTO-CP |
| S-PD-40 | g-1 区画線 | ミリ波: 色・材質、形状、汚れ・掠れ、相対位置。カメラ: 想定範囲外の色、ボッツドット、ナトリウムランプ下での色変化、1 重・2 重、破線・点線、落ち葉・積雪による隠れ、汚れ・かすれ・引き直し、遠距離・近距離・方位 | ● | ● | ● | — | §10.3 | lane_marking | JAMA4 表12, 表26, 表29；R171-01 §5.3.7.2.5.3（R130 Annex 3） |
| S-PD-41 | g-2 構造物（高さのある物） | 色・材質、形状（反射強度大／小）、汚れ、相対位置。カメラ: 割れ・はずれ、棒・鎖・ロープ | ● | ● | ● | — | §10.3 | edge.solid_barriers | JAMA4 表13, 表26, 表29 |
| S-PD-42 | g-3 段差の無いロードエッジ | 色・材質、形状、汚れ、相対位置。カメラ: 内外が類似色、補修跡、側溝の幅、積雪・落ち葉 | ● | ● | ● | — | §10.3 | drivable_area_edge | JAMA4 表14, 表26, 表29 |
| S-PD-43 | g-4 段差のあるロードエッジ | 同上。カメラ: 段差の小ささ | ● | ● | ● | — | §10.3 | drivable_area_edge | JAMA4 表15, 表26, 表29 |
| S-PD-44 | h-1 信号 | 色、枠と背景、形状、点灯（電球・インバータ式蛍光灯）、点滅（LED スキャン式）、汚れ・雪、指向性、FOV 外、取付高さ | — | ? | ● | — | §10.3 | active_traffic_management | JAMA4 表16, 表29 |
| S-PD-45 | h-2 標識 | 反射材、国・地域差、LED の点滅、高さ | — | ? | ● | — | §10.3 | drivable_area_signs | JAMA4 表17, 表29 |
| S-PD-46 | h-3 路面標示 | 路面と類似色、国・地域差 | — | ? | ● | — | §10.3 | lane_marking | JAMA4 表18, 表29 |
| S-PD-47 | j-1 落下物 | 色・材質、形状・大きさ、相対位置・挙動。カメラ: 段ボール、タイヤ、ブルーシート、絨毯、反射材、金属、ガラス、透明素材、LED 式発煙筒、形状・大きさ・向き、転がる・飛ぶ速さと向き、ビニール袋 | ● | ● | ● | — | §10.3 | dynamic_elements（inanimate obstacle） | JAMA4 表19, 表26, 表29 |
| S-PD-48 | j-2 動物 | カメラ: 反射材、首輪のランプ、体勢、大人・子供、速度、鳥（画角上方）、小型で速い動物 | ● | ● | ● | — | §10.3 | animals | JAMA4 表20, 表29 |
| S-PD-49 | j-3 設置物 | 色・材質、形状（反射強度大／小）、汚れ、相対位置。カメラ: フリッカ、サモンライト、支柱・鎖、大きすぎる・小さすぎる、向き、汚れ | ● | ● | ● | — | §10.3 | temporary_drivable_area_structures | JAMA4 表21, 表26, 表29 |
| S-PD-50 | k-1 他車両 | 色・材質、形状・大きさ（反射強度大／小）、付着物、相対位置・挙動。カメラ: ベース色、光沢、形状（セダン〜トレーラ・特殊）、積荷のはみ出し・旗、FOV 外、向き（順行・逆行・直角）、ミラー、リフレクタ、透明な積載物、ランプ・方向指示器（LED）、速度（停止〜高速）、付着物（半透明テープなど） | ● | ● | ● | — | §10.3 | motor_vehicle | JAMA4 表22, 表26, 表30 |
| S-PD-51 | k-2 バイク | 服装・ヘルメット、反射材、風防、タンデム・サイドカー、体勢、傾き | ● | ● | ● | — | §10.3 | motor_vehicle（PTW） | JAMA4 表23, 表30 |
| S-PD-52 | k-3 自転車 | 髪・荷物、透明な雨合羽、ライト、種類、傾き | ● | ● | ● | — | §10.3 | non-motor_vehicle | JAMA4 表24, 表30 |
| S-PD-53 | k-4 歩行者 | 色・材質、形状・大きさ、相対位置・挙動。CP_51 Dark Clothing Of VRU | ● | ● | ● | — | §10.3 | vulnerable_road_users | JAMA4 表25, 表30；AUTO-CP |
| S-PD-54 | f 周辺移動物 | 反射／遮蔽／背景。カメラ: 鏡面車両（タンクローリーなど）への反射、光沢への映り込み、遮蔽（駐車車両、街路樹、飛来物、透明物） | ● | ●（反射。遮蔽・背景の行は表27 になし） | ● | — | §10.3 | motor_vehicle | JAMA4 表11, 表26, 表28 |
| S-PD-55 | 死角（周辺車両） | 大型車が位置 1: 直線路では位置 9、右カーブで 6, 9, 13, 20, 21、左カーブで 3, 9, 11, 15, 16。包含関係で縮約後の評価対象は 3, 6, 9, 11, 13 | 全 | 全 | 全 | — | §10.6 | motor_vehicle（HDV） | JAMA4 §3.4.2.8 図48–52 |
| S-PD-56 | 死角（周辺車両） | 大型車が位置 4: 直線路で 5 か所（3, 5, 16, 17, 18）、右カーブで 11 か所、左カーブで 3 か所。死角車両の運動は直進（加減速）と LC（Cut-in・Cut-out）/ Swerving。縮約後の評価対象は 1, 2, 3, 5 | 全 | 全 | 全 | — | §10.6 | curves | JAMA4 図50 |
| S-PD-57 | 死角（周辺車両） | 大型車が位置 3: 直線路で 3 か所（11, 15, 16）、右カーブで 9 か所、左カーブで 2 か所。縮約後の評価対象は 1, 9, 11, 15, 16 | 全 | 全 | 全 | — | §10.6 | curves | JAMA4 図51 |
| S-PD-58 | 死角（道路勾配） | 縦断勾配: 前方と後方に死角（周辺位置 1, 2, 3, 5, 6, 8）。CP_45 Kuppe | 全 | 全 | 全 | — | §10.6 | longitudinal_plane | JAMA4 §3.4.2.10 図62/63；AUTO-CP |
| S-PD-59 | 死角（道路勾配） | 並行勾配: 合流路・分岐路で隣接レーンにスロープがある場合 | 全 | 全 | 全 | — | §10.6 | slip_roads | JAMA4 図64 |
| S-PD-60 | 死角（道路構造） | 内部障壁（Inner barrier）: 4 つの死角 × 直進・LC の 16 通り | 全 | 全 | 全 | — | §10.6 | edge.solid_barriers | JAMA4 §3.4.2.9 図58 |
| S-PD-61 | 死角（道路構造） | 外部障壁（Outer Wall）: カーブ | 全 | 全 | 全 | — | §10.6 | curves | JAMA4 図59/60 |
| S-PD-62 | 通信（センサ: 地図） | デジタルマップ要因: アルゴリズムの不備による取得失敗、収集タイミングの不適切さ（「一時的な車線閉鎖や道路曲率の変更が反映されず、古いデータが使用される」） | 地図 | | | — | 序文（地図などインフラ由来の情報も評価対象） | connectivity, road_work | JAMA4 §3.4.2.12 図66；ISO21448 序文 |
| S-PD-63 | 通信（センサ: V2X） | V2X 要因 | V2X | | | — | D.4 | connectivity.communication | JAMA4 図66 |
| S-PD-64 | 通信（フュージョン） | センサフュージョンの不具合で「デジタルマップ・V2X・他のセンサが異なる情報を生成」 | 全 | 全 | 全 | — | §10.6 | — | JAMA4 図66 |
| S-PD-65 | 通信（環境） | 静的エンティティ（建物、樹木、トンネル、陸橋、地下駐車場）、空間エンティティ（信号干渉、雨・霧による減衰）、動的エンティティ（他車両、オートバイ、歩行者） | 通信 | | | — | D.4 | interference_zone | JAMA4 図67 |
| S-PD-66 | 通信（送信機） | 他の車両、インフラ、歩行者、サーバ、衛星（「GNSS 信号が途絶、もしくは誤認」） | GNSS | | | — | 序文（インフラ由来の情報）【推定】 | connectivity.positioning | JAMA4 §3.4.2.14 図68 |
| S-PD-67 | 認識原理（ML） | 「学習データに含まれず」「特徴が類似している」「種別を間違える」（カメラの認識不調の列）。CP_243 Object Without Ontological Representation | — | — | ● | — | §7.3.3、序文・表1（AI ベースのアルゴリズムの機能不足） | — | JAMA4 表28〜30；AUTO-CP；S-ML-01 と対 |
| S-PD-68 | 組合せ・複数センサ | 互いに強め合う原理どうしの組合せ（図46）、複数センサの合体リスト。カメラと LiDAR の相関した見逃し率（Correlated camera and lidar false negative rate）を、SC 内の仮定の妥当性を測る SPI の例として監視（K-L109） | 全 | 全 | 全 | — | §10.6 | — | JAMA4 §3.4.2.5–.6；K-L109 |
| S-PD-69 | 単一の知覚誤り | 「A single perception malfunction without failure should not induce hazardous event」。設計戦略を記述し Annex 4 に従って安全性を実証する（R157-01 §7.1.8） | 全 | 全 | 全 | — | §10.6 | — | R157-01 §7.1.8 |
| S-PD-70 | ゴースト・マルチパス・低 RCS・分離能 | CP_194 Geisterobjekt、CP_248 Mehrwegeempfang、CP_220 低 RCS、CP_219 レーダの分離能不足、CP_221・CP_222・CP_224 視野外・射程外、CP_223 電磁波の高透過・高吸収。R131 は RCS 5 パーセンタイル以上を条件とする | ● | ● | ● | — | §10.3 | — | AUTO-CP；R131 §5.2.1.4 |

**認識外乱の発生原理の列**（試験設計で「どの原理を突くか」を選ぶ軸）: ミリ波は信号 S の位相（到来方向変化、伝搬遅延変化）、強度（S なし・部分的、S 強すぎ、強度差大、各種の低 S/N）、ノイズ N、不要信号 U（低 D/U、路面反射、構造物、空間浮遊物、他車センサ、自車の他センサ、間接波、屈折、部分遮蔽、折返し、高調波）、認識処理（処理能力、U の誤検出、S の未検出、グルーピング、追跡、識別）。LiDAR は S の飽和、減衰、多重反射、反射、屈折、ノイズ、位置ずれ、S 無し、到達時間、遮蔽、U の誤検出、点群分布、追跡、識別（JAMA4 表26–27）。

### 3.4 車両運動外乱

安全状態は「突発的な外乱により車両運動が変化しても事故を起こさないこと」。前提は道路が構造令と維持修繕基準を満たし、整備不良を認識したまま運行しないこと。「想定外の極端な環境（冠水、災害級の暴風雨など）は除外」（JAMA4 §3.3.3, §3.4.3）。最終要件は「システム全体で C&C Driver と同等以上の回避性能を維持」、回避不可能な条件では被害を緩和する。

**附着利用率 ε の境界**（JAMA4 §3.4.3.3.2 図79）: 通常運行 ε ≦ 30%、緊急回避 30% < ε ≦ 75%、限界 75% < ε ≦ 100%（ABS 作動）、超限界 ε > 100%。**ε ≦ 75% なら Preventable（衝突回避）、超えれば Unpreventable（衝突緩和・ベストエフォート）**。

| ID | 入力 | 要素 | 自専道の要件・値 | 期待挙動・判定 | ODD 宣言 | 出典 |
|---|---|---|---|---|---|---|
| S-VM-01 | 車体（道路形状） | 曲線部の片勾配 | 道路構造令の値（表A-2 の数値は【未確認】） | ε ≦ 75% で回避 | 構造令内なら不要 | JAMA4 §3.4.3.1 図71/72, Annex A |
| S-VM-02 | 車体（道路形状） | 縦断勾配（上り坂は後方、下り坂は前方に力） | 同上【未確認】 | 制動距離への影響を加算 | 同上 | JAMA4 §3.4.3.1 |
| S-VM-03 | 車体（道路形状） | 曲率 | R = 460 m（設計速度 100 km/h）。道路形状の作用は最大 0.11 G。ドライ（μ 0.75）では残余 0.45 G、ウェットでは 0.12 G | 「上記 3 要因に関しては全て加算した条件で走行を継続できること」 | R < 460 m の区間は申告。暫定措置区間（R 380 m）を含めるかを申告 | JAMA4 §3.3.3, §3.4.3.4.1 図81 |
| S-VM-04 | 車体（自然現象） | 横風（突風・強風） | 10 m/s 未満（速度規制なし）。できなければ ODD を定義（例「横風 5m/s 以上は不可」）。R79 の CSF は「side wind」の補償 | 車線内維持、回避性能の維持 | ● 宣言値 | JAMA4 §3.3.3, §3.4.3.1.2 図73；R79 §2.3.4.2 |
| S-VM-05 | タイヤ（摩擦） | 濡れた道路 | μ 0.3（ロック μ）以上。雨量 20 mm/h 未満ではハイドロプレーニングなし | ε 判定 | 雨量の上限 | JAMA4 §3.3.3, §3.4.3.4.3 図84 |
| S-VM-06 | タイヤ（摩擦） | ハイドロプレーニング（20 mm/h 以上、CP_193 Aquaplaning） | 資料の要件範囲外 | ODD 外として宣言【推定】JAMA の μ 0.3 の前提が 20 mm/h 未満の場合に限るため | ● | JAMA4 §3.4.3.4.3；AUTO-CP |
| S-VM-07 | タイヤ（摩擦） | 凍結路、雪道 | μ 0.2 以下で制御可能域外 | ODD 外 | ● | JAMA4 §3.4.3.2.1, §3.4.3.4.3 |
| S-VM-08 | タイヤ（摩擦） | 部分的な砂利、ドライからウェットへの急変 | μ の急変 | ε 判定。急変を外乱として加える | — | JAMA4 §3.4.3.2.1 図75/76 |
| S-VM-09 | タイヤ（摩擦） | μ-split | R79 の CSF「μ-split」の補償 | 車線維持 | — | R79 §2.3.4.2 |
| S-VM-10 | タイヤ（外力） | ポットホール | 維持修繕の目標値以下（例 20 cm） | 走行継続 | 目標値超は ODD 外 | JAMA4 §3.3.3, §3.4.3.2.1 |
| S-VM-11 | タイヤ（外力） | 突起 | 同上（表31 の数値【未確認】） | 同上 | 同上 | JAMA4 §3.4.3.2.1 |
| S-VM-12 | タイヤ（外力） | 溝・轍 | 例 轍 25 mm | 同上 | 同上 | JAMA4 §3.3.3 |
| S-VM-13 | タイヤ（外力） | 段差 | 例 30 mm | 同上 | 同上 | JAMA4 §3.3.3 |
| S-VM-14 | 車体（自然現象） | 追い風、向かい風（突風・強風） | 縦方向の外乱 | 制動距離・速度維持 | — | JAMA4 §3.4.3.1.2 |
| S-VM-15 | 組合せ | 「降雨中にカーブを走行している際に横風を受ける」などを作用力として加算 | 路面 + 道路形状 + 横風の加算条件 | 加算条件で走行継続 | ● 加算で不可なら宣言 | JAMA4 §3.4.3.4.1 図82, §3.3.3 |
| S-VM-16 | 車両内部 | 総重量、重量バランス。外部積載。トレーラー（R131 の条件の車両状態） | — | 車両状態不良時に運行しない戦略 | 積載条件 | JAMA4 §1.4.3；R185 §7.3.2.10；R131 §5.2.1.4 |
| S-VM-17 | タイヤ状態 | 摩耗 | 極端な摩耗を認識したまま運行しない（前提） | 前提として T-36 で扱う | — | JAMA4 §3.3.3, §3.4.3.2.2 図77 |
| S-VM-18 | タイヤ状態 | スローパンクチャー | 「リムが路面接地する前に検知すること」。1 輪のパンクでもリムが接地しなければ約 0.6 G まで制御可能 | 検知と停止 | — | JAMA4 §3.3.3, §3.4.3.4.4 |
| S-VM-19 | タイヤ状態 | バースト | リムが接地する前に「検知し、安全に停止すること」。R157 では「sudden loss of tire pressure」は severe vehicle failure | 検知と安全停止（S-FL-13） | — | JAMA4 §3.4.3.4.4；R157-01 §2.11 |
| S-VM-20 | 除外 | 冠水、災害級の暴風雨 | 「想定外の極端な環境」 | ODD 外。遭遇時は S-OD の扱い | ● | JAMA4 §3.3.3, §3.4.3.3.1；UL4600 §2.2.2 |
| S-VM-21 | 一般道（参考） | μ 0.3 以上、轍 30〜40 mm、段差 40 mm、ポットホール 20 cm、R 120 m（設計速度 60 km/h）、横風 20 m/s 未満 | §3.10 用 | — | — | JAMA4 §3.3.3 |

**ODD の限界として宣言すべきもの**: 横風の上限（S-VM-04）、雨量の上限（S-VM-05/06）、凍結・積雪の除外（S-VM-07）、曲率の下限（S-VM-03）、路面損傷の目標値（S-VM-10〜13）、加算条件で走れない場合の制限（S-VM-15）。表31 と「気象状況に対する速度規制例」の数値は【未確認】。

### 3.5 システム故障・縮退のシナリオ

R185 は failure を第 3 カテゴリとし（§2.33–2.34）、GL-2024 の NATM カタログ 18 件（Nominal 14、Nominal/Critical 3、Critical 1）には failure 種別がない（GL-2024 Annex 4 App.1）。したがって A社は R185 Annex 7 Table 5 型（Failure Type / Failure Mode / Potential Cause / Behavioural Competency / ADS Requirements / Test Scenario / Pass/Fail Criteria）で FMEA/STPA から自社生成する。Table 5 の例: Perception の故障「Fail to identify ODD boundary」（原因「heavy rain/fog」）、期待挙動「Safely stop in lane of travel」、合否「The fallback to an MRC should not cause the vehicle to decelerate greater than 4 m/s2」。

**期待挙動の共通規則**

| 規則 | R171（L2+） | R157（L3） | R185（ADSF-1） |
|---|---|---|---|
| 検知 | 電気的と非電気的（「sensor blockage, misalignment」）の故障を検知 | 自己診断（起動後、申告距離以上での検知を 1 回確認、§5.1.6） | §6.1.4.2 故障・異常の検知 |
| 応答 | 安全に支援を終了し段階的に減らす。システム全体の故障なら off と光学警報。一部機能の故障なら残りの機能で継続（独立性を記述）。故障中の起動試行は通知 | 機能に影響する故障は直ちに TD（§5.4.2.3）。severe failure は MRM を即時に開始してよい（§5.4.4.1.1）、4 m/s² 超の減速も可（§5.5.2） | §6.1.4.3 (a) fallback 応答と当該機能の起動禁止、または (b) 重大度に応じて性能を適応。引継ぎが完了しなければ MRC（§6.1.6.2） |
| 起動 | 故障中の起動試行は通知 | §5.1.9 / §6.2.3(c) 故障があれば起動しない | §6.1.4.3(a) 起動禁止 |
| 試験 | 「Failure response」は合意シナリオ（*）、Annex 3 の安全分析 | Annex 4 §4.1.2 故障注入（単一ユニット。多重同時故障の反応は確認しない）、Annex 5 §3.2.3（人工的に誘発してよい） | §8.3.3.1(a) confirmatory testing の Failure situations |

出典: R171-01 §5.4, Annex 4 Table A4/1；R157-01 §5.1.6, §5.1.9, §5.4.2.3, §5.4.4.1, §5.5.2, Annex 4 §4.1.2, Annex 5 §3.2.3；R185 §6.1.4, §6.1.6, §8.3.3.1。R157 の故障の定義（§2.11）: ALKS failure（単一故障。例: 単一センサーの故障、計算データの喪失）／ severe ALKS failure（「very low probability … e.g. an electronic control unit. Single sensor failures are only considered as such when accompanied by another influence」）／ severe vehicle failure（「loss of power supply, failure of the braking system, sudden loss of tire pressure」）。

| ID | 故障・縮退 | 分類（R157 §2.11 / UL4600 §6.2.1.1） | R171 の期待挙動 | R157 の期待挙動 | R185 の期待挙動 | 試験手段 | 出典 |
|---|---|---|---|---|---|---|---|
| S-FL-01 | 単一レーダの故障（検知される） | ALKS failure / ランダム HW・永久 | 支援の段階的終了、または残機能で継続 | 直ちに TD。LCP を制限する故障なら LCP を開始しない（§5.2.6.5(b)） | 検知・fallback または性能適応 | 故障注入（HIL、トラック） | R157-01 §2.11, §5.4.2.3, §5.2.6.5(b)；R171-01 §5.4；R185 §6.1.4 |
| S-FL-02 | 単一カメラの故障 | 同上 | 同上 | 同上 | 同上 | 同上 | 同上 |
| S-FL-03 | 単一 LiDAR の故障 | 同上 | 同上 | 同上 | 同上 | 同上 | 同上 |
| S-FL-04 | センサの遮蔽（blockage、blindness）が検知される | 非電気的故障 | 検知して終了。R79 の LC 機能ではセンサー遮蔽（blindness）を試験 | TD | 同上 | トラック（遮蔽治具） | R171-01 §5.4；R79 Annex 8 §3.5 |
| S-FL-05 | センサ軸ずれが検知される | 非電気的故障 | 検知して終了 | TD | 同上 | 同上 | R171-01 §5.4；JAMA4 表26 |
| S-FL-06 | 検知閾値未満の劣化（表面劣化、電子部品劣化、外来ノイズ、軸ずれ検知までの間） | 未検出（潜在）の劣化。JAMA は認識外乱として扱う | 故障として検知されないので S-PD-06/09 の性能要件で扱う | 単一の知覚誤りで危険事象を起こさない（§7.1.8） | §7.3.2.2(b) SOTIF/FuSa の設計対策 | 仮想（センサモデル）+ 劣化品の実機 | JAMA4 表26, §3.1；R157-01 §7.1.8；UL4600 §6.2.1.1(4)(ii)（Ed.3 の番号は研究ノート経由で一次未照合） |
| S-FL-07 | 単一センサの故障 + 別の影響（悪天候など） | severe ALKS failure | — | MRM を即時に開始してよい。該当する故障の種類を申告 | 重大度に応じた fallback | 故障注入 × 環境（仮想 + トラック） | R157-01 §2.11, §5.4.4.1.1–.2 |
| S-FL-08 | ECU（計算機）の故障 | severe ALKS failure | off と警報 | 即時 MRM 可、4 m/s² 超の減速可 | fallback（冗長・部分システム） | HIL | R157-01 §2.11, §5.5.2；R185 §7.3.1.16 |
| S-FL-09 | 計算データの喪失 | ALKS failure | 終了 | TD | fallback | HIL | R157-01 §2.11 |
| S-FL-10 | 電源の喪失 | severe vehicle failure | off と警報 | 即時 MRM 可 | fallback（冗長電源の記述） | HIL、トラック | R157-01 §2.11；W-SR #42（power failure） |
| S-FL-11 | 制動系の故障 | severe vehicle failure | — | 即時 MRM 可。制動性能に影響する故障中の EM は「carried out with consideration for the remaining performance」 | fallback。DDT を不能にする ADS 以外のシステムとして一覧化（§7.3.1.15(b)） | HIL、トラック | R157-01 §2.11, §5.3.2；R185 §7.3.1.15(b)；W-SM（冗長な制動・操舵） |
| S-FL-12 | 操舵系の故障・性能低下 | ALKS / vehicle failure | 終了 | 残存性能を考慮した EM | 同上 | HIL、トラック | R157-01 §5.3.2；R185 §7.3.1.15(b) |
| S-FL-13 | タイヤの急減圧・バースト | severe vehicle failure | — | 即時 MRM 可 | 検知・安全停止 | トラック | R157-01 §2.11；JAMA4 §3.4.3.4.4（S-VM-19） |
| S-FL-14 | 推進系の故障 | vehicle failure | — | TD | fallback | HIL | R185 Annex 7（センサー・計算機・推進系） |
| S-FL-15 | 車載ネットワーク・通信の故障 | ランダム HW / 系統的 | 終了 | TD | fallback。Annex 3 の「Communication issues」 | HIL | R185 Annex 3；UL4600 §11.2 |
| S-FL-16 | 地図データの不整合・古い地図 | 系統的（データ） | 境界の判定に影響（App.4 の道路属性） | ODD 境界の誤判定 → TD | §6.1.5 ODD 条件の認識 | 仮想（地図改変） | JAMA4 §3.4.2.12（S-PD-62）；Aurora G1.2.3.2 |
| S-FL-17 | GNSS の途絶・誤認 | 外因 | 同上 | 起動条件の喪失なら直ちに TD（§6.2.3） | 同上 | 仮想、トンネル実路 | JAMA4 図68；PG-SB 表3；NATM S.3.C |
| S-FL-18 | 自己位置推定の誤り | 系統的 / SOTIF | 車線内位置の誤り | TD | fallback | 仮想 | R185 Annex 7 Table 4（「Localisation issues」）；Aurora G1.2.3.4 |
| S-FL-19 | V2X 情報の不整合 | 外因 | — | — | §6.1.4 | 仮想 | JAMA4 図66（S-PD-63/64） |
| S-FL-20 | 運転者監視（視線推定）が使えない | 部分故障 | 「shall not lead the vehicle to leave its current lane」 | availability 判定不能 → 警報、15 s で TD（§6.1.3.1）【推定】判定基準が 2 未満の扱いを適用 | 代替手段（§6.2.2.3.8.2） | トラック、DS | R171-01 §5.5.4.2.1.2；R157-01 §6.1.3.1；R185 §6.2.2.3.8.2 |
| S-FL-21 | HMI 表示・警報装置の故障 | 部分故障 | 資料に明示なし | 故障条件ごとの警報（Annex 4 §3.4.4.1）の前提が崩れる | 状態表示（§6.1.2.9）が不能 | HIL | 【推定】R157-01 Annex 4 §3.4.4.1（監視パラメータと警報）と R185 §6.1.2.9 から、警報手段そのものの故障を別行に立てる必要があると導出 |
| S-FL-22 | 補助システム（デミスト、ワイパー、灯火）の故障 | vehicle failure | — | ALKS は補助システムを制御する（§5.1.3）。故障時の扱いは資料に明示なし【推定】 | 車両状態不良時に運行しない（§7.3.2.10 灯火） | HIL | R157-01 §5.1.3；R185 §7.3.2.10 |
| S-FL-23 | 多重同時故障・共通原因故障 | UL: 共通原因による多重故障、十分に起こり得る多点故障 | — | Annex 4 §4.1.2 は「shall not check the reaction … to multiple simultaneous failures」 | 冗長・多様性（§7.3.1.16(c) Diversity）の論証 | 解析（FTA）+ 選択的注入 | UL4600 §6.2.1.1(3)(ii), (3)(iv)（Ed.3 の番号は研究ノート経由で一次未照合）；R157-01 Annex 4 §4.1.2；R185 §7.3.1.16 |
| S-FL-24 | 潜在故障・寿命中の故障蓄積・マスクされた故障 | UL: 未検出（残存・潜在・マスク） | — | 自己診断 | 診断で識別できる故障の一覧（§7.3.1.15(a)）の外を論証 | 解析 | UL4600 §6.2.1.1(3)(iii), (4)(ii)（Ed.3 の番号は研究ノート経由で一次未照合）；R185 §7.3.1.15(a) |
| S-FL-25 | 故障中の起動要求 | — | 起動試行を通知 | 起動しない（§5.1.9、§6.2.3(c)） | 起動禁止（§6.1.4.3(a)） | トラック | R171-01 §5.4；R157-01 §5.1.9 |
| S-FL-26 | サイバー攻撃 | 悪意（21434 のトリガ） | R155 | Annex 4 §3.4.4(viii) | §6.3.2、Annex 3 の Cybersecurity issues | 侵入試験 | R185 §6.3.2；R157-01 Annex 4；W-CC §2.2.1 |
| S-FL-27 | OTA 更新の失敗・中断 | 系統的（運用） | R156 | R156 | 失敗時はロールバックまたは安全状態（§7.2.2.1.1）、電力（.1.2）、実行中は運転できない（§7.2.2.3） | 更新試験 | R156 §7.2.2；R185 §6.3.3 |
| S-FL-28 | 不正改造（Unauthorized modifications） | 意図的改造 | Annex 3 §3.4.4(a)(iii)「Intentional modification of the system」 | 改ざん（Annex 4 §3.4.4(vi)） | Annex 3 で報告 | 監査 | R171-01 Annex 3；R185 Annex 3 |
| S-FL-29 | 一部の機能だけの故障（例: LC 機能のみ） | 部分故障 | 残りの機能で継続（独立性を記述） | LCP を制限する故障なら LCP を開始しない | §6.1.4.3(b) 性能を適応 | HIL | R171-01 §5.4；R157-01 §5.2.6.5(b) |
| S-FL-30 | 故障による TD とエスカレーション | — | — | 検知直後に TD、4 s 以内にエスカレーション、無応答なら TD 開始から 10 s 以上経過後に MRM | 引継ぎ時間の確保、未完了なら MRC | トラック | R157-01 §5.4.2.3, §5.4.3.2, §5.4.4.1 |
| S-FL-31 | severe failure による即時 MRM と停止 | — | — | MRM の終着は target stop area。区画線が見えない場合は適切な軌跡。開始時にハザード。停止後は手動入力なしに発進しない、再起動は次のエンジンサイクル | MRC の終状態ごとのリスク評価（§7.3.1.14） | トラック | R157-01 §5.5.1–5.5.5, §2.28；R185 §7.3.1.14 |
| S-FL-32 | 故障中の緊急操作（EM） | — | — | 残存性能を考慮（§5.3.2）。EM 中の解除は危険がなくなるまで遅らせてよい | §6.1.4.1 nominal 要件の継続 | トラック | R157-01 §5.3, §6.2.5.3 |
| S-FL-33 | MRM 中の車線変更（路肩・低速車線へ） | — | 無応答時の RMF で低速車線または緊急車線へ LC（LC 機能がある場合） | 「system failures」も考慮。A = 3.7 m/s²、B 0.0/0.4/1.4 s、C 0.5/1.0 s。路肩への LC では接近車を 80 km/h または速度差 40 km/h の低い方と仮定。開始後 3 秒以内は不可（故障などで必要な場合を除く）。ハザードの代わりにウインカー | MRC の終状態 | トラック、仮想 | R157-01 §5.2.6.5.2, §5.2.6.6.6, §5.2.6.7.3；R171-01 §5.5.4.2.6.4 |
| S-FL-34 | MRM 中の追加故障・MRC に到達できない | — | — | 資料に明示なし【推定】 | Annex 3「ADS failure to achieve a mitigated risk condition when necessary」（Significant、短期報告） | 解析 + 注入 | R185 Annex 3；【推定】MRM 中の第 2 故障の扱いは R157 に記述がないため行を立てる |
| S-FL-35 | LCP 実行中の故障 | — | マニューバ中の disengagement の挙動を記述（§5.3.7.2.4.3）が故障は明示なし | 故障がないことは LCP 開始の条件（§5.2.6.5(b)）。実行中の故障は明示なし。LC の中止は元の車線へ戻る（§5.2.6.6.3） | §6.1.4 | 仮想 + HIL | 【推定】R157-01 §5.2.6.5(b)（開始条件）と §5.2.6.6.3（中止）の間の空白を埋める行 |
| S-FL-36 | 衝突の発生（衝突後） | — | — | TD（既に出ていない場合） | MRC または停止、安全確認まで再発進しない | トラック | R157-01 §5.1.1.1；R185 §6.1.3.3 |
| S-FL-37 | remote termination | — | — | — | fallback を含む。解除されるまで起動不能 | 試験 | R185 §6.1.4.4 |
| S-FL-38 | タイミング・遅延の超過、時刻同期の喪失 | 系統的 | — | — | — | HIL | UL4600 §10.7；Aurora G1.2.3.7 |
| S-FL-39 | 車両の一般状態不良（タイヤ、ブレーキ、灯火、外部積載、ステアリング） | 保守 | — | 起動条件 | 運行しない戦略（§7.3.2.10） | 試験 | R185 §7.3.2.10 |
| S-FL-40 | 環境条件による HW の性能低下（気候、温度、粉塵、水の侵入、着氷） | 環境 | — | Annex 4 §3.4.4.2 | 環境適格性が ODD を上回ること（Aurora G2.1.1.2） | 環境試験 | R157-01 Annex 4 §3.4.4.2；Aurora G2.1.1.2 |
| S-FL-41 | 運転者が TD に応答しない（L3） | 人 | — | 4 s でエスカレーション、10 s 以上後に MRM | 引継ぎ未完了なら MRC | トラック | R157-01 §5.4.3.2, §5.4.4.1；R185 §6.1.6.2 |
| S-FL-42 | 運転者の unavailability（L2+） | 人 | エスカレーションまたは DCA から 10 s 以内に開始、R79 04 series の RMF で安全停止（目標停止エリア）。LC 機能があれば低速車線または緊急車線へ | — | — | トラック | R171-01 §5.5.4.2.6.4, §5.3.7.3；R79 04 series §5.1.6.3 |
| S-FL-43 | fallback user の unavailability（R185） | 人 | — | — | 「(i) The user is at least awake, and (ii) Correctly seated」でなければ再関与の手続き、不可能なら MRC。Annex 3 の「Fallback user unavailability」 | トラック | R185 §6.2.2.1.6, Annex 3 |

### 3.6 人・HMI のシナリオ

| ID | 対象 | シナリオ | 要件・タイミング | 出典 |
|---|---|---|---|---|
| S-HM-01 | L2+ | 手放し（運動的 disengagement） | 10 km/h 超で手放し 5 s 以内に HOR（視覚的に関与していれば最大 5 s 遅らせてよい）。10 s 後にエスカレーション（音・触覚）。運動的な関与が戻れば確認 | R171-01 §5.5.4.2.3, §5.5.4.2.4.1, §5.5.4.2.6.1 |
| S-HM-02 | L2+ | 視線逸脱（視覚的 disengagement） | 視線が基本（頭部姿勢で補完可）。計器盤は driving task relevant area に含めない。10 km/h 超で逸脱 5 s 以内に EOR。3 s 後にエスカレーション。再関与は 200 ms 以上 | R171-01 §5.5.4.2.5, §5.5.4.2.6.2 |
| S-HM-03 | L2+ | 短い視線逸脱の繰り返し | 再関与後 2 s 以内に再び 1 s 以上逸脱したら即時に EOR。短い逸脱の繰り返しへの対策 | R171-01 §5.5.4.2.5, §5.5.4.2.6.2 |
| S-HM-04 | L2+ | EOR に応答しない → DCA | EOR のエスカレーションから 5 s 以内に DCA（少なくとも横方向の操作を直ちに再開させる） | R171-01 §5.5.4.2.3, §5.5.4.2.6.3 |
| S-HM-05 | L2+ | DCA にも応答しない → unavailability 応答 | 10 s 以内に開始、RMF で安全停止（S-FL-42） | R171-01 §5.5.4.2.6.4 |
| S-HM-06 | L2+ | HOR 保留（ハンズオフ）中の視線逸脱 | Highway かつ 130 km/h 以下。EOR は 130 km/h で 3.5 s、10〜60 km/h で 5.0 s（線形補間）。視線が長時間まったく動かない場合も EOR。保留中であることを表示 | R171-01 §5.5.4.2.6.5 |
| S-HM-07 | L2+ | HOR 保留の境界への接近 | 境界の 5 s 前までに HOR（できなければ DCA）。加速オーバーライドで境界に達した場合を含む。HOR 保留中の反応時間は「never be assumed to be less than 1 second」（特定の戦略で可制御性を実証できる場合を除く） | R171-01 §5.5.4.2.6.5, §5.3.6.1.1 |
| S-HM-08 | L2+ | 長時間の無入力（眠気など） | 判定 | R171-01 §5.5.4.2.7 |
| S-HM-09 | L2+ | 繰り返し・長時間の disengagement → 30 分の無効化 | パワートレイン作動中に 30 分以上無効化。条件 (a) unavailability 応答 1 回、(b) DCA 2 回まで、(c) エスカレーション 3 回まで（30 分の移動窓）。HOR・EOR の繰り返し回数は製造者が定めて根拠を示す。無効化後は取扱説明の確認 | R171-01 §5.5.4.2.8 |
| S-HM-10 | L2+ | ハンドルに軽く触れるだけの誤用 | 対策を要する | R171-01 §5.5.4.2.6.1.4 |
| S-HM-11 | L2+ | system-initiated manoeuvre と運転者 | 開始前 7 s 以内に EOR を出していたら開始しない。運転者の視線がマニューバ方向に向いたこと。拒否する時間を与え、拒否されたら状況が変わるまで再実行しない。マニューバ中に disengagement を検知した場合の挙動を記述。HOR 保留中は不可 | R171-01 §5.3.7.2.4.1–.5, §5.3.7.2.4.10 |
| S-HM-12 | L2+ | 運転者が要求した LC が即時に実行できない | 対向・追越し交通、後方接近、並走で不可、同じ空間への他車の進入（extended test (a)–(d)） | R171-01 Annex 4 §4.2.5.1.2 |
| S-HM-13 | L2+ | オーバーライドと可制御性 | System override、Controllability（Annex 3、4.1.1）。制御性確保の戦略（操舵出力の制限、車線内位置の調整、道路種別の判定、他者の挙動判定、運転者監視） | R171-01 Table A4/1, Annex 3 §4.1.3 |
| S-HM-14 | L2+ | 取扱説明の確認 | 停車中、月 1 回（個人識別があれば 3 か月） | R171-01 §5.3.7.2.4.11 |
| S-HM-15 | L3 | 運転者の離席・ベルト解除 | 1 s を超える離席、またはベルト解除で TD（R16 の第 2 段警報で代替可） | R157-01 §6.1.2 |
| S-HM-16 | L3 | availability の喪失 | 「unavailable unless at least two availability criteria (e.g. input to driver-exclusive vehicle control, eye blinking, eye closure, conscious head or body movement) have individually determined that the driver is available in the last 30 seconds」。基準が 2 未満なら直ちに警報、警報が 15 s 続けば TD。各基準の時間間隔は 30 s 以下で根拠を示す | R157-01 §6.1.3.1 |
| S-HM-17 | L3 | NDRA 中の TD | TD または解除で表示を自動的に中断 | R157-01 §6.1.4 |
| S-HM-18 | L3 | TD への応答と解除 | TD・MRM 中の解除は運転者がハンドルを把持し、かつ attentive の場合のみ。attentiveness: (a) 視線が前方、(b) ミラーへの視線、(c) 頭部が運転タスクに向いている | R157-01 §6.2.5.2, §6.3.1.1 |
| S-HM-19 | L3 | 運転者の入力による TD | アクセル・ブレーキ・ウインカーの閾値超えで TD | R157-01 §6.3.4–§6.3.5 |
| S-HM-20 | L3 | オーバーライド | (a) 操舵、(b) システムより強いブレーキ、(c) システム制限内への加速 | R157-01 §6.3 |
| S-HM-21 | L3 | 意図しないオーバーライド・誤解除 | 誤解除の防止（§6.2.4）、誤解（意図しないオーバーライド） | R157-01 §6.2.4, Annex 4 §3.4.4(vi) |
| S-HM-22 | L3 | 起動条件と起動手段 | (a) 運転席に着座しベルト着用、(b) availability、(c) 故障なし、(d) DSSAD 作動、(e) 環境・インフラ条件。エンジン再始動後は off。専用の起動・解除手段 | R157-01 §6.2.1–§6.2.3 |
| S-HM-23 | L3 | EM 中の解除要求 | 危険がなくなるまで遅らせてよい | R157-01 §6.2.5.3 |
| S-HM-24 | L3 | 遷移中の挙動と表示 | 運転は継続。減速は可、停止は不可（必要な場合と 20 km/h 未満での haptic を除く）。停止したら 5 s 以内にハザード。「instruct the driver」、MRM 開始時に表示を変える | R157-01 §5.4.3, §6.4.3 |
| S-HM-25 | R185 | fallback user の availability と engagement | availability（起きていて正しく着座）、engagement（「(a) In contact with the steering control and, (b) Their gaze has been primarily directed to the driving task relevant area long enough」）、視線監視が一時的に使えない場合の代替手段 | R185 §6.2.2.1.6, §6.2.2.3.8.1–.2 |
| S-HM-26 | R185 | 危険な条件下での引継ぎの防止 | Annex 3「Prevention of takeover under unsafe conditions」 | R185 Annex 3 |
| S-HM-27 | R185 | system-initiated の解除が完了しない | Annex 3「Uncompleted system-initiated deactivation processes to manual driving」 | R185 Annex 3 |
| S-HM-28 | 全製品 | モード混乱（人の安全責任を呼び起こすモード変更） | UL 4600 §7.7「Mode changes that invoke human safety responsibility」（本文は【未確認】）。ISO 21448 §8.3.4 Handing over authority | UL4600 §7.7；ISO21448 序文 EXAMPLE 6, §8.3.4 |
| S-HM-29 | 全製品 | 予見可能な誤用（直接・間接） | 合理的に予見可能な直接誤用は potential triggering condition とみなす（§3.30 Note 4）。間接誤用は triggering condition ではなく、可制御性の低下や重大度の増加として扱う（§3.17 Note 5）。availability 基準の設定根拠 | ISO21448 §3.17 Note 3–5, §3.30 Note 4, §7.3.4；R157-01 §5.1.8 |
| S-HM-30 | 全製品 | 意図的な改造・改ざん | 「Intentional modification of the system」、意図的な改ざん | R171-01 Annex 3 §3.4.4(a)(iii)；R157-01 Annex 4 §3.4.4(vi) |
| S-HM-31 | 全製品 | 乗員・外部による乱用 | 乗員の誤用・誤操作、外部からの乗員への危害、外部からの車両への乱用（「objects placed on vehicles during operation」、損傷） | R185 §7.3.2.7 |
| S-HM-32 | 全製品 | 乗客の安全 | ベルト未着用、着席していない、ドア半開 | R185 §7.3.2.9；W-SR #45 |
| S-HM-33 | 全製品 | 他の交通参加者の反応の誤解 | 「lack of understanding of the reaction from the driver, passenger or other road users」 | R157-01 Annex 4 §3.4.4(iii)；NATM-GL §107(c)(ii) |
| S-HM-34 | 全製品 | 運転者監視の性能そのもの | 「verify the effective performance of the driver disengagement monitoring and warning system」 | R171-01 Annex 3 §4.3 |

UL 4600 §2.3.1 は、人による安全監督の有効性、遠隔操作の系全体の安全、引継ぎ・モード切替の最中と後のヒューマンファクター、人の DDT 寄与へのリスク低減クレジット、人の DDT 寄与を前提とする試作車の路上試験、非運転役割の人の能力の詳細、HMI の適切性・有効性の評価方法を対象外とする（ただし引継ぎを正しく実行するかは対象。§2.3.2–2.3.3 の例）。S-HM-01〜25 の HF 論証は R157・R171・R185 と ISO 21448 で補う【推定】。

### 3.7 ODD 境界・ODD exit のシナリオ

共通要件: ODD 条件の認識、起動条件の判定、条件外での起動防止、条件喪失で fallback、「anticipate and safely respond to foreseeable exits」（R185 §6.1.5.1–.5）。ODD exit の定義は「(a) the presence of one or more ODD conditions outside the limits … (b) the absence of one or more conditions required」（R185 §2.12.1）。試験は「correct ADS operation within the ODD, across ODD boundary and responses outside ODD boundary (e.g. reject attempts to engage outside ODD)」（ISO34503 §7.3）。R157 の TD は計画された事象（MRM が事象の前に停止まで完了する時期）と計画外の事象（検知した時点）で分ける（§5.4.2.1–.2）。R171 は App.4 §2.1 で道路属性ごとに「Considered a system boundary? / will not be able to respond / able to respond upon detection / able to provide an early warning」を申告する。

| ID | 境界事象 | 計画/計画外 | R171（L2+） | R157（L3） | R185 | 出典 |
|---|---|---|---|---|---|---|
| S-OD-01 | 高速道路の終端（一般道への接続） | 計画 | App.4「End of highway」を申告。§5.3.7.2.5.3.1 の高速道路の境界 | 計画された事象の TD（§5.4.2.1）。Annex 6「End of motorway」 | §6.1.5.5 予見可能な exit | R171-01 App.4；R157-01 §5.4.2.1, Annex 6；R185 §6.1.5 |
| S-OD-02 | ODD 外での起動の試み（不適な高速道路区間、都市環境、天候・時間帯が条件外） | — | 境界外では起動しない（Detecting and Reaching DCAS boundaries） | Annex 6 の「Prevention of activation」（M / M / R） | §6.1.5.3 条件外での起動防止 | R157-01 Annex 6 Table A6/1；R171-01 Table A4/1；ISO34503 §7.3 |
| S-OD-03 | 天候の急変（雨量の増加、降雪の開始、濃霧、突然の嵐） | 計画外 | 境界への接近（視界・路面の変化）を公道で確認（§4.3.1） | 計画外の TD（§5.4.2.2）。Annex 6「環境条件の変化」（R） | ODD exit。Annex 7 §1.2（突然の嵐） | UL4600 §2.2.2（未予報の雪）；R171-01 Annex 4 §4.3.1；R157-01 Annex 6；R185 Annex 7 §1.2；W-SR #43 |
| S-OD-04 | 路面状態の変化（凍結、冠水、積雪） | 計画外 | 同上 | 計画外の TD | 依存条件（「reduced speed in icy weather」） | JAMA4 §3.4.3.3.1；R185 §7.3.2.5 |
| S-OD-05 | 照明条件の変化（日没、トンネル、停電、逆光） | 計画外 | 時間帯と照度（§4.3.1） | — | §6.1.5 | R171-01 Annex 4 §4.3.1；W-SR #44；NATM S.3.C |
| S-OD-06 | 工事区間・車線規制・車線閉鎖の出現 | 計画外（地図にない場合） | App.4（Long-Term Construction zone、Temporary lane ending）。§5.3.7.2.5.3.1（work zones、lane reductions、lane closures） | Annex 6（Work zone、閉鎖車線、R） | §6.1.5 | R171-01 App.4；R157-01 Annex 6；JAMA4 図66（古い地図） |
| S-OD-07 | 料金所への接近 | 計画 | App.4「Toll station」 | Annex 6（Toll station、R） | §6.1.5 | R171-01 App.4；R157-01 Annex 6 |
| S-OD-08 | 区画線の消失・摩耗・隠れ | 計画外 | 境界の種類（区画線、道路端、片側線）の試験。HOR 保留では区画線が一時的に検知できない場合の継続戦略 | §5.3(d) | §6.1.5。transient なら exit でない（GL-2024 脚注19） | R157-01 Annex 5 §5.3(d)；R171-01 Annex 4 §4.2.5.1.1, Annex 3 §4.1.3.2；UL4600 §2.2.2；W-SR #46 |
| S-OD-09 | 交通流の速度が ODD の速度範囲を外れる（上限超過、または低速 ODD での渋滞解消） | 計画外 | 最低・最高速度を申告（§9.1.1） | 最高 130 km/h、60 km/h 超は MRM LC が条件（§5.2.3.1） | §6.1.5 | JAMA4 §3.1.1.1（車速範囲）；R157-01 §5.2.3.1；R171-01 §9.1.1 |
| S-OD-10 | 地図・GNSS・交通データが得られない | 計画外 | — | 起動条件の喪失で直ちに TD（§6.2.3） | §6.1.5.4 | PG-SB 表3（起動禁止条件）；JAMA4 図66/68 |
| S-OD-11 | センサ性能の低下で ODD 境界を判定できない | 計画外 | 境界の検出（§5.3.5） | Annex 4 §4.1.2.1「when the system reaches the ODD boundaries」 | Annex 7 Table 5「Fail to identify ODD boundary」（原因「heavy rain/fog」）→「Safely stop in lane of travel」、4 m/s² 以下 | R185 Annex 7 Table 5；R157-01 Annex 4 §4.1.2.1 |
| S-OD-12 | 道路特性の変化（分離がなくなる、歩行者許可、ラウンドアバウト、交差点、対面通行区間） | 計画 | Highway / Non-Highway の切替（§9.1.2） | §5.3(f) | §6.1.5 | R157-01 Annex 5 §5.3(f)；ODD-43【推定】 |
| S-OD-13 | Y 字分岐で ODD 外の経路に入る | 計画 | — | §5.3(a) | §6.1.5 | R157-01 Annex 5 §5.3(a) |
| S-OD-14 | 突然の ODD exit・頻繁な起動と解除 | — | — | — | 「strategies to limit sudden ODD exits and frequent activation and deactivation situations」 | R185 §7.3.2.8 |
| S-OD-15 | 地震・災害による通行止めや緊急停止の要請 | 計画外 | — | 計画外の TD | §6.1.5 | 【推定】ODD-42 と同じ理由。資料に記載なし |
| S-OD-16 | ODD exit ではない一時的な変化（短い区画線の途切れなど） | — | — | — | GL-2024 脚注19。SPI の仮定例「Tolerates gaps of up to X meters in lane markings」 | GL-2024 脚注19；K-L109 |
| S-OD-17 | 依存条件（例: 凍結時の減速） | — | — | — | §7.3.2.5 | R185 §7.3.2.5 |
| S-OD-18 | ODD の出入り前後の利用者インタラクション | 計画 | — | — | 実路ルートは ODD 進入前・進入時・退出後を含む（§7.3.2.15）。confirmatory real-world test は ODD の内側と外側の両方（§8.3.3.4） | R185 §7.3.2.15(c)(d), §8.3.3.4 |
| S-OD-19 | 地理的境界（ジオフェンス、国・地域） | 計画 | — | — | §7.3.1.3(a) | MLIT-GL (1)；R185 §7.3.1.3 |
| S-OD-20 | ODD exit が見込まれる時の車線変更 | 計画 | — | TD が見込まれる場合は通常の LCP を開始しない（§5.4.2.4） | — | R157-01 §5.4.2.4 |
| S-OD-21 | expected operating conditions と ODD の差（ODD 外の条件に遭遇しうる頻度） | — | — | — | §7.3.2.6 | R185 §7.3.2.6；ISO34503 §5（TOD / COD） |

### 3.8 クリティカリティ現象（横断的な修飾子）

VVM の CP は「a concrete influencing factor in a scenario (or a combination thereof) which is associated with increased criticality」（VVM-D08 Def.2）。3.2〜3.7 の行に掛ける修飾子として使う。OWL 版は 298 CP（AUTO-CP）、Neo4j 版は 299 CP（D08 §4.2.1.1、2022-03-31）。**下表の高速道路サブセットは研究ノートの選別（[推論]）で【推定】**。ラベルは原文を短縮したもの（正式ラベルは sc_eu_scenarios 付録A）。

| 種別 | CP（原文ラベル） | 適用先 |
|---|---|---|
| 合流・割込み・車線変更 | CP_314 Auffahren auf die Autobahn / CP_315 Merging at lane end / CP_316 Merging into an occupied lane / CP_317 Cut-in in front of ego-vehicle / CP_318 Ausscheren vor dem Ego-Fahrzeug / CP_96 riskanter Fahrstreifenwechsel / CP_94 Overtaking On Right Side / CP_169 Missachtung des Reißverschlussverfahrens | S-HW-03, 04, 11, 13, 42, 43 |
| 縦方向 | CP_103 Starkes Bremsmanöver / CP_104 Unexpected Braking / CP_163 High Relative Speed / CP_148 Unnecessary Slow Driving / CP_161 Excessive Speed / CP_151–153 Small Distance（前・後・側方） | S-HW-01, 02, 25, 29, 57 |
| 渋滞・交通状況 | CP_288 Stau / CP_298 Stau auf Autobahnauffahrten / CP_299 Stau auf Autobahnabfahrten / CP_300 Partial traffic jam / CP_301 Hohe Verkehrsdichte / CP_291 Rescue alley formed on wrong side | S-HW-25, 26, 39 |
| 逆走・異常行動 | CP_98 Falschfahrer / CP_140 Aggressive Driving / CP_280 Drängeln / CP_138 Distracted / CP_144 Missing Indicator | S-HW-38, 03, 07 |
| 路上物体・車両異常 | CP_10 Cargo/trash On Road / CP_327 Fahrzeugteile / CP_85 Immobilized Vehicle / CP_24 Accident Site / CP_83 Wild Animal / CP_254 Eisplatten auf LKW Dach / CP_281 Insecured Load / CP_306 Overhanging load / CP_308 Broken tires | S-HW-34, 35, 36, 45 |
| インフラ | CP_63 Lane Closure / CP_75 Narrow Construction Site Passage / CP_76 Temporary Opposite Lane / CP_46 Inappropriate Lane Markings / CP_64 Degraded Lane Markings / CP_319 Mautstelle / CP_67 Tunnel / CP_249 Driving On Bridge / CP_247 Driving Below Bridge / CP_45 Kuppe / CP_171–173 勾配・曲率 / CP_193 Aquaplaning | S-HW-41, 44, 53；S-OD-06, 08；S-VM-01〜06 |
| 環境・知覚 | CP_20 Blendung durch Sonnenlicht / CP_192 Fernlicht-Blendung / CP_61 Gischt / CP_13 Fog / CP_295 Heavy Rain / CP_15 Schnee / CP_203 Icy Road / CP_14 Wind（CP_321–326）/ CP_229 Layer On Sensor Cover / CP_235 Sensor Crosstalk / CP_220 Low RCS / CP_244 跨道構造物の高さ誤分類 / CP_248 Mehrwegeempfang / CP_217 Metallenes Objekt (Gullydeckel) / CP_28 Occluded Vehicle / CP_59 Blind Spot | S-PD 全般；S-VM-04 |
| 緊急車両 | CP_117 Behavior of Emergency Vehicles / CP_170 Blaulicht und Sirene | S-HW-39 |

**最上位 13 カテゴリ**（AUTO-CP）: CP_284 Behavior Of TP / CP_293 Intersecting Planned Paths Of TPs / CP_150 Small Distance / CP_255 Behaviour of special TP / CP_272 Abnormale Perzeption / CP_274 Adverse Environmental Condition / CP_275 Abnormaler Fahrzeugzustand / CP_278 Entitiy In Scene / CP_286 Besondere bauliche Gegebenheiten / CP_287 Besondere Verkehrskonstellation / CP_164 External Force / CP_113 Presence Of VRUs With Road Access / CP_77 (Bau-)Stelle mit manueller Verkehrsregelung。全 298 件は研究ノート sc_eu_scenarios 付録A。

**GIDAS 人間リスク上位 20 CP**（Severity ≥ 1、事故 / 10⁹ km。ドイツ都市部の乗用車関与事故 n = 15 417 による。Risk_Human = P(CP|OD)·P(Accident|CP,OD)·P(Severity|…)。VVM-D08 §3.1.2 Fig.5）。都市データのため自専道への転用は【推定】で、下表の「自専道」列は本書の判断。

| 順位 | CP | 値 | 自専道 | 適用先 |
|---|---|---|---|---|
| 1 | Strong Braking Maneuver of TP | 476 | ● | S-HW-02, 25, 29 |
| 2 | Intersection | 457 | — | S-GR |
| 3 | Intersecting planned Trajectories of TPs | 455 | ● | S-HW-03, 07, 11 |
| 4 | Presence of VRUs with Road Access | 373 | △ | S-HW-37 |
| 5 | Speed | 258 | ● | 全 S-HW |
| 6 | Reduced Friction on Road | 203 | ● | S-VM-05〜09 |
| 7 | Road Weather | 200 | ● | S-PD-30〜35, S-OD-03 |
| 8 | Occlusion | 189 | ● | S-HW-27, S-PD-55〜61 |
| 9 | High Relative Speed | 179 | ● | S-HW-03, 05, 25 |
| 10 | Non-Ego-TP violating Right of Way | 168 | ● | S-HW-11, 42 |
| 11 | Presence of URUs with Road Access | 167 | △ | S-HW-37 |
| 12 | Degraded Road Quality | 136 | ● | S-VM-10〜13 |
| 13 | Bad Road Surface | 132 | ● | S-VM-10〜13 |
| 14 | Dark Clothing of VRU | 126 | △ | S-PD-53 |
| 15 | Passing of Parking Vehicle | 113 | △（路肩の故障車） | S-HW-45 |
| 16 | Small Distance | 108 | ● | S-HW-02, 46 |
| 17 | Small Distance to TP | 108 | ● | 同上 |
| 18 | Subject on Road | 98 | △ | S-HW-36, 37 |
| 19 | Pedestrian on Road | 96 | △ | S-HW-37 |
| 20 | Overtaking | 84 | ● | S-HW-58 |

頻度の例（D08 表2）: Intersecting Planned Trajectories 55.1%、Non-Ego-TP violating Right of Way 20.3%、Occlusion 22.9%。候補 166 CP のうち 116 を GIDAS で同定（Babisch et al. 2023）。

### 3.9 行動コンピテンシーのチェックリスト

**R185 Annex 7 Table 1（対象物 × イベント）→ シナリオ行**

| ID | Objects | Events / interactions | 自専道 | 対応行 |
|---|---|---|---|---|
| BC-01 | Vehicles（cars, light trucks, heavy trucks, buses, motorcycles） | Lead vehicle decelerating | ● | S-HW-02, 10, 18 |
| BC-02 | 〃 | Lead vehicle stopped | ● | S-HW-25, 30, 45 |
| BC-03 | 〃 | Lead vehicle accelerating | ● | S-HW-01, 02（加速側） |
| BC-04 | 〃 | Changing lanes | ● | S-HW-07, 08 |
| BC-05 | 〃 | Cutting in | ● | S-HW-03, 11, 19 |
| BC-06 | 〃 | Turning | — | EX-04, S-GR |
| BC-07 | 〃 | Encroaching opposite vehicle | △（逆走） | S-HW-38 |
| BC-08 | 〃 | Encroaching adjacent vehicle | ● | S-HW-46 |
| BC-09 | 〃 | Entering roadway | ● | S-HW-11, 42, 56 |
| BC-10 | 〃 | Cutting out | ● | S-HW-04, 12, 20, 27 |
| BC-11 | Pedestrians | Crossing road inside / outside crosswalk、Walking on sidewalk/shoulder | △ | S-HW-37, S-GR-20〜27 |
| BC-12 | Cyclists | Riding in lane / adjacent lane / dedicated lane / sidewalk・shoulder、Crossing road | — | S-GR-35 |
| BC-13 | Animals | Static in lane、Moving into/out of lane、Static/moving in adjacent lane、on shoulder | ● | S-HW-36 |
| BC-14 | Debris | Static in lane | ● | S-HW-34 |
| BC-15 | Other dynamic objects（例 shopping cart） | Static in lane、Moving into/out of lane | ● | S-HW-35 |
| BC-16 | Traffic signs | Stop / Yield / Speed limit / Crosswalk / Railroad crossing / School zone | △（Speed limit） | S-HW-51 |
| BC-17 | Vehicle signals | Direction indicators（GL-2024 は「Turn signals」） | ● | S-HW-03, 07（ウインカー）, R157 4.6.5 |

**R185 Annex 7 Table 2（イベント → 要素的コンピテンシー）**

| ID | Event | Response | 対応行 |
|---|---|---|---|
| BC-18 | Lead vehicle decelerating | Follow vehicle, decelerate, stop | S-HW-02 |
| BC-19 | Lead vehicle stopped | Decelerate, stop | S-HW-30 |
| BC-20 | Lead vehicle accelerating | Accelerate, follow vehicle | S-HW-02 |
| BC-21 | Lead vehicle turning | Decelerate, stop | S-GR |
| BC-22 | Vehicle changing lanes | Yield, decelerate, follow vehicle | S-HW-07, 08 |
| BC-23 | Vehicle cutting in | Yield, decelerate, stop, follow vehicle | S-HW-03 |
| BC-24 | Opposite vehicle encroaching | Decelerate, stop, shift within lane, shift outside lane | S-HW-38 |
| BC-25 | Adjacent vehicle encroaching | Yield, decelerate, stop | S-HW-46 |
| BC-26 | Lead vehicle cutting out | Accelerate, decelerate, stop | S-HW-04 |
| BC-27 | Pedestrian crossing road | Yield, decelerate, stop | S-HW-37 |
| BC-28 | Cyclist riding in lane | Yield, follow | S-GR |
| BC-29 | Cyclist crossing road | Yield, decelerate, stop | S-GR |

導出は ODD Analysis → Driving interactions analysis → OEDR analysis の 3 段階（R185 Annex 7 §2.1）。Table 3–5 のマッピング列（nominal: ODD Element / Driving Behaviour / Traffic Rule / ADS Requirements / Behavioural Competency / Test Scenario。critical: STPA 型。failure: §3.5）を各行の claim の型に使う。

**R185 §6.1 の DDT 要件 → シナリオ行**

| 条項 | 要件 | 対応行 |
|---|---|---|
| 6.1.1 | ODD 内で DDT 全体を遂行 | 全行 |
| 6.1.2.1 | 衝突を起こさない（因果が確定すれば不適合） | S-HW 全般 |
| 6.1.2.2 | リスクに応じた運転（予見、速度適応、縦横の距離維持） | S-HW-35, 47, 49, S-OD-17 |
| 6.1.2.3 | 交通流を不当に乱さない | S-HW-05, 13, 58 |
| 6.1.2.4 | OEDR | S-PD 全般 |
| 6.1.2.5 | 緊急車両 | S-HW-39 |
| 6.1.2.6 | 交通規則の遵守 | S-HW-51, 52 |
| 6.1.2.7 | 他の交通参加者との安全な相互作用 | S-HW-37, 48 |
| 6.1.2.8 | safety-relevant object との衝突回避 | S-HW-30〜36 |
| 6.1.2.9 | 作動状態の表示（法令による場合） | S-FL-21 |
| 6.1.2.10 | 乗客の要求による安全停止 | S-HM-32 |
| 6.1.2.11 | road safety agent の指示 | S-HW-40 |
| 6.1.3.1–.3 | critical での nominal 継続、被害軽減、衝突後の MRC・停止・再発進しない | S-HW 全般, S-FL-36 |
| 6.1.4.1–.4 | failure での nominal 継続、検知、fallback または適応、remote termination | S-FL-01〜40 |
| 6.1.5.1–.5 | ODD 境界 | S-OD 全般 |
| 6.1.6.1–.3 | MRC（ADSF-2 の fallback は MRC、利用者による中断を許容可。ADSF-1 は system-initiated deactivation が完了しなければ MRC。MRC 到達後は利用者が操作可能） | S-FL-30〜34, 41, 43 |

**Waymo Safety Report Appendix A の 47 項目**（NHTSA 推奨 28 + Waymo 追加の例示 19。W-SR は「a subset of Waymo's behavioral competencies」と明記。「自専道」列は研究ノートの太字判定［推論］を基に本書が付けた【推定】）

| # | 項目（原文） | 自専道 | 対応行 |
|---|---|---|---|
| W-01 | Detect and Respond to Speed Limit Changes and Speed Advisories | ● | S-HW-51 |
| W-02 | Perform High-Speed Merge (e.g., Freeway) | ● | S-HW-13 |
| W-03 | Perform Low-Speed Merge | △ | S-HW-56 |
| W-04 | Move Out of the Travel Lane and Park (e.g., to the Shoulder for Minimal Risk) | ● | S-FL-33 |
| W-05 | Detect and Respond to Encroaching Oncoming Vehicles | △ | S-HW-38 |
| W-06 | Detect Passing and No Passing Zones and Perform Passing Maneuvers | ● | S-HW-58 |
| W-07 | Perform Car Following (Including Stop and Go) | ● | S-HW-26 |
| W-08 | Detect and Respond to Stopped Vehicles | ● | S-HW-30 |
| W-09 | Detect and Respond to Lane Changes | ● | S-HW-07, 08 |
| W-10 | Detect and Respond to Static Obstacles in the Path of the Vehicle | ● | S-HW-34 |
| W-11 | Detect Traffic Signals and Stop/Yield Signs | — | S-GR |
| W-12 | Respond to Traffic Signals and Stop/Yield Signs | — | S-GR |
| W-13 | Navigate Intersections and Perform Turns | — | S-GR |
| W-14 | Navigate Roundabouts | — | S-GR |
| W-15 | Navigate a Parking Lot and Locate Spaces | — | S-GR-65 |
| W-16 | Detect and Respond to Access Restrictions (One-Way, No Turn, Ramps, etc.) | ● | S-OD-13 |
| W-17 | Detect and Respond to Work Zones and People Directing Traffic … | ● | S-HW-44, 40 |
| W-18 | Make Appropriate Right-of-Way Decisions | ● | S-HW-11, 42 |
| W-19 | Follow Local and State Driving Laws | ● | T-24 |
| W-20 | Follow Police/First Responder Controlling Traffic | ● | S-HW-40 |
| W-21 | Follow Construction Zone Workers Controlling Traffic Patterns | ● | S-HW-40, 44 |
| W-22 | Respond to Citizens Directing Traffic After a Crash | ● | S-HW-45 |
| W-23 | Detect and Respond to Temporary Traffic Control Devices | ● | S-HW-44, S-PD-49 |
| W-24 | Detect and Respond to Emergency Vehicles | ● | S-HW-39 |
| W-25 | Yield for Law Enforcement, EMT, Fire, and Other Emergency Vehicles at Intersections… | — | S-GR |
| W-26 | Yield to Pedestrians and Bicyclists at Intersections and Crosswalks | — | S-GR |
| W-27 | Provide Safe Distance From Vehicles, Pedestrians, Bicyclists on Side of the Road | ● | S-HW-37, 45 |
| W-28 | Detect/Respond to Detours and/or Other Temporary Changes in Traffic Patterns | ● | S-OD-06 |
| W-29 | Moving to a Minimal Risk Condition When Exiting the Travel Lane is Not Possible | ● | S-FL-31 |
| W-30 | Perform Lane Changes | ● | S-HW-05〜08 |
| W-31 | Detect and Respond to Lead Vehicle | ● | S-HW-02 |
| W-32 | Detect and Respond to a Merging Vehicle | ● | S-HW-11 |
| W-33 | Detect and Respond to Pedestrians in Road (Not Walking Through Intersection or Crosswalk) | ● | S-HW-37 |
| W-34 | Provide Safe Distance from Bicyclists Traveling on Road | — | S-GR |
| W-35 | Detect and Respond to Animals | ● | S-HW-36 |
| W-36 | Detect and Respond to Motorcyclists | ● | S-HW-48 |
| W-37 | Detect and Respond to School Buses | — | S-GR |
| W-38 | Navigate Around Unexpected Road Closures | ● | S-OD-06 |
| W-39 | Navigate Railroad Crossings | — | S-GR |
| W-40 | Make Appropriate Reversing Maneuvers | — | — |
| W-41 | Detect and Respond to Vehicle Control Loss (e.g. reduced road friction) | ● | S-VM-05〜09 |
| W-42 | Detect and Respond to Conditions Involving Vehicle, System, or Component-Level Failures or Faults (e.g. power failure, sensing failure, sensing obstruction, computing failure …) | ● | S-FL-01〜15 |
| W-43 | Detect and Respond to Unanticipated Weather or Lighting Conditions Outside of Vehicle's Capability | ● | S-OD-03, 05 |
| W-44 | Detect and Respond to Unanticipated Lighting Conditions (e.g. power outages) | ● | S-OD-05 |
| W-45 | Detect and Respond to Non-Collision Safety Situations (e.g. vehicle doors ajar) | ● | S-HM-32 |
| W-46 | Detect and Respond to Faded or Missing Roadway Markings or Signage | ● | S-OD-08 |
| W-47 | Detect and Respond to Vehicles Parking in the Roadway | ● | S-HW-45 |

**Waymo Appendix B の衝突回避カテゴリ**（NHTSA 2015 の分布: 追突 29%、交差点の右左折・横断 24%、路外逸脱 19%、車線変更 12%）: Rear-end（停止した先行車、故障車、低速定速の先行車、低速から強く制動、加速する先行車、割込み・私道からの進出、減速、後退する他車、駐車中の他車）→ S-HW-02, 25, 30, 45, 50, 57。Road Departure（直線・曲線、区画線あり・かすれ・欠落、湿潤路、後退する他車）→ S-OD-08, S-VM-03, 05, S-HW-50。Lane Change（同方向の旋回・駐車・LC・ふらつき・合流）→ S-HW-07, 11, 47。Intersection → S-GR-62。

### 3.10 一般道（拡張）

**JAMA 図23 の交差点セル No41–58**（行と列の見出しと記号は原図で確認済み。列の割付け〔動作 × Same/Crossed/On coming〕は表 D-3 と一致。各セル内でどの車がどう動くかの詳細は【未確認】）

| ID | JAMA | 自車 | 周辺車両の動作 × 方向 | 記号 | 出典 |
|---|---|---|---|---|---|
| S-GR-01 | No41 | 直進 | 直進・Same | — | JAMA4 図23 |
| S-GR-02 | No42 | 直進 | 直進・Crossed（交差方向から） | dr0 | 同上（SAKURA-DB FY24 実装対象） |
| S-GR-03 | No43 | 直進 | 直進・On coming | — | 同上 |
| S-GR-04 | No44 | 直進 | LC/Swerving・Same | — | 同上 |
| S-GR-05 | No45 | 直進 | LC/Swerving・Crossed | — | 同上 |
| S-GR-06 | No46 | 直進 | LC/Swerving・On coming | — | 同上 |
| S-GR-07 | No47 | 直進 | 旋回・Same | — | 同上 |
| S-GR-08 | No48 | 直進 | 旋回・Crossed | — | 同上 |
| S-GR-09 | No49 | 直進 | 旋回・On coming | — | 同上 |
| S-GR-10 | No50 | 旋回 | 直進・Same | — | 同上 |
| S-GR-11 | No51 | 旋回 | 直進・Crossed | — | 同上 |
| S-GR-12 | No52 | 旋回 | 直進・On coming | — | 同上（SAKURA-DB FY24 実装対象） |
| S-GR-13 | No53 | 旋回 | LC/Swerving・Same | — | 同上 |
| S-GR-14 | No54 | 旋回 | LC/Swerving・Crossed | — | 同上 |
| S-GR-15 | No55 | 旋回 | LC/Swerving・On coming | — | 同上 |
| S-GR-16 | No56 | 旋回 | 旋回・Same | — | 同上 |
| S-GR-17 | No57 | 旋回 | 旋回・Crossed | — | 同上 |
| S-GR-18 | No58 | 旋回 | 旋回・On coming | — | 同上 |
| S-GR-19 | No3, 6, 7, 8, 11, 14, 15, 16, 19, 22, 25, 28, 31, 34, 37, 40 | 単路・合流・分岐 | 対向・スワービング・U ターン（自専道で除外した 16 セル） | dy0、dSWx、dSWy、dUT | JAMA4 図23, §3.4.1.5；JARI-2024 §2.2；JARI-2026 §3.1.1（除外の選別は研究ノート sc_jama_akura §2.4.3 の【推定】） |

**歩行者 8 パターン**（JAMA4 §3.4.1.8 表2。道路環境 = Non intersection / Intersection、自車挙動 = 単路で Go straight と Lane change、交差路で Go straight と Turn、歩行者行動 = On driving path（停止、左方向、右方向）/ Into driving path（左方向、右方向）。経路外で停止しているだけなら Critical にならない。スワービングは回避行動とみなして除外。パラメータは vp、vv、dx0、dry0、θp（表3）。8 = 4（道路環境 × 自車挙動）× 2（On / Into）。表 D-7（D.4.3）も同じ 4 行 × 2 列で事故パターンを照合している）

| ID | 道路環境 | 自車 | 歩行者 | 出典 |
|---|---|---|---|---|
| S-GR-20 | Non intersection | Go straight | On driving path（停止・左・右） | JAMA4 表2 |
| S-GR-21 | Non intersection | Go straight | Into driving path（左・右） | 同上 |
| S-GR-22 | Non intersection | Lane change | On driving path | 同上 |
| S-GR-23 | Non intersection | Lane change | Into driving path | 同上 |
| S-GR-24 | Intersection | Go straight | On driving path | 同上 |
| S-GR-25 | Intersection | Go straight | Into driving path | 同上 |
| S-GR-26 | Intersection | Turn | On driving path | 同上 |
| S-GR-27 | Intersection | Turn | Into driving path | 同上 |

網羅性: 歩行者は ITARDA、IGLAD、オーストラリア DCA の事故パターンと照合（D.4.3）。

**二輪車固有（Annex B）**: 自車と同一車線内の左右 2 位置 [L][R] を追加する。各国の法規に依存する（JAMA4 §3.4.1.6, B.1）。自専道の二輪（S-HW-48）にも適用する。

| ID | 動き | 出典 |
|---|---|---|
| S-GR-28 | (a) 前方位置 1 から減速して [L]/[R] へ | JAMA4 B.1 |
| S-GR-29 | (b) 後方位置 2 から加速して [L]/[R] へ | 同上 |
| S-GR-30 | (c) 位置 3〜8 から車線変更して [L]/[R] へ | 同上 |
| S-GR-31 | (d) [L]/[R] から自車への横接近 | 同上 |
| S-GR-32 | (e) [L]/[R] から前方への前進 | 同上 |
| S-GR-33 | (f) [L]/[R] から後方への後退 | 同上 |
| S-GR-34 | (g) [L]/[R] での並走 | 同上 |

**その他の一般道ケース**

| ID | ケース | 内容 | 出典 |
|---|---|---|---|
| S-GR-35 | 自転車 | 一般車両と同じ構造（図21/22）を適用。日本では「車線のない狭い道路」を右側通行するケースもある。自転車事故データで 99.85% をカバー | JAMA4 §3.4.1.6, D.4.2 |
| S-GR-36 | 複合シナリオ（Annex C） | 回避トリガ → 回避領域 → 回避領域へのカットイン車両 → 道路環境（主要道路・合流レーン・分岐レーン・ランプ、自車位置と車線数）。例: 先行車の急減速 → 自車の回避 → 回避エリアへの別車両のカットイン。**自専道にも適用**（S-HW-28） | JAMA4 §3.4.1.7 図25, C.1〜C.2.4 |
| S-GR-37 | VVM FUC 1.0 | Left turn on an X-crossing with traffic lights | VVM-D09 Fig.5–16 |
| S-GR-38 | VVM FUC 1.1 | Traffic with Right of Way | 同上 |
| S-GR-39 | VVM FUC 1.2 | Traffic with Right of Way and Occlusion（トラックによる遮蔽） | 同上 |
| S-GR-40 | VVM FUC 1.3 | Dysfunctional Traffic Lights at Rush Hour | 同上 |
| S-GR-41 | VVM FUC 2.0 | Straight Passing of a T-Crossing with Pedestrian Crossing | 同上 |
| S-GR-42 | VVM FUC 2.1 | Traffic with Right of Way | 同上 |
| S-GR-43 | VVM FUC 2.2 | Pedestrian, Bicyclist, and Oncoming Traffic | 同上 |
| S-GR-44 | VVM FUC 2.3 | Occlusion of Bicyclist through Parking Cars | 同上 |
| S-GR-45 | VVM FUC 3.0 | Left Turn on a Bending Right of Way Crossing | 同上 |
| S-GR-46 | VVM FUC 3.1 | Traffic with Right of Way（バン） | 同上 |
| S-GR-47 | VVM FUC 3.2 | Traffic and Pedestrian with Right of Way | 同上 |
| S-GR-48 | VVM FUC 3.3 | Ambulance with Following Car | 同上（右側通行の国の左折。日本では右折に読み替える【推定】） |
| S-GR-49 | R171 4.2.5.2.7 | Stationary pedestrian ahead in lane（non-highway） | R171-01 Annex 4 |
| S-GR-50 | R171 4.2.5.2.8 | Stationary bicycle target ahead in lane | 同上 |
| S-GR-51 | R171 4.2.5.2.9 | Pedestrian crossing into path | 同上 |
| S-GR-52 | R171 4.2.5.2.10 | Bicycle crossing into path | 同上 |
| S-GR-53 | R171 4.2.5.2.11 | Pedestrian crossing in an intersection | 同上 |
| S-GR-54 | R171 4.2.5.2.12 | Bicycle crossing in an intersection | 同上 |
| S-GR-55 | R171 4.2.5.2.13 | VUT turns across path of oncoming vehicle | 同上 |
| S-GR-56 | R171 4.2.5.2.14 | VUT crosses straight path in intersection | 同上 |
| S-GR-57 | PEGASUS 拡張 ODD | Landstraße mit Gegenverkehr（対向車のある郊外路） | PG-SB 表4 |
| S-GR-58 | 〃 | Wildwechsel（動物の横断） | 同上 |
| S-GR-59 | 〃 | Kreuzung – geradeausfahrend（un-/geschützt） | 同上 |
| S-GR-60 | 〃 | Kreuzung – links abbiegen（un-/geschützt） | 同上 |
| S-GR-61 | 〃 | Überholen mit Gegenverkehr | 同上 |
| S-GR-62 | Waymo Appendix B Intersection | 保護交差点で右方・左方から来る車、非保護右左折時の対向車、信号無視・一時停止無視による横断経路衝突 | W-SR Appendix B |
| S-GR-63 | R152 / R131 の VRU 試験 | 歩行者（6.6）、自転車（R152 6.7） | R152 §6.6–6.7；R131 §6.6 |
| S-GR-64 | R152 の誤作動シナリオ | 交差点の右左折、前方車の右左折、ガードパイプのあるカーブと静止物、道路工事による車線変更 | R152 Annex 3 App.2 |
| S-GR-65 | 駐車場・路面電車 | 「今後新たな Annex を追加する予定」 | JAMA4 §3.4.1.2【未確認】（未発行） |

### 3.11 E2E / ML 固有のケース

前提: **JAMA Ver4.0 は学習型の計画・制御を扱わない**（「機械学習」「AI」「E2E」「ニューラル」は本文に該当なし。唯一「学習データに含まれず」が認識原理の列にある。JAMA4 表28〜30）。JARI は 2026 年 4 月から「高度な人工知能(AI)が運転を担うシステムの安全性評価」の事業を実施し、「頻繁なソフトウェアアップデートの事前の検証と事後のモニタリングが重要」とする（JARI-2026 §4.2。事業名と内容は【未確認】）。R185 は ML を明示しない（技術中立）が、オンライン学習を前提としない（¶6）。

| ID | ケース | 求められる扱い | 出典 |
|---|---|---|---|
| S-ML-01 | 分布シフト・OOD 入力 | 入力空間の定義と ODD の対応、不確かさの管理。ODD 除外事象への予期せぬ遭遇。「distribution shift」「out-of-distribution」の 8800 での扱いは【未確認】 | ISO8800 §9.5.2–9.5.3；UL4600 §2.2.2；JAMA4 表28〜30（S-PD-67） |
| S-ML-02 | 稀少クラス・edge case | 「a rare situation that still requires specific design attention」（例「unique road sign or an unexpected animal type on a highway」）。「a low-frequency occurrence … warrants specific design attention due to the potential severity」。外観の異なる車両（CP_310–313: Development mule、改造車、スライドドア車） | NATM-MD Annex I；GL-2024 §3.1.15；AUTO-CP |
| S-ML-03 | 訓練データの欠落・偏り | 「The effects of potentially inaccurate, incorrect, incomplete, or biased data, including test data, field report data, other validation data and machine learning training data」。データセットの安全分析。フィードバック対象「ML 訓練データのギャップ」 | UL4600 §2.2.1(c)；ISO8800 §11.4.3；K-L109 |
| S-ML-04 | データセットの検証・妥当性確認・保守 | データセットの要求、設計、実装、検証、妥当性確認、保守 | ISO8800 §11.4.4–11.4.9 |
| S-ML-05 | 再訓練による回帰 | 「re-training, re-validation, re-approval and re-deployment」。SW アップグレードごとの readiness determination。ADS の設計変更の変更管理 | ISO8800 §14.8.3；W-SM；R185 §7.1.6.2(c)(ii)；JARI-2026 §4.2 |
| S-ML-06 | 既知の試験ケースへの最適化（試験と学習データの漏洩） | 当局は「has not optimised the ADS for a set of known test cases」を確認する。ランダムサンプリング。固定の具体シナリオ集が学習データに漏れるとベンチマークとして効かない（提案書の【推定】） | R185 §8.3.2.3.3；NATM-GL §30；提案書 §4.2③ |
| S-ML-07 | 非決定性 | 非決定的・カオス的な側面の特定（MANDATORY）、確率モデルの分散と決定論的な再実行、反復評価（約 10 回、P95 変動 衝突 1.5%・重傷 0.6%） | UL4600 §5.4.3.1；R185 §7.2.1.3；W-CAT |
| S-ML-08 | オンライン学習 | 「ADS software does not include the use of online in-vehicle learning that self modifies system behaviour」を前提とする。車載での自己変更がないことを claim にする【推定】R185 の前提を A社の E2E で明示的に満たすため | R185 Introduction ¶6 |
| S-ML-09 | OTA の影響分析（R156 §7.1.1.1–.12） | .1 文書化と保管 / .2 初期・更新 SW 版（完全性検証データ）と HW の識別 / .3–.4 RXSWIN の前後と ECU 上の版の整合 / .5「any interdependencies of the updated system with other systems can be identified」/ .6 対象車両 / .7 構成との互換性 / .8 型式承認への影響 / .9 機能の追加・変更・有効化（(a) 情報パッケージ (b)「Test results no longer cover the vehicle after modification」(c) 型式承認への影響）/ .10 安全運行に必要な他システムへの影響 / .11 利用者への通知 / .12 当局への情報提供。再訓練版ごとに (b) をシナリオ DB の差分再実行で判定する（研究ノートの推論【推定】） | R156 §7.1.1；車両法 第99条の3 |
| S-ML-10 | 学習ログのシナリオ分類への写像 | 「Training ADS systems requires large volumes of data from driving logs and recordings. The same data resources can be used to test the behavioural competencies. The challenge is to map these into the scenario categories … One method … is to match them to existing abstract scenario libraries, and classify them to nominal, critical and failure scenarios.」 | R185 Annex 7 §2.2（goal-based） |
| S-ML-11 | 学習データと試験の共通語彙 | 走行ログを抽象シナリオの分類で整理し、「何を集めて学習するか」と「何を試験して網羅するか」を 1 つの分類で語る | 提案書 §4.2⑤ |
| S-ML-12 | 学習型の予測・計画の誤り | 「the unexpected behaviour due to decision making algorithm and/or divergent human expectations」。Planning / Prediction の節。Motion planning の ML 開発のベストプラクティス。planning algorithms の機能不十分 | ISO21448 序文, §7.3.2, §10.4；UL4600 §8.6–8.7；Aurora G1.2.3.3.4 |
| S-ML-13 | 意味のない入力変化への頑健性 | AI robustness =「ability to maintain an acceptable level of performance under the presence of semantically insignificant but reasonably expected changes to the input」。AI generalization（未知データでの性能） | ISO8800 §3.1 |
| S-ML-14 | 外部からの制御可能性（安全エンベロープ） | AI controllability =「ability of an external agent to control the AI element, its output or the behaviour of the item influenced by the AI output in order to prevent harm」。運用中の技術的方策 | ISO8800 §3.1, §14.6.2 |
| S-ML-15 | ML の性能指標と閾値 | 指標・測定・閾値の設計、典型的な ML 性能指標（Annex H）、定量目標と定性論証の役割 | ISO8800 §9.5.5, §8.6, Annex H |
| S-ML-16 | 仮想環境での学習モデル評価の妥当性 | 知覚の抽象化 3 段階（perfect perception / perception with perfect technology / perception with real technology）。Virtual testing vs physical testing。センサモデルが CP を再現できること | VVM-D08 Def.3–5；ISO8800 §12.5.5；VVM-D09 Table 1 |
| S-ML-17 | 学習フレームワーク・ツールの信頼 | AI 開発フレームワーク、ツール、データ駆動の訓練・評価の原則。AI を使うソフトウェアツールは 8800 の適用除外 | ISO8800 §15, §1 |
| S-ML-18 | 運用中のフィールドデータ収集と論証の再評価 | 運用中の継続的・定期的な論証の再評価、フィールドデータ収集、フィールドリスク評価、Silent Testing によるフィールドからの証拠 | ISO8800 §14.5, §14.7, §14.8.1；VVM-SB |
| S-ML-19 | 訓練時のモデルと車載のモデルの差（量子化・コンパイル・推論ランタイム） | 資料に記載なし。ツールの信頼（S-ML-17）と再現性（R185 §7.3.3.9.3「同じ SW/HW」）から、評価したモデルと出荷したモデルが同一であることの論証が要る | 【推定】ISO8800 §15 と R185 §7.3.3.9.3 からの導出 |
| S-ML-20 | 学習型の制御と規則のトリガ条件 | 21448 の EXAMPLE（高速道路で AEB が道路標識を先行車と誤認して制動）。学習型の認識が FP で誤制動する行を S-HW-33 と S-PD-29 に重ねる | ISO21448 §3.30 EXAMPLE |

---

## 4. Part III — 十分性・完全性の論証

### 4.1 JAMA Annex D: 事故データによるシナリオ体系の網羅性

| データ | 結果 | 出典 |
|---|---|---|
| ITARDA（日本）の対車両事故 | 緑セル（体系に含まれる）1,004,752 件、赤セル（詳細不明）1,128 件で **カバー率 99.89%**（D.4.1 本文）。表 D-4 は緑 1,004,307 件・赤 1,136 件と記載し、本文と件数が一致しない（カバー率はどちらも 99.89%）。ITARDA では合流部と分岐部を区別できないため Intersection に統合して集計 | JAMA4 D.4.1 本文, 表D-3/D-4 |
| ITARDA の自転車事故 | 緑 129,312 件、赤 200 件で **99.85%** | JAMA4 D.4.2 表D-5/D-6 |
| 歩行者（ITARDA、IGLAD、オーストラリア DCA） | 事故パターンと 8 シナリオを対応づけて検証 | JAMA4 D.4.3 |
| 比較対象 | GIDAS（独）、NHTSA Pre-Crash Typology | JAMA4 D.1, D.2 |
| 定義 | 「AD 車が遭遇し得る全事故場面（緑色セルおよび赤色セル）のうち、シナリオ体系によりカバーされている事故場面（緑セル）の割合」 | JAMA4 Annex D |

**この論証の限界**: 一般道を含む全事故での網羅で、自専道に限った網羅ではない。合流・分岐を区別できない。A社の ODD に限定して再実施できるかは要検討（研究ノート sc_jama_akura §5-7）。網羅するのは「体系に類型がある」ことで、各類型での性能ではない。Waymo も人の衝突 DB（FARS / CRSS / CISS）と NDS（SHRP2、ドラレコ）で既知の衝突モードの網羅を確認する（W-CAT）。

### 4.2 PEGASUS: クリティカリティとリスク受容

| 項目 | 内容 | 出典 |
|---|---|---|
| クリティカリティの定義 | 「Kritikalität wird hierbei als die Fahranforderungen definiert」。①横・縦の必要加速度 ②進路角修正の余裕（側方距離）③速度修正の余裕（前方距離）を正規化して統合。事故の重大度は含めない | PG-SB S.87–88 |
| VVM の定義 | 「Criticality (of a traffic situation) is the combined risk of the involved actors when the traffic situation is continued」。害を回避できる行動の量と逆相関 | VVM-D08 Def.1 |
| フィルタ | WTTC の閾値は 1 秒以上を推奨。割込みで有効な特徴量は WTTC、Time-Headway、Time-to-Steer、CI = v²/TTC。unkritisch / leicht kritisch / kritisch の 3 段階 | PG-SB S.91 |
| 探索の指標 | TTC、DTC、TTC_VCOL（TTC > 0 では TTC、TTC = 0 では −\|相対衝突速度\|）。距離、TTC、TTR | PG-SB S.100–101, S.115 |
| 論理シナリオ内の流れ | 「sensitivity analysis > optimization > variance/probability based robustness analysis > keeping margin of safety」。重要パラメータは「in many cases … between 10 and 20」 | PG-M p.7 |
| 残余衝突確率 | 衝突しない側でクリティカリティを上げ（TTC = 1.0, 0.5, 0.1, 0.01, 0.001 s）、確率の勾配から上限を推定。「The scatter of the estimator for the probability of collisions should not fall below a limit (~20%)」 | PG-M p.8 |
| 行動安全性評価（BSA） | Stufe 1 安全距離の遵守 → 2 衝突チェック → 3 因果性評価（自動判定できなければ専門家）→ 4 衝突を適切に緩和したか。総合判定は「PASS-」などの段階付き | PG-SB S.138 |
| マクロな受容基準 | 利用者要求 2.2·10⁻⁹ kd/km、非利用者の新リスク 6.3·10⁻¹⁰ kd/km、社会要求 1.8·10⁻⁹ kd/km など。ただしリスク受容基準から安全要求を導くことも、それを証明するシナリオ集合を決めることもできない | PG-SB 表7, S.77 |
| 論証の完全性基準 | 層ごとに Validität / Vollständigkeit, Stimmigkeit / Rückverfolgbarkeit / Adäquatheit, Zuverlässigkeit, Reproduzierbarkeit / Korrektheit, Repräsentativität。Relevanz 尺度 D 未公開 〜 A 公開規格 | PG-SB §2.4 表17–18 |

### 4.3 R185 の基準、Waymo の受入基準、NIEON

R185 の完全性 (a)–(g) と堅牢性 (a)–(h) は §1.2、Waymo の 5 次元と NIEON は §1.4 と §1.7（RD-06）に示した。十分性に直接関わる追加事項:
- 仮想試験でカバレッジを示す場合は「critical scenarios and low probability events … shall include unavoidable collision scenarios」（R185 §8.3.2.4.2.3）。
- トラックでは「at least part of the scenario tested via track testing includes critical scenarios replicating conditions that could result in a collision」（R185 §8.3.2.4.3.2）。
- NIEON が「too easy / unavoidable」となるシナリオは過剰にサンプルしない。反応時間水準を変え、単一比率の z 検定で識別力を確認する（W-CAT）。
- 回避操作の結果として起きる二次衝突は CAT の範囲外（W-CAT）。

### 4.4 統計的な論証とその限界

| 論証 | 主張できること | 限界 | 出典 |
|---|---|---|---|
| 走行距離 | 事故率の上限 | 「95%の有意性で保証するためには 110 億マイル（約 177 億 km）」。交通・環境条件が要因を網羅する保証がなく透明性も低い | JAMA4 §1.4.1 |
| 手動運転車との比較（全体目標） | 全体のリスクが増えない | 比較データの代表性が要る（UK-SoSP 原則 10）。英国は数値目標を置かない（統計的に有意なデータの不足、KSI が lagging 指標） | R157-01 Annex 4 §3.4.4(a)（(b) シナリオ別の立証と併せて必須）；R185 §7.3.2.16(a)(iii)（比較分析を行った場合）；UK-SoSP |
| 規模による信頼度の成長 | 展開規模とともに統計的信頼度が上がる | 市場投入前の主張にはならない | W-CC §3.1 |
| 集計レベルの AC | aggregate の率 | 「aggregate measures … may not draw out some forms of risk, such as event-level performance in single scenarios」 | W-CC §2.3.5 |
| ゲートの検出率 | 10 件中 10 件の検出でも、片側 95% の下限で約 74% しか言えない | 試験数の不足 | 提案書 §8.8 |
| 残余衝突確率の外挿 | 論理シナリオ単位の上限 | 推定量のばらつき（~20%）、シナリオ空間全体の合成は別論証 | PG-M p.8 |

### 4.5 未知の危険シナリオの探索（SOTIF Area 3）

| 手段 | 内容 | 出典 |
|---|---|---|
| 解析 | FTA / FMEA / STPA で Area 3 を発見し Area 2 に移す。「Area 3 represents a core challenge in SOTIF」 | NHTSA-SOTIF §2.1；ISO21448 §11 |
| 試験 | 実路・テストコース・シミュレーション。実路の主目的は「to find "surprises" (i.e. new scenarios, new parameters)」で、トンネルや低い太陽など経路と時間帯で誘導 | NHTSA-SOTIF §2.1；PG-M p.9 |
| 識別手法の網羅 | NATM-GL §24 (a)–(j): 自然運転データ、事故データ、ODD 内の交通パターン、ADS センサーデータ、計測車両・路側・ドローン、開発時の知見、キーパラメータ変動による合成、FuSa/SOTIF 要件から設計、基本シナリオの合成、「Random variations of all scenario parameters」。R185 Annex 7 §2.2 は knowledge-based / data-based（ISMR findings を含む）/ goal-based。情報源 8 種（Accident databases、Real-world data、STPA、Formal verification (highway code)、ODD、Ontology、Standards、Real-world deployment and trials） | NATM-GL §24；R185 Annex 7 §2.2, Figure 2 |
| ランダムサンプリング | 既知の試験ケースへの最適化を防ぐ | NATM-GL §30；R185 §8.3.2.3.3 |
| 「新しい未知が見つからない」ことの確認 | 「a validation step that shows that we do not find a new unknown scenario」。検証は既知の空間、妥当化は未知の空間を縮小する | VVM-PP §2.1；VVM-SB Abb.79 |
| 未知の管理の記述 | 「how unknown hazardous scenarios and situations will be managed」 | R185 §7.3.2.2(d) |
| 運用段階 | Silent Testing（「Restrisiko von unbekannten unsicheren Ereignissen」）、ISMR、新シナリオへの反映 | VVM-SB；R185 §7.1.8.2(e) |
| salient factor | 遮蔽、急勾配、低い太陽角などの考慮。新しい ODD では salient factor 分析で差分を出す。公道とシミュレーションで見つかった衝突を DB に還流 | W-CAT |

### 4.6 カバレッジ指標

| ID | 指標 | 定義 | 主張できること・できないこと | 出典 |
|---|---|---|---|---|
| CV-01 | ODD カバレッジの方法・指標・目標 | 「Methodology, metrics, and targets」。ODD とその境界を合理的にカバーするシナリオの選び方 | R185 で必須。数値目標は A社が定める | R185 §7.3.2.16(a)(i)(ii)；Information document 1.4.7 |
| CV-02 | 入力側と結果側のカバレッジ | 「Coverage can be measured both on the test scenarios serving as input to the test, as well as on the behavioural competencies and KPIs demonstrated during testing」 | シナリオの網羅と能力の網羅は別に測る | R185 Annex 7 §2.2 |
| CV-03 | nominal / failure / critical / complex の網羅 | 「adequate coverage of relevant, nominal, failure, critical, and complex scenarios」。測る領域は複数 | — | NATM-GL §21 |
| CV-04 | バケツのカバレッジ | `cover()` のバケツのうち目標ヒット数に達した割合 | 空間の網羅。本数はカバレッジではない | 提案書 §5.6, §4.4 |
| CV-05 | 重み付きカバレッジ | 露出（発生頻度）× 危険度で重み付けした割合。露出分布は車両データの集計（C2–C3）が要る | 「よく起きて危ない所」を優先。重みの妥当性は安全部門が承認 | 提案書 §5.6 |
| CV-06 | 鮮度（判定までの日数） | 最新 SUT ビルドから安全回帰判定までの日数（中央値と P90） | E2E 更新への追従。閾値で claim を条件づけなければ SPI ではなく KPI（T-39）【推定】 | 提案書 §5.6；K-SPI |
| CV-07 | 穴の一覧 | 目標に達していないバケツを危険度順に | 次に作る具体 | 提案書 §5.6 |
| CV-08 | システム境界のカバレッジ | 当局が「safety metrics and the coverage of the system boundaries」を評価 | R171 の仮想試験で必須 | R171-01 Annex 3 §4.2.1, §8.2.1 |
| CV-09 | 証拠のカバレッジ評価 | 「include everything that is necessary and nothing that isn't」、代表性と適用性 | CCA の一部 | W-CC §4.1 |
| CV-10 | ODD の分解の網羅 | 「ODD-decomposition by scenarios and argumentation of ODD-coverage」（課題 C2）。CORE シナリオは「sufficiently complete representation of the ODD」 | — | VVM-PP 表1, §2.1 |

### 4.7 使用中監視を論証の一部にする

- 監視の目的 (a) SPI・指標・閾値による安全性能の確認、(c)「Identify when the ADS prevents incidents/accidents (e.g., MRC fallbacks, collision avoidance, emergency manoeuvres)」、(h) シナリオの新設・改訂（R185 §7.1.8.5.5）。当局は「to verify that this information is used to develop new scenarios or variants of existing scenarios」（§8.4.2(c)）。
- UL 4600 の証拠カテゴリに「Placeholder for evidence that will be collected via FIELD ENGINEERING FEEDBACK」がある（§5.4.1.3）。受容リスクごとにインシデント・損失の自動フィールド収集で期待値との乖離を確認する（§5.5.2.3 HR）。
- SC 内の仮定は SPI で監視する（K-L109: 「Tolerates gaps of up to X meters in lane markings」「Correlated camera and lidar false negative rate」）。
- 指標と閾値の妥当性も評価対象（R185 §7.1.8.7(b)）。

### 4.8 論証パターン一覧

| ID | 論証パターン | 主張できること | 主張できないこと | 証拠 | 出典 |
|---|---|---|---|---|---|
| AP-01 | 事故データによる体系の網羅 | 既知の事故類型がシナリオ体系に含まれる | 各類型での性能。自専道に限った網羅。未知の類型 | ITARDA 照合（99.89%） | JAMA4 Annex D |
| AP-02 | 予見可能範囲 × 防止可能境界 | 象限 A（予見可能・防止可能）をすべて回避する | Pre-critical の予測挙動（競争領域）、象限 C・D、3 台以上の相互作用（Annex C で別途） | 実交通データの分布（7 ステップ）、C&C の境界計算、Search Based Test | JAMA4 §1.3, §3.1.1.2, §6；JARI-2026 §3.1.2 |
| AP-03 | 規則上の回避義務（R157 §5.2.5.2） | カットインの preventable_r157 クラスで衝突しない | カットイン以外、相手が加減速する場合（§5.2.5.4 のみ） | クラス付きの試験結果 | R157-01 §5.2.5.2, §5.2.5.4 |
| AP-04 | C&C／PM1／PM2 との比較 | 人と同等以上 | 100–130 km/h の数値境界（図のみで数表なし【未確認】）、Initiator 役 | PM1・JRC-FSM による判定 | R157-01 Annex 3, Annex 5 App.1；cutin_regulation §3.2 |
| AP-05 | NIEON との集計比較 | responder 役の衝突回避が人の基準以上 | initiator、degraded、二次衝突 | CAT 結果、safety group ごとの比較 | W-CAT；W-CC §4.2 |
| AP-06 | 全体目標（手動運転車との比較） | 全体のリスクを増やさない。R157 では AP-07 と両方が必須（Annex 4 §3.4.4 の (a) and (b)） | event-level の性能、データの代表性がない場合 | 手動運転車の統計、比較分析 | R157-01 Annex 4 §3.4.4(a)；R185 §7.3.2.16(a)(iii)（比較分析を行った場合） |
| AP-07 | シナリオ別目標 | 安全関連シナリオごとの性能。R157 では AP-06 と両方が必須 | 体系外のシナリオ | シナリオごとの AC と結果 | R157-01 Annex 4 §3.4.4(b)；NATM-GL §110 |
| AP-08 | 走行距離の統計 | 事故率の上限（lagging） | 要因の網羅、透明性。必要距離が非現実的 | 走行記録 | JAMA4 §1.4.1 |
| AP-09 | 残余衝突確率の外挿 | 論理シナリオ単位の衝突確率の上限 | 空間全体の合成、推定量のばらつきが大きい場合 | クリティカリティを上げた試験群 | PG-M p.8 |
| AP-10 | マクロなリスク受容基準 | 社会的な目標値の提示 | 安全要求の導出、証明するシナリオ集合の決定 | 統計 | PG-SB 表7 |
| AP-11 | カバレッジ（バケツ・重み付き・ODD） | 宣言した空間を探索した | 本数による十分性、重みの妥当性（安全部門の承認が要る） | `cover()` の結果、承認記録 | 提案書 §4.4, §5.6；R185 §7.3.2.16 |
| AP-12 | ランダムサンプリング・パラメータ探索 | 既知ケースへの最適化がない | 危険な点の不存在 | seed 付きの具体と結果 | R185 §8.3.2.3.3, §7.3.2.14(c)；NATM-GL §30 |
| AP-13 | SOTIF の既知・未知シナリオ評価 | Area 2・3 を縮小した | 未知の完全な排除 | TC 一覧、領域ごとの残留リスク | ISO21448 §10–§11 |
| AP-14 | 故障解析と故障注入 | 単一故障への応答 | 多重同時故障（R157 は確認しない）、潜在故障 | FMEA/FTA/STPA、注入試験 | R157-01 Annex 4 §4.1.2；UL4600 §6.2.1.1 |
| AP-15 | ツールチェーンの信頼性 | validation した範囲での仮想試験の結果の妥当性 | 範囲外の結果、validation されていない現象 | ツール validation 報告 | R185 §7.2.1；R171-01 Annex 5；CSP |
| AP-16 | ISMR・SPI | 仮定が運用中も成り立つ、新シナリオへの反映 | 市場投入前の十分性 | SPI 監視、Annex 3 の報告 | R185 §7.1.8；UL4600 §16 |
| AP-17 | プロセス遵守（SMS、ISO 26262） | 系統的故障の管理、ライフサイクル | 性能 | 監査、プロセス記録 | R185 §7.1；UL4600 §5.4.1.3(4) |
| AP-18 | 形式的な交通規則の検証 | 規則遵守の範囲 | 規則の外の危険 | 形式検証 | R185 Annex 7 Figure 2（Formal verification (highway code)） |
| AP-19 | 独立レビュー・CCA | 論証の信頼性 | evidence の代替 | レビュー記録 | R185 §7.3.4；W-CC §4.1 |

---

## 5. Part IV — 証拠と試験手段の割当て

### 5.1 NATM の柱 → 証拠 → R185 の条項

| 柱 | 申請者の証拠 | 当局側の評価 | A社の対応行 |
|---|---|---|---|
| ① シナリオカタログ | 導出方法（§7.3.2.12）、識別・生成（§7.3.2.13 (a)–(d)）、選定（§7.3.2.14 (a)–(c)）、ODD カバレッジ（§7.3.2.16(a)(i)(ii)）、Information document 1.4.8 | §8.3.2.2.1–.4、§8.3.2.3.3 | §3 全体、§4.6 |
| ② 仮想試験 | §7.2.1.1–.14 | §8.2.1、§8.3.2.4.2.3（unavoidable を含む）、§8.3.3.2 | §5.3 |
| ③ テストトラック | ODD を代表する静的・動的要素、校正（§7.2.2.1）、選定と再現（§7.3.2.15(b)） | §8.2.2、§8.3.2.4.3.2（critical を含む）、§8.3.3.3 | §5.2 |
| ④ 実路試験 | 「a large number of other road users, unlikely road infrastructure, or abnormal geographic/environmental conditions」に出会う確率、ODD 出入り前後（§7.2.3.1、§7.3.2.15(c)(d)） | §8.2.3、§8.3.2.4.4、§8.3.3.4（ODD の内側と外側、知覚の限界、HMI・deactivation。終了基準は「excluding safety-critical and failure-related scenarios」） | S-OD, S-HM |
| ⑤ 監査 (a) SMS | §3.2.1、§7.1.2–§7.1.8、Annex 9 | §8.1 | T-32〜36 |
| ⑤ 監査 (b) safety case | §7.3.1–§7.3.4 | §8.3.1（完全性・堅牢性）、§8.3.3.1 の confirmatory testing 8 領域（Failure situations / VRU / 多数の参加者・traffic disturbance・まれなインフラ・まれな路面・非典型な環境 / ユーザーインタラクション / 交通規則 / 衝突回避と緩和 / ODD 境界と MRC fallback / DSSAD と ISMR が作動する条件） | §1, §2 |
| ⑥ ISMR | §7.1.8、§7.4 | §8.1.11.2、§8.4 | T-38〜40 |

出典: sc_unece §1.2（R185 の各条項、NATM-MD §13–§19、NATM-GL §6・§13、GL-2024 §4.17・§4.20.2）。NATM-MD §115 は監査の要素として、柱の統合的な利用と「consistency between the outcomes of one pillar as input for another pillar (forward and backward)」を挙げる。

### 5.2 シナリオ行 → 試験手段

**規則・枠組みが定める役割**

| 出典 | 仮想 | トラック | 実路 |
|---|---|---|---|
| R157-01 | Annex 4 §4.2:「Simulation shall not be a substitute for physical tests in Annex 5 and Annex 6」。相関を示す | Annex 5（4.1–4.8）。故障・自己診断・MRM は人工的に誘発してよい（§3.2.3）。difficult と unavoidable collision の範囲を含める（§3.3.1） | Annex 6（Table A6/1。heavily congested 5 時間以上、free-flow 10 時間以上、または 16 時間以上） |
| R171-01 | 同じ試験の変形は仮想で示してよい（Annex 4 §4.1）。使う場合は Annex 5 の信頼性評価（§8.2.1） | 「Test scenarios that may cause danger … (e.g. AEB equivalent performance, driver unavailability response, high lateral accelerations, etc.) shall be aimed to be tested on a test track」（Annex 4 §4.2.2） | Annex 4 §4.3（時間帯と照度、challenging なシナリオ、境界への接近。「excluding safety critical and failure related scenarios」）。遭遇しなかったシナリオは社内検証で補う（§4.3.4） |
| R185 | critical と低確率事象、unavoidable collision（§8.3.2.4.2.3） | critical を含む（§8.3.2.4.3.2） | complex な状況、ODD の内外（§8.3.3.4） |
| JAMA4 | Search Based Test で Concrete を探索（図9）。Annex F（認識外乱の仮想環境）、Annex G（R157 向け） | 実機との相関（既知道路: 直線、定常円 R100 程度） | 長距離試験だけでは十分性を示せない。市場投入後のインシデント管理 |
| PEGASUS | 空間を走査し臨界領域を探す | 不合格または僅差のケースの再試験、事故シナリオ、認証試験、稀事象 | 「surprises」の発見 |
| Waymo | SiL（遅延付与、反復） | 走行開始ごとに約 70 シナリオを再現。基準「(a) as many or more simulated collisions than test track collisions (b) simulated trajectories … ahead … for a majority」 | 公道 + 介入後の反実仮想シミュレーション |
| SAKURA / DIVP | 2-Stage 評価: 1st-Stage = センサ認識性能、2nd-Stage = 実交通流シナリオ | — | — |

出典: R157-01 Annex 4 §4.2, Annex 5 §3.2.3, §3.3.1, Annex 6 §6；R171-01 Annex 4 §4.1, §4.2.2, §4.3；R185 §8.3.2.4；JAMA4 図9, Annex F, G；PG-M p.9；W-CAT；W-SM；JARI-2026 §3.2.2。

**ファミリー別の割当て**（● 主、○ 補助、— 使わない。割当ては上表の役割からの【推定】）

| 行 | 仮想（交通流） | 仮想（センサ） | HIL / 故障注入 | トラック | 実路 | 監査・解析 |
|---|---|---|---|---|---|---|
| S-HW Responder（02–04, 10–12, 18–20, 25–35） | ●（全空間、unavoidable 含む） | ○ | — | ●（R157 Annex 5 §4.2–4.5、R171 4.2.5.2.x、difficult 側） | ○（Annex 6 の M 項目） | — |
| S-HW Initiator（05–08, 13–16, 21–24, 42, 58） | ● | ○ | — | ●（R157 4.7） | ●（Annex 6 の LC、本線合流） | — |
| S-HW インフラ・規則（39–41, 44, 51–54） | ○ | ○ | — | ○ | ●（Annex 6 Response to road events） | — |
| S-HW 稀事象（36–38, 50） | ● | ○ | — | ○（安全な代替ターゲット） | — | ○ |
| S-PD | ○ | ●（JAMA Annex F、DIVP 1st-Stage） | — | ●（Annex F の相関） | ●（トンネル、低い太陽） | ○（TC 解析） |
| S-VM | ●（車両運動モデル） | — | — | ●（μ、横風の再現は試験設備次第【未確認】） | — | ○ |
| S-FL | ○ | ○ | ●（R157 Annex 4 §4.1.2） | ●（MRM、TD） | —（R171 §4.3.2、R185 §8.3.3.4.14 は failure を実路の終了基準から除く） | ●（FMEA/FTA/STPA） |
| S-HM | — | — | ○ | ●（R171 Annex 4 §4.2.2 driver unavailability response） | ○（通常の HOR・EOR） | ●（Annex 3、根拠文書） |
| S-OD | ● | ○ | — | ○ | ●（Annex 6 Prevention of activation、R185 §8.3.3.4 ODD の内外） | ○ |
| S-ML | ●（ビルドごとの回帰） | ● | — | ○ | ○ | ●（データセット解析、ISMR） |

### 5.3 仮想ツールチェーンの信頼性チェックリスト

| ID | 要求 | 出典 |
|---|---|---|
| TC-01 | 仮想試験の用途と全体戦略上の役割。ツールチェーンごとに適合性。criticality 解析の結果を考慮 | R185 §7.2.1.1–.2 |
| TC-02 | データ管理: 廃止まで。validation データの記録。外部データ・ツールの品質。入力データの品質特性と版ごとの変更理由。**データ品質に起因する不確かさの定量化**（「data coverage, signal-to-noise ratio, and sensors' uncertainty/bias/sampling rate」）。出力のトレーサビリティ。確率モデルは決定論的に再実行できること | R185 §7.2.1.3 |
| TC-03 | 開発者・評価者・使用者の力量、教育、記録、第三者 | R185 §7.2.1.4 |
| TC-04 | リリース管理（ADS の post-deployment 終了まで）、XiL 構成、内部レビュー | R185 §7.2.1.5 |
| TC-05 | 記述（適用範囲、限界、前提、不確かさの源）、validation の方針、受入試験と基準、忠実度の選択理由、ODD を参照した適用範囲、「imitates the relevant physical phenomena」 | R185 §7.2.1.6–.8 |
| TC-06 | criticality 解析（誤差推定が claim に与える影響）。R171 の criticality assessment matrix（Influence on DCAS × Decision consequence の 4 × 4、ISO 26262 のツール認定に由来、判定 3 区分） | R185 §7.2.1.9；R171-01 Annex 5 §3.5.5 Table A5/1 |
| TC-07 | 「will not exhibit unrealistic behaviour for valid inputs which have not been explicitly tested」。コード検証、入力空間の探索による不安定・非現実的挙動の確認、sanity / consistency チェック、数値誤差 | R185 §7.2.1.10–.12；R171-01 Annex 5 §3.4.8.2.1(b) |
| TC-08 | 感度解析で重要な入力とパラメータを特定・校正 | R185 §7.2.1.13 |
| TC-09 | validation: 定量指標、物理試験との相関、代表的な試験セット、統計手法、受入基準。戦略 (a) サブシステム (b) 車両システム (c) センサーシステム (d) 統合。安全マージン、aleatory と epistemic の区別 | R185 §7.2.1.14 |
| TC-10 | 5 性質「Capability … Accuracy … Correctness … Usability … Fit for Purpose」。Goodness of Fit、accuracy requirement、Independent Validation、uncertainty。toolchain validation の論理シナリオはシステム境界を最大限カバーする | R171-01 Annex 5 §1.1, §3.6.5.3–.9, §3.6.5.4(a) |
| TC-11 | 当局は実行デモや追加試験を求めることができる。当局が求めればツールの実行環境を提供する | R185 §8.2.1.2.2–.3, §7.3.3.9.3.1 |
| TC-12 | 認識外乱評価用の仮想環境の共通要件（ミリ波: 検出精度、分解能、分離能、受信電力、RCS。LiDAR: 方位、距離、強度・検出確率、点数、大きさ、Cut-in。カメラ: 画角・光軸・歪み、色彩輝度、ダイナミックレンジ、フロントガラスの影響、ヘッドライト、空間周波数）。判定例「シミュレーションと実機で空間周波数とコントラストが±5[%]乖離で収まること」「車両認識可能距離が±5[%]乖離」 | JAMA4 Annex F |
| TC-13 | R157 向けシミュレーションの妥当性確認: 実車試験と同じ環境情報を与えて車間距離を比較。Cut-in / Cut-out / 減速。2 車線、幅員 3.5 m、μ 1.0、勾配 0、R = ∞、他車 1.9 m × 5.3 m。Cut-in は 20 ≦ Ve0 ≦ 設計最高速、0 ≦ Ve0−Vo0 ≦ 40 km/h、0 ≦ dx0 ≦ 60 m、0 < Vy ≦ 3.0 m/s。合否は no collision 領域で衝突しないこと | JAMA4 G.3.2, G.5.2–G.5.6 |
| TC-14 | CSP: Credible Decision Process（CDP1–CDP5）と Credible Simulation Process（CSP1–CSP7）。離散尺度による信頼性の近似、SSP Traceability と SRMD | CSP；CSP-P |
| TC-15 | クリティカリティ解析からの要件: シミュレーションの価値は妥当性にある。合成と実の因果効果が近ければ妥当性の正の証拠。CP を再現できるセンサーモデルの要件 | VVM-D09 §1–§3, Table 1 |
| TC-16 | 定量的な逸脱（信頼区間）をその後の安全解析で考慮 | VVM-SB |
| TC-17 | SiL の遅延付与（P95）、非決定性の反復評価、トラック約 70 シナリオとの相関 | W-CAT |
| TC-18 | 「Whether software tools used to evaluate expected ADS performance are representative and accurate」 | AV-STEP（撤回済み、参照のみ） |

---

## 6. Part V — A社 Scenario Factory への写像

### 6.1 ファミリーのバックログ（自専道を先に）

**優先度は本書の提案で【推定】**。根拠の列の事実は出典による。

| ID | ファミリー | 対象行 | 優先度 | 露出の根拠 | 重大度・クリティカリティの根拠 | 規制の根拠 |
|---|---|---|---|---|---|---|
| B-01 | cut_in_lht（既存） | S-HW-03, 11, 19, 26 | P1 | euroFOT で頻度分析の対象（Einschermanöver） | GIDAS #3 Intersecting planned trajectories | R157 §5.2.5.2, Annex 5 §4.4；R171 4.2.5.2.6 |
| B-02 | 先行車の減速・停止・渋滞末尾 | S-HW-02, 10, 18, 25, 29, 30, 57 | P1 | 追突は NHTSA 2015 で 29% | GIDAS #1 Strong Braking Maneuver of TP（476） | R157 4.2–4.3（6 m/s²）；R171 4.2.5.2.1–.4；Annex 6 stop&go（M） |
| B-03 | カットアウト（遮蔽を含む） | S-HW-04, 12, 20, 27 | P1 | — | GIDAS #8 Occlusion | R157 4.5；R171 4.2.5.2.5；R171 §5.3.7.2.5.1（予見的挙動の実証 3 シナリオの 1 つ） |
| B-04 | 自車の車線変更（Initiator） | S-HW-05〜08, 58 | P1 | 車線変更は NHTSA 2015 で 12% | — | R157 4.7；R171 4.2.5.1.2–.3、§6.2.9 |
| B-05 | 合流・車線終端 | S-HW-11, 13〜16, 42 | P1 | euroFOT（流入路での利用行動） | GIDAS #10 Right of Way 違反 | R157 Annex 6（合流は M）；R171 §6.1.2.1 |
| B-06 | MRM・TD・MRM 中の LC | S-FL-30〜34, 41〜43, S-HM-15〜24 | P1（L3） | — | MRM 中の LC 要件（A = 3.7 m/s²） | R157 §5.4–§5.5, §5.2.6.7.3；R185 §6.1.6 |
| B-07 | 運転者監視（L2+） | S-HM-01〜14 | P1（L2） | — | — | R171 §5.5.4.2 |
| B-08 | 静止物・落下物・通過可能物 | S-HW-31〜35 | P2 | — | — | R157 4.2, 4.8；R185 Annex 7 Table 1（Debris） |
| B-09 | 二輪車 | S-HW-48 | P2 | — | — | R157 4.3(b), 4.4(d), 4.6；R171 App.4 §3 |
| B-10 | 分岐・出口 | S-HW-17〜24 | P2 | — | — | NATM S.2.2.J(a)；Annex 6 Cut-out（高速出口、M） |
| B-11 | ODD 境界（終端・工事・料金所・区画線・天候） | S-OD-01〜08, 11 | P2 | — | — | R185 §6.1.5；R171 App.4；R157 Annex 6 |
| B-12 | 側方の幅寄せ・スワービング・大型車 | S-HW-46, 47, 49 | P2 | — | — | R157 4.1(c)(d)；Annex 6（HDV は M） |
| B-13 | 複数 challenger・作用連鎖・Annex C | S-HW-28, 29, S-GR-36 | P3 | — | — | JAMA4 Annex C；PG-SB |
| B-14 | 逆走・緊急車両・誘導員 | S-HW-38〜40 | P3 | — | — | R157 §5.2.8, Annex 5 §5.3(c)(e)(g)；R185 §6.1.2.5, .11 |
| B-15 | 動物・歩行者 | S-HW-36, 37 | P3 | — | VRU は厳しい基準（W-CAT） | R157 Annex 5 §4.2(c)(d), §5.3(h) |
| B-16 | 工事区間・故障車による車線閉塞 | S-HW-44, 45 | P3 | — | — | R171 App.4 |
| B-17 | 認識外乱（センサレベル） | S-PD 全般 | P2（DIVP 等が前提） | — | GIDAS #7 Road Weather | JAMA4 §3.4.2, Annex F |
| B-18 | 車両運動外乱 | S-VM 全般 | P3 | — | GIDAS #6 Reduced Friction | JAMA4 §3.3.3 |
| B-19 | 故障注入 | S-FL-01〜29 | P2（HIL が前提） | — | — | R157 Annex 4 §4.1.2；R185 §6.1.4 |
| B-20 | ML 回帰（ビルドごと） | S-ML 全般、B-01〜B-05 の再サンプリング | P1（E2E） | — | — | R185 §8.3.2.3.3；R156 §7.1.1.9(b) |

### 6.2 DSL パラメータとゲートの一般化

DSL のパラメータと出所が書かれているのは `families/cut_in_lht/logical.osc` の割込みファミリーだけである（ego_speed 80–120 km/h、rel_speed 10–40 km/h、cut_in_speed ≥ 50 km/h、initial_gap 20–80 m（要望 A の PR で 10–80 m に拡張。提案書 §5.5, §8）、lateral_speed 0.8–1.8 m/s、lane_change_time。提案書 §5.5）。他のファミリーは未作成。

**F1–F15 のファミリー別の適用**（● そのまま、◐ 読み替え、— 不要。**ファミリー列と読み替え列は本書の【推定】**。F の定義は cutin_regulation §5.3）

判定区分（cutin_regulation §5.3）: F3・F13・F14 は RECLASS（期待値クラスの変更）、他は DISCARD。gate.py の CHECKS に実装済みは F1, F2, F4–F11, F15。F3 は CHECKS ではなく期待値クラス unpreventable（R157 Annex 3 PM1 の ReferenceDriver が衝突）として実装。F12–F14 は未実装。cutin_regulation §5.3 は F2 を「非臨界の追従距離回復試験としては RECLASS、カットイン臨界試験としては DISCARD」、F5 を「予見範囲外は RECLASS、物理的不能は DISCARD」とするが、gate.py の CHECKS は失敗したものをすべて DISCARD する（gate.py docstring）。

| F | 内容（割込み） | 区分 | gate.py | B-02 減速・停止 | B-03 カットアウト | B-04 自車 LC | B-05 合流 | B-08 静止物 | 読み替え |
|---|---|---|---|---|---|---|---|---|---|
| F1 | 車線変更前に自車が相手を追い越す | DISCARD | 実装（pre+post） | — | ◐ | ◐ | ● | — | カットアウト: 先々行車が先行車より前方にいること。自車 LC: 目標車線の相手との前後関係が仕様どおり |
| F2 | 衝突の恐れがない | DISCARD | 実装（pre+post） | ● | ● | ◐ | ● | ● | 自車 LC は「後続車の必要減速度 ≈ 0」を非臨界とする |
| F3 | 基準ドライバーでも防止不能 | RECLASS | CHECKS 外。期待値クラス unpreventable | ● | ● | — | ● | ● | R157 Annex 3 の PM1/PM2 は cut-in・cut-out・deceleration を扱う。自車 LC は initiator の余裕で判定 |
| F4 | t0 で重なる | DISCARD | 実装（pre） | ● | ● | ● | ● | ● | — |
| F5 | 横速度・横加速度があり得ない | DISCARD | 実装（pre） | ◐ | ◐ | ◐ | ● | — | 減速: 減速度 ≤ μg、JAMA の -1.0 G。カットアウト: R171 の 1.5 m/s²。自車 LC: R157 §5.2.6.6.1 の 1 m/s² 目標、R171 §6.2.3 の 1.5 / 3.5 m/s² |
| F6 | 観測窓の後に事象が終わる | DISCARD | 実装（pre+post） | ● | ● | ● | ● | ● | — |
| F7 | 道路の終端・車線不足 | DISCARD | 実装（pre+post） | ● | ● | ● | ◐ | ● | 合流は「合流部の形状が存在すること」に反転 |
| F8 | 速度が ODD・法定速度の外 | DISCARD | 実装（pre） | ● | ● | ● | ● | ● | — |
| F9 | 相手が自車線の中央で終わらない | DISCARD | 実装（post） | — | ◐ | ◐ | ● | — | カットアウト: 先行車が隣接車線の中央で終わる。自車 LC: 自車が目標車線で終わる（LCM の終了時点で単一の車線、R157 §5.2.6.6.3。LCM の終了は §2.26(b)） |
| F10 | 重複 | DISCARD | 実装（pre） | ● | ● | ● | ● | ● | — |
| F11 | シミュレータの異常 | DISCARD | 実装（post） | ● | ● | ● | ● | ● | — |
| F12 | ウォームアップ不足 | DISCARD | 未実装 | ● | ● | ● | ● | ● | — |
| F13 | 相手が加減速しながら割り込む | RECLASS | 未実装 | — | ◐ | — | ● | — | 減速ファミリーでは加減速が主パラメータ |
| F14 | 間に他車がいる | RECLASS | 未実装 | ● | ◐ | ● | ● | ● | カットアウトは先々行車（第 3 の車両）が必須なので規則が反転 |
| F15 | 初期横偏差が 0.375 m を超える | DISCARD | 実装（pre） | — | ● | — | ● | — | — |

### 6.3 esmini で扱えないケース

esmini は提案書のリファレンス実行器（XML 1.x）で、`ALKS_R157SM` の ReferenceDriver（R157 Annex 3 PM1）を基準ドライバーとモックの SUT に使い、15 秒のシナリオを 0.12 秒で実行した（提案書 §4.2④, §5.5, §8.1【観測】）。センサの物理モデル、車両運動の忠実度、故障注入の機能が esmini にあるかは本書の資料に記載がなく【未確認】。下表は資料の要求（JAMA Annex F の再現要件、R157 Annex 4 §4.1.2 の故障注入など）からの【推定】。

| 行 | esmini（交通流・知覚は理想） | 要る手段 | 根拠 |
|---|---|---|---|
| S-HW Responder / Initiator | ●（VVM の perfect perception の水準） | トラック相関 | VVM-D08 Def.3–5；R157-01 Annex 4 §4.2 |
| S-HW-27（遮蔽を伴うカットアウト）、S-HW-33（誤制動）、S-HW-35（飛来物） | ◐（幾何は可、検知は不可） | センサシミュレーション（DIVP 等）＋トラック | JAMA4 Annex F；JARI-2026 §3.2.2 |
| S-PD 全般 | — | センサシミュレーション（Annex F の要件）、トラック、実路 | JAMA4 Annex F |
| S-VM 全般 | ◐（車両運動の忠実度は【未確認】） | 車両運動モデル（R185 §7.2.1.14(b)）、トラック | R185 §7.2.1.14 |
| S-FL 全般 | — | HIL・故障注入、トラック | R157-01 Annex 4 §4.1.2 |
| S-HM 全般 | — | トラック、ドライビングシミュレータ、Annex 3 の根拠 | R171-01 Annex 4 §4.2.2, Annex 3 §4.3 |
| S-OD 全般 | ◐（地図・道路属性の切替は可） | 実路（Annex 6）、センサシミュレーション（天候） | R157-01 Annex 6 |
| S-ML-16（学習モデルの仮想評価） | — | センサシミュレーション、閉ループの SUT | ISO8800 §12.5.5；VVM-D09 |

### 6.4 カバレッジ指標の持ち主

| 指標 | 持ち主（承認） | 運用 | 出典 |
|---|---|---|---|
| 論理空間（範囲・制約）と `cover()` のバケツ・目標 | 安全部門（CODEOWNERS で承認を強制） | シナリオ設計 | 提案書 §4.1, §4.4, §5.1-4 |
| 重み（露出 × 危険度） | 安全部門 | データ集計（C2–C3） | 提案書 §5.6 |
| 判定基準（C&C モデル、JAMA の回避可能性の境界、期待値クラス） | 安全部門 | V&V | 提案書 §4.4, §5.5 |
| ゲートの閾値（gates.yaml） | 安全部門（変更は人の承認） | Factory | 提案書 §5.3, §5.5 |
| ODD カバレッジの方法・指標・目標（R185 §7.3.2.16） | 安全部門 | — | R185 §7.3.2.16 |
| 判定までの日数（KPI） | 評価本部長 | Factory | 提案書 §5.6, §1 |
| 独立の抜き取り監査 | 認証／品質保証（月次） | — | 提案書 §1 |

### 6.5 Factory では証明できないこと

| 対象 | 理由 | 担い手 | 出典 |
|---|---|---|---|
| ツールの妥当性そのもの（T-28） | Factory は「どの結果を、どのツールの、どの妥当性範囲で得たか」を記録できるが、妥当性は作れない | ツール validation（§5.3） | 提案書 §4.4 |
| 判定基準の妥当性（RD-01〜11） | 安全部門の責任 | 安全部門 | 提案書 §4.4 |
| 空間・重み・目標の妥当性 | 本数はカバレッジではない | 安全部門 | 提案書 §4.4 |
| SMS、安全文化、サプライチェーン、生産、保守（T-32〜36） | シナリオで表せない組織の論点 | SMS | R185 §7.1 |
| E/E 故障の解析とハードウェアの冗長（T-10 の大部分） | 解析と HIL の証拠 | FuSa | ISO 26262；R185 §7.3.1.16 |
| サイバー・SU の管理（T-26, T-27 のプロセス部分） | R155 / R156 の管理システム | CSMS / SUMS | R185 §6.3.2–6.3.3 |
| データセットのライフサイクル（T-14）、学習フレームワークの信頼（S-ML-17） | データ管理の証拠 | ML 開発 | ISO8800 §11, §15 |
| ISMR、SPI、当局報告（T-38〜40）の運用 | 市場の事実が要る。Factory はシナリオへの還流先になる | 品質保証 | R185 §7.1.8, §7.4 |
| 独立レビュー（T-42） | 独立性が要件 | 独立評価者 | R185 §7.3.4 |
| HMI のヒューマンファクター（S-HM の HF 部分） | 人の実験が要る | HF | UL4600 §2.3.1；R157-01 Annex 4 |
| 国内法令の手続き（T-45） | 許可・審査 | 認証 | 車両法 第99条の3；道交法 |

---

## 7. 【未確認】一覧と出典

### 7.1 【未確認】の統合一覧

ファクトチェック（2026-12-31）で一次資料により確認できた項目は削除または縮小した: 歩行者 8 = 4 × 2（JAMA4 §3.4.1.8、表 D-7）、No41〜58 の列の割付け（表 D-3）、LiDAR 表27 の行構成（ja.txt）、R157 §7.1.8 の全文、R157-01 Annex 4 §3.4.4 の (a)(b) が「and」で結ばれること、NATM GL-2024 カタログの件数（18 件）。

**JAMA / SAKURA / ISO 34502**
1. JAMA Ver3.0 本文（PDF の URL が HTML を返す）。条項単位の差分、Ver2.0 の有無。
2. 図23 の各セル内で、どの車がどう動くかの詳細。列の割付け（動作 × Same/Crossed/On coming）は表 D-3 で確認済み。
3. 高速道路 24 シナリオの番号集合（JARI-2024 の「24」と SAKURA-DB の実装リストからの対応。Ver3.0 Fig.3 原図とは未照合）。SAKURA-DB の番号（Ver3.0）と Ver4.0 図23 の番号体系が同じかどうか（Ver1.0 は別の番号体系）。
4. 表A-2（道路構造令パラメータ）、表31（維持修繕の目標値）、気象による速度規制例の数値。
5. 表4〜25 のセル単位の Influence / Principle の全文。
6. 図98 の AEB モデルの数値、図114/116 の境界値、Figure 90/91 の予見可能範囲の境界線の数値。
7. 100–130 km/h の C&C 防止可能境界の数値（JAMA は 60 km/h まで、R157 App.1 の 130 kph 図は数表なし）。
8. ISO 34502 本文（条項番号、Annex 構成、リスク指標）と、24 機能シナリオが本文にあるか。ISO 34505 本文。
9. DIVP の事業体制と資金元。METI 報告書 000623.pdf の本文。
10. JARI の 2026 年 4 月開始の AI 運転システム評価事業の正式名と内容。
11. SAKURA シナリオ DB の Ver4.0（自転車・歩行者・死角）への対応。

**UNECE**
12. WP.29-200-11（R185 / GTR26 の解釈・ガイダンス）。unreasonable risk の定量化、ADSF-1 の引継ぎ時間など。
13. R185 OJ 版 Annex 1〜9 と 2026/137 の同一性。発効日（「XX January 2027 (TBC)」）。
14. NATM の「24 scenario families」と「12 lane-change scenarios」の個別名称。
15. GL-2024 Annex 2 の適用度（色分け）。
16. R157 01 series の後続 Supplement の変更、§5.2.6 脚注3（M1 / N1 限定）の扱い。
17. R171 01 series の OJ 版と 2025/7 の差分（§5.3.7.2.5.1 の参照番号）、Supplement 1、02 series の条文差分。
18. R79 04 series の最新統合版と RMF 試験手順。
19. R157 の検知範囲（§7.1.1–7.1.4）の数値。
20. GL-2024 Annex 7–9 の詳細。
21. R171 Annex 4 の速度許容差。

**欧州系**
22. PAS 1883:2020 / 2025 の属性木。
23. ISO 34503 §9〜11 の規範文言と数値境界、§11.2 subject vehicle の全項目、§12 の本文（見出しのみ確認）。
24. ISO 34504 §4.4.5〜4.4.9 のタグと Annex A、§4.4.4.2 以降の下位タグ。
25. ISO 21448 §4.2.2 の 4 領域の規範定義、Annex D の内容、PAS 21448 Annex F の 8 環境カテゴリ。
26. SET Level 独自の安全論証構造（setlevel.de に接続できず）。
27. VVM FUC の原典、BASE シナリオの一覧。
28. WEF が Safety Pool の共同創設者かどうか。Safety Pool の R157 / DCAS セットの収録シナリオ。
29. PEGASUS 表5 の英語の正式呼称。
30. OpenLABEL の Behavior / Admin タグの全一覧。

**safety case 系・国内**
31. UL 4600 Ed.3 の §6.3 以降の本文（§8.2 ODD、§8.5 ML、§12.5、§14.6、§16 の SPI の定義文、§10.6.6/10.6.7、§7.7）。2026-08-07 付の改訂提案。Ed.3 での §2.2.2 直後の EXAMPLE（Ed.1 では §2.2.3・§2.2.4）と §6.2.1.1 の下位項目の番号。
32. ISO/TS 5083 本文（安全原則、RAC、§9.2.4）。
33. ISO/PAS 8800 本文（6.7.2 root cause classes、distribution shift / OOD、Annex B）。
34. ISO 26262-2 §6.4.8 の文言。
35. R156 01 series の追加文言（RXSWIN の割当て）。
36. NHTSA SGO Third Amended の報告閾値と期限。
37. AV STEP の「Policies and Capabilities」の残り 2 項目。
38. 保安基準の細目告示（自動運行装置）の本文と、R157・R185 との対応条文。国内の事故報告方針（2026-12-03、二次情報）。
39. Waymo の ML / データ管理の safety case 上の扱い。
40. Aurora の公式 URL（404）。

**本書で新たに生じたもの**
41. 気温の ODD 範囲の数値（資料になし）。
42. esmini のセンサモデル・車両運動の忠実度・故障注入の機能（資料になし）。
43. 横風・低 μ をトラックで再現する設備（資料になし）。

### 7.2 出典

| 略号 | 資料 | URL |
|---|---|---|
| JAMA4 | 自工会「自動運転の安全性評価フレームワーク Ver4.0」（2025-12） | https://www.jama.or.jp/operation/safety/automated_driving/pdf/framework_ver_4_0.pdf ／英語版 https://www.jama.or.jp/english/reports/docs/Automated_Driving_Safety_Evaluation_Framework_Ver4.0.pdf |
| JAMA-1 | 同 Ver1.0（2020） | https://www.jama.or.jp/operation/safety/automated_driving/pdf/framework.pdf |
| JAMA-web | 自工会「自動運転に関する取り組み」 | https://www.jama.or.jp/operation/safety/automated_driving/index.html |
| SAKURA-DB | SAKURA シナリオデータベース | https://www.sakura-prj.go.jp/jp/project_info/tabid100.html |
| JARI-2026 | SAKURA Project の活動成果総括（JRJ20261202） | https://www.jstage.jst.go.jp/article/jarijrj/2026/12/2026_JRJ20261202/_html/-char/ja |
| JARI-2024 | ISO 34502 における日本提案の概要（JRJ20240210） | https://img.jari.or.jp/v=1707263607/files/user/pdf/JRJ/JRJ20240210_protection.pdf |
| ISO 34502 | 公式頁 | https://www.iso.org/standard/78951.html |
| ISO 34505 | 公式頁 | https://www.iso.org/standard/78954.html |
| NATM-MD | ECE/TRANS/WP.29/2021/61 | https://unece.org/sites/default/files/2021-04/ECE-TRANS-WP29-2021-61e.pdf |
| NATM-GL | ECE/TRANS/WP.29/2023/44/Rev.1 | https://unece.org/sites/default/files/2023-06/ECE-TRANS-WP.29-2023-44-r.1e%20.pdf |
| GL-2024 | ECE/TRANS/WP.29/2024/39 | https://unece.org/sites/default/files/2024-11/ECE-TRANS-WP.29-2024-39e.pdf |
| R185 | ECE/TRANS/WP.29/2026/137 | https://unece.org/sites/default/files/2026-06/ECE-TRANS-WP.29_2026-137e.pdf |
| R185-OJ | OJ L 2026/2601 | https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=OJ:L_202602601 |
| R157-00 | R157 原文（OJ L 82, 9.3.2021） | https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:42021X0389 |
| R157-01 | R157 Rev.1 統合版 | https://unece.org/sites/default/files/2025-06/R157r1e.pdf |
| R171-01 | ECE/TRANS/WP.29/2025/7 ／ OJ L 2025/1899 | https://unece.org/sites/default/files/2025-10/ECE_TRANS_WP.29_2025_7e.pdf ／ https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:42025X1899 |
| R156 | ECE/TRANS/WP.29/2020/80 | https://documents.un.org/api/symbol/access?s=ECE/TRANS/WP.29/2020/80&l=en&t=pdf |
| R79 / R152 / R131 | documents.un.org の symbol API で取得（版は sc_unece §0） | https://documents.un.org/ |
| JRC-FSM | PM2 の公開実装 | https://github.com/ec-jrc/JRC-FSM |
| PG-M | PEGASUS Method – An Overview | https://www.pegasusprojekt.de/files/tmpl/Pegasus-Abschlussveranstaltung/PEGASUS-Gesamtmethode.pdf |
| PG-SB | PEGASUS-Schlussbericht | https://www.pegasusprojekt.de/files/tmpl/pdf/PEGASUS_Abschlussbericht_Gesamtprojekt.PDF |
| PG-SA | PEGASUS Safety Argumentation | https://www.pegasusprojekt.de/files/tmpl/pdf/PEGASUS%20Safety%20Argumentation.pdf |
| PG-SY | PEGASUS Symposium 2019 | https://www.pegasusprojekt.de/files/tmpl/Symposium2019/PEGASUS_Symposium_3_5_years.pdf |
| 6LM | Scholtes et al. 2021 | https://arxiv.org/abs/2012.06319 |
| VVM-D08 | Advances on the Criticality Analysis | https://elib.dlr.de/204086/1/Deliverable08-Advances_On_The_Criticality_Analysis_For_Automated_Driving_Systems.pdf |
| VVM-D09 | Requirements on Simulation Systems and Models | vvm-projekt.de（期限付きトークンの URL） |
| AUTO-CP | criticality_phenomena.owl | https://github.com/lu-w/auto/blob/main/criticality_phenomena.owl |
| VVM-PP | VVM Position Paper v1.0 | https://elib.dlr.de/205761/1/VVM_Position_Paper_2023_final.pdf |
| VVM-SB | VVM-Schlussbericht | https://edocs.tib.eu/files/e01fb25/1926246373.pdf |
| CSP | prostep ivip PSI 11 Part H | https://www.prostep.org/fileadmin/prod-pay-download-8c1d/PSI_11_V4_SmartSE_Part_H_CSP.pdf |
| CSP-P | Ahmann et al. | https://ecp.ep.liu.se/index.php/modelica/article/download/572/542/504 |
| SP | Safety Pool | https://safetypool.ai/database ；https://docs.safetypooldb.ai/docs/faq ；https://warwick.ac.uk/news/pressreleases/worlds_largest_scenario |
| ISO34503 | 公式プレビュー | https://cdn.standards.iteh.ai/samples/78952/5be917db3f7b4300a26fef14cd540f3c/ISO-34503-2023.pdf |
| OODD-B3 | ASAM OpenODD Annex B.3 | https://publications.pages.asam.net/standards/ASAM_OpenODD/ASAM_OpenODD/latest/specification/11_annexes/11_e_iso34503_03_yaml.html |
| OODD-CP | ASAM OpenODD Concept Paper | https://www.asam.net/fileadmin/Standards/OpenODD/ASAM_OpenODD__Concept_Paper_2.html |
| OL | ASAM OpenLABEL 1.0.0 | https://www.asam.net/fileadmin/Standards/OpenLABEL/ASAM_OpenLABEL_BS_V1-0-0.html |
| ISO34504 | 公式プレビュー | https://cdn.standards.iteh.ai/samples/78953/48a609d160d642d79516045249a32225/ISO-34504-2024.pdf |
| ISO21448 | 公式プレビュー ／ GSO プレビュー | https://cdn.standards.iteh.ai/samples/77490/d9843a45e11947e0aa79aaf2f00b65a8/ISO-21448-2022.pdf ／ https://gso-sims-preview-doc-aws.s3-eu-west-1.amazonaws.com/iso-21448-2022-en.html |
| NHTSA-SOTIF | DOT HS 812 879 | https://rosap.ntl.bts.gov/view/dot/53628/dot_53628_DS1.pdf |
| UL4600 | ANSI/UL 4600 Ed.3 | https://www.shopulstandards.com/ProductDetail.aspx?productId=UL4600_3_S_20230317 |
| K-L109 | Koopman「Key Ideas: UL 4600」 | https://ia801903.us.archive.org/3/items/l-109-ul-4600/L109-UL4600_updated.pdf |
| K-SPI | Koopman / Kane SPI 定義 | https://safeautonomy.blogspot.com/2021/06/a-more-precise-definition-of-ansiul.html |
| W-CC | Favarò et al. 2023 | https://arxiv.org/abs/2306.01917 |
| W-SM | Webb et al. 2020 | https://arxiv.org/abs/2011.00054 |
| W-CAT | Kusano et al. 2022 | https://arxiv.org/abs/2212.08148 |
| W-SR | Waymo Safety Report 2021 | https://downloads.ctfassets.net/sv23gofxcuiz/4gZ7ZUxd4SRj1D1W6z3rpR/2ea16814cdb42f9e8eb34cae4f30b35d/2021-03-waymo-safety-report.pdf |
| Aurora | Aurora Safety Case Framework（GSN） | https://safetycaseframework.aurora.tech/gsn |
| ISO5083 | 要旨 ／ 目次サンプル | https://scc-ccn.ca/standardsdb/standards/8190197 ／ https://cdn.standards.iteh.ai/samples/81920/972e362f5d59439389bf949f5b8a96ce/ISO-TS-5083-2025.pdf |
| ISO8800 | サンプル | https://cdn.standards.iteh.ai/samples/83303/0c6743b68df0446ca9872168dbbf2e19/ISO-PAS-8800-2024.pdf |
| ISO26262-2 | サンプル | https://cdn.standards.iteh.ai/samples/68384/d282ee9b269241fd8daa429f56fe1a3d/ISO-26262-2-2018.pdf |
| UK-Act | Automated Vehicles Act 2024 s.2 | https://www.legislation.gov.uk/ukpga/2024/10/section/2 |
| UK-SoSP | Statement of safety principles consultation | https://www.gov.uk/government/consultations/automated-vehicles-statement-of-safety-principles/automated-vehicles-statement-of-safety-principles-consultation |
| AV-STEP | NHTSA AV STEP NPRM（2025-01-15、撤回済み） | https://www.federalregister.gov/documents/2025/01/15/2024-30854/ |
| SGO | SGO 2021-01 Data Element Definitions | https://static.nhtsa.gov/odi/ffdd/sgo-2021-01/SGO-2021-01_Data_Element_Definitions.pdf |
| MLIT-GL | 自動運転車の安全技術ガイドライン（H30.9） | https://www.mlit.go.jp/common/001253665.pdf |
| 車両法 / 道交法 | MLIT 法令試験条文集 | https://www.mlit.go.jp/jidosha/content/001740686.pdf |
| 保安基準 | e-Gov API 第48条 | https://laws.e-gov.go.jp/api/1/articles;lawId=326M50000800067;article=48 |
| 告示の概要 | MLIT 報道発表 R2.3.31 | https://www.mlit.go.jp/report/press/jidosha07_hh_000338.html |
| MLIT-R185 | 安全-資料3-2（R8.11.4） | https://www.mlit.go.jp/jidosha/content/002049598.pdf |
| 施行令 | 道路交通法施行令 | https://laws.e-gov.go.jp/law/335CO0000000270 |
| 構造令 | 道路構造令 | https://laws.e-gov.go.jp/law/345CO0000000320 |
| 提案書 | Scenario Factory 提案書 | `openscenario-demo/proposal/scenario_factory_proposal.md` |

### 7.3 資料間の不一致と本書での処理

| ID | 不一致 | 処理 |
|---|---|---|
| C-01 | R157 の Annex 番号: 00 series では C&C のガイダンスが Annex 4 Appendix 3、01 series では Annex 3（試験は Annex 5）。safety case ノートは 00 series の Annex 4 §3.4.4 を、UNECE ノートは 01 series の Annex 4 §3.4.4 を引用（内容は同じ） | 01 series の番号で統一（R157-01）。00 series 固有の値（60 km/h 上限）は R157-00 と明記 |
| C-02 | R171 2025/7 の §5.3.7.2.5.1 は cut-out を 4.2.5.2.6、cut-in を 4.2.5.2.5 と参照するが、同じ文書の Annex 4 は 4.2.5.2.5 = Cut-out、4.2.5.2.6 = Cut-in。OJ 版の引用は「(b) cutting in … 4.2.5.2.6」 | Annex 4 の番号（OJ 版と一致）を採用。OJ 版本文の再確認は【未確認】 |
| C-03 | PEGASUS の安全論証: 単独文書は 4 層、最終報告は 5 層（Ebene 0〜4） | 後の版である最終報告の 5 層を採用 |
| C-04 | PEGASUS の要素数: PG-M は「21 different elements」、PG-SB は (1)〜(19) と (20) | 本書では件数に依存しない |
| C-05 | VVM の CP: Neo4j DB は 299 件（2022-03-31）、OWL は 298 クラス | 列挙は OWL の 298 件に従い、299 を併記 |
| C-06 | ISO 34502 の発行: JARI-2026 の表は 2022-11、JARI-2024 の本文は 2022-10 | 年（2022）だけを使う |
| C-07 | NATM 高速道路カタログ: 研究ノート sc_unece §1.4 は「全19件」と書くが、GL-2024 Annex 4 App.1 の Scenario ID は 18 件（Nominal 14、Nominal/Critical 3: S.2.2.e・J・K、Critical 1: S.5.a、failure 0）。NATM-MD Annex II の B-1-b/c（「No description provided」）は ID なし | 一次資料（GL-2024 Annex 4 App.1）の 18 件を採用。ID なしの B-1-b/c は NATM-MD Annex II として別に参照 |
| C-08 | failure の位置づけ: NATM 2021/2023 は「react to a system failure」を critical に含め、GL-2024 と R185 は独立の第 3 カテゴリ | R185 に従い failure を独立（§3.5）。両方にまたがる行は failure を主タグ（§3.0【推定】） |
| C-09 | 提案書 §2.2 / §4.2 は「ISO 34502 §4.3 がシナリオ空間の規定を求める」と書くが、研究ノートは ISO 34502 の条項番号を【未確認】とする | 本書では §4.3 を引用しない。提案書側の訂正候補 |
| C-10 | 車線変更の横変位: 提案書 §5.5 と logical.osc の 3.575 m は、デモ地図 e6mini-lht.xodr の車線中心間距離（lane 2 = 3.65 m と lane 3 = 3.5 m、(3.65+3.5)/2）で、地図固有の幾何値。cutin_regulation §5.1 の D = 3.5 m は、構造令 第5条の標準車線幅 3.5 m の 2 車線を前提とした値 | 矛盾ではない。規制値・典型値としては車線幅 3.5 m（構造令・R171・JAMA G.5.6）を使う。3.575 m はデモ地図の幾何（gate F7 が xodr と照合）として区別して書く |
| C-11 | C&C の反応遅れ: JAMA は 0.75 s（警察庁・裁判例）、WHO/GRSP は 1 s | R157 Annex 3 Table 1 と一致する 0.75 s を採用し、1 s を併記 |
| C-12 | R171 の版: 提案書は 02 series を主軸とするが、研究ノートの条文は 01 series（2025/7、OJ 2025/1899） | 条項は 01 series で引用し、02 series の差分を【未確認】とした |
| C-13 | 歩行者: Highway 定義は歩行者・自転車を禁止するが、NATM-GL §23 / R185 Annex 7 §2.3.2 は予見可能な違反を含めよとする | 予見可能な事象として ODD 内に残す（ODD-35、S-HW-37） |
| C-14 | JAMA は Pre-critical（予測設計）を評価範囲外とするが、R185 §6.1.2.2(a) は nominal 要件に「リスクの予見」を含む | R185 ルートでは別 claim を立てる（§1.5【推定】） |
| C-15 | ISO 34502 の Annex: JARI-2024 は Annex C = 認識外乱、Annex D = 車両外乱、W-CAT は組合せ分析を「ISO 34502 Annex E 相当」とする。xOps の「Annex A」は二次資料 | 一次・準一次の記述だけを使い、Annex の正確な構成は【未確認】 |
| C-16 | PEGASUS は料金所・工事区間・ジャンクション・流入路を ODD から除外し、NATM は料金所・工事のコーンを nominal シナリオとしてカタログに含める | 事実の矛盾ではなく ODD の選択の違い。A社案では COND とし、境界の扱いを R171 App.4 の申告で決める |
| C-17 | UL 4600 §8.2 の小節（ODD 違反、ODD 変化の追跡）は 2019 年草案のスニペットで、Ed.3 で同じかは不明 | 草案と明記して使う |
