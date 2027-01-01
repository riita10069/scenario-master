# REQ-17　高速道路本線の割り込み試験

## 独立審査への回答と再集計

初版では b011 の基準ドライバーと b004 の v3.4 の衝突を裏付ける原データを添付していなかった。どちらも KPI は `collision=false`、`contact_time_s=null` で、b004 の v3.4 の鳥瞰図にも接触印がない。そこで、両走行の一次証拠を付録A・Bに添付し、車体の向きを反映して再検算した。

| 対象 | esmini の終了条件 | 判定 | 集計への影響 |
|---|---|---|---|
| A　cut_in_lht-b011 / reference | 3.350 s に Ego と Target が衝突 | PM1 も接触。R157 §5.2.5.4 の `unpreventable` を維持 | 意味あり30件に含む。ID順で採用枠外のため、SUT 不合格には加算しない |
| B　cut_in_lht-b004 / v3.4 | 5.300 s に Ego と Target が衝突 | PM1 は 3.80 m、v3.3 は 4.39 m を残して回避。v3.4 は `cc_driver` の回避要求に違反 | 20〜40 m × 80〜100 km/h で b003 と合わせて2件不合格 |

採用した同じ16件で、KPI の衝突フラグは v3.3 が0件、v3.4 が3件（b003・b007・b015）。esmini の衝突終了と車体の重なりを照合すると、v3.4 には b004 が加わる。したがって**不合格は0件から4件、回帰の疑いは3セル**。KPI で確認できる3件だけでも同じ3セルに回帰の疑いが残る。試験の有効性、期待クラス、採用順は固定した。

## 依頼範囲と採用件数

[Issue #17](https://github.com/riita10069/scenario-master/issues/17) は安全分析チームの合成データによる初回ベースライン依頼で、個別の根拠ログはない。日本の左側通行の直線本線で、右の追越車線から低速の乗用車が自車の前に移る場面を扱う。初期車間は接近開始時の自車前端から相手後端までの距離とした。横移動開始時の車間は、それまでの接近分だけ短くなる。

指定の 20〜80 m × 80〜120 km/h は既存の論理空間に一致する。相対速度 10〜40 km/h、相手速度 50 km/h 以上、横速度のピーク 0.8〜1.8 m/s、横移動前の接近時間 1〜3 s は既存 DSL に従った。主指標・制約・地図・テストケースに変更はない。main の f4a9c1b では coverage/cut_in_lht.json と SUMMARY.md の全6セルが0件で、既存の依頼記録もない。テストケースのある空のライブラリの初回作成なので、手順の baseline を用い、安全承認を要する new_family とした。S-HW-03 が主対象。S-HW-11、19、26 は本線部分のみで、合流・分岐形状と低速渋滞は扱わない。

各セル3件で計18件とする解釈もあるが、依頼にある穴の維持を優先する。manifest の baseline.holes に従って 40〜60 m × 100〜120 km/h は1件に留め、残る5セルに各3件を採用する。目標値3は全セルで維持する。

## 過去の依頼との関係

GitHub で開閉両方の scenario-request と factory/REQ- 系PRを検索した。[REQ-5](https://github.com/riita10069/scenario-master/issues/5)（PR #6）と [REQ-9](https://github.com/riita10069/scenario-master/issues/9)（PR #10）は同じ40〜60 mの高速側セルを補う終了済みの依頼で、比較ビルドも共通する。部分重複として [Issue に記録](https://github.com/riita10069/scenario-master/issues/17#issuecomment-8272490916) した。PR #2、#4、#8、#15 の10〜20 mは隣の距離帯で、共通セルはない。進行中の同一依頼は見つからなかった。

## 受動走行と基準ドライバーによる判定

esmini v3.13.0 で全32件が L0〜L3 を通過した。鳥瞰図、受動・PM1 の KPI、軌跡を照合した。車体中心の車線番号が変わるより早く、相手の車体が自車線に入る。そこで区画線の自車側端から 0.30 m 侵入した時点でバンパー間距離が正かを確認し、定速の自車が接近して接触するかを調べた。接触後は受動走行が継続するため、負の最小車間を衝突の深さとはみなさない。

- 車線幅 3.5 m、線幅 0.15 m、相手幅 2.0 m より、侵入時の横移動量は 1.75 + 0.075 + 0.30 − 1.00 = 1.125 m。可視開始を横移動量 0.375 m とし、0.05 s 刻みの軌跡を線形補間した。車間は sample_trajectory の前後の値から求めた。R157 §5.2.5.2 の判定では遅い定速車について、可視時間 0.72 s 以上かつ侵入時TTCが相対速度（m/s）÷12 + 0.35 s を超えるかを確認した。可視時間が約0.725 s の b005、b025 は境界に近い。PM1 も回避しており、いずれの回避クラスでも衝突禁止となる。
- b001 と b010 は侵入時の車間が約 −3.87 m、−3.47 m。側面接触は起きるが、前方割り込みの試験から除いた。b003 と b004 は侵入時にそれぞれ約 3.67 m、2.90 m 前方にあり、先行車としてのTTCを記録できる前に接触した。PM1 は両方を回避した。
- b011 は侵入時に約 0.45 m 前方で、受動自車は 3.40 s に接触した。PM1 の reference.json は衝突なしと出るが、3.35 s で記録が切れ、車線変更完了まで観測できていない。同時刻の reference/log.txt に「Collision: true, delay: 0.00, 1 collision(s): Ego and Target」があり、最終フレームの速度は自車 31.667 m/s、相手 21.111 m/s、車間 −1.90 m。シミュレータの衝突終了を優先し、回避不能と判断した。記載の速度差は軌跡からの推定である。この例は採用順の枠外で、SUT 比較に影響しない。
- 上記5件は各 IR に no_lane_change を適用して再実行した。いずれも車線変更と接触が消えた。外乱の寄与を確認した上で、前方に侵入したかで区別した。

意味のある30件から、各セルで ID 順に計16件を採用した。判定は SUT の実行前に固定した。両版とも台帳上の模擬ビルドであり、実車の安全性や事故頻度には外挿できない。

## v3.3 から v3.4 への回帰の疑い

採用した16件（cc_driver 13件、preventable_r157 3件）は全て衝突回避が要求される。v3.3 は全件合格。v3.4 は3セルの4件で、PM1 と v3.3 が回避した割り込みに無減速で接触した。セルごとに同一試験での合格から不合格への変化を回帰の根拠とした。

| 試験 | 初期車間 × 速度のセル（m × km/h） | PM1 最小車間 | v3.3 最小車間 | v3.4 接触時刻 | 接触の確認 |
|---|---|---:|---:|---:|---|
| b003 | 20〜40 × 80〜100 | 2.85 m | 3.60 m | 4.60 s | KPI・衝突終了 |
| b004 | 20〜40 × 80〜100 | 3.80 m | 4.39 m | 5.30 s | 衝突終了・車体座標 |
| b007 | 20〜40 × 100〜120 | 4.01 m | 4.43 m | 3.95 s | KPI・衝突終了 |
| b015 | 40〜60 × 80〜100 | 8.08 m | 8.95 m | 5.05 s | KPI・衝突終了 |

### b004 の照合方法

v3.4 の鳥瞰図は接触印がなく、KPI も collision=false だが、5.30 s で横移動の途中に終了した。再実行時の .cache/runs/REQ-17/cut_in_lht-b004/v3.4/log.txt には同時刻に「TimeUp: false」「Collision: true, delay: 0.00, 1 collision(s): Ego and Target」がある。sim.csv の最終行と ir.json の寸法から次のように検算した。

- 自車の基準点は (181.028, 5.750) m、向き 0 rad。全長 5.04 m、全幅 2.00 m、中心補正 1.40 m なので、車体範囲は x が 179.908〜184.948 m、y が 4.750〜6.750 m。
- 相手の基準点は (186.034, 3.954) m、向き 0.060 rad。中心補正 1.45 m より、左後角の車体座標は (−1.07, 1.00) m。この点を回転・平行移動すると (184.906, 4.888) m となり、自車の内側に入る。道路軸に沿った車間は約 +0.02 m でも車体は接触している。

全32回の SUT 走行について各フレームの両車の向きを使い、両車体の縦横4軸への投影が全て重なるかも確認した。上表の4件のみで重なり、終了ログと一致した。b011 の PM1 も同じ方法で 3.35 s の接触を確認した。末尾の付録A・Bに、再実行の終了ログ、軌跡と実行入力の該当行を収録した。KPI の衝突フラグに限っても不合格は0件から3件に増え、回帰の結論は同じである。

### 回避できた試験の余裕

両版が回避した12件全てで v3.4 は初めて速度低下を観測する時刻が 1.00〜1.90 s 遅く、最小車間が縮小した。時刻は 0.05 s 刻みで初速から 0.01 m/s 超低下した最初の記録を用いた。模擬ビルドの横移動検知設定が 0.3 m から 2.0 m に変わったことと整合する。b002 と b008 では最大減速度 8.34 m/s² で停止した。TTC や車間時間の危険域への進入は併記し、回避要求に対する合否とは区別した。40〜60 m × 100〜120 km/h は b019 だけの比較であり、残り2件の穴は依頼どおり維持した。

## 付録　一次証拠と検算

`python -m src verify REQ-17` が再現した各走行から、実行入力・イベントログ・軌跡の該当行を以下に直接収録した。さらに各入力を esmini v3.13.0、刻み 0.05 s で個別に再実行した。2件とも入力と軌跡はファイル全体がバイト単位で一致し、衝突時刻と終了条件も一致した。KPI の再抽出でも両件の衝突フラグは false のままだった。

### KPI と衝突終了が食い違う理由

`src/mcp_servers/esmini_mcp/kpis.py` の `first_contact` は道路に沿った縦方向と横方向の重なりを調べる。車体の向き h はこの式に入らない。b011 の最終フレームで横方向の基準点間隔は 5.750 − 3.727 = 2.023 m となり、両車の半幅の和 2.000 m を超える。b004 では道路方向のバンパー間隔が 186.034 − 181.028 − 3.920 − 1.070 = +0.016 m 残る。それぞれの条件で未接触と判定される理由は説明できる。終了時刻だけでは衝突を証明できないため、ログの衝突相手・終了条件に加えて、次の方法で両車が重なったことを確認した。

### 添付データだけで行う検算

両走行とも自車の向きは 0 rad、両車の高さ方向の範囲は 0〜1.50 m。平面上で自車の右前角が相手車の矩形内にあれば両車は重なっている。下の CSV の x、y、h 列と実行入力の Center、Dimensions を使う。長さは m、角度は rad で表す。

1. 自車右前角を P = (x_Ego + 1.40 + 5.04/2, y_Ego − 2.00/2) とする。
2. (dx, dy) = P − (x_Target, y_Target) を相手の向き h だけ逆回転する。u = dx cos(h) + dy sin(h)、v = −dx sin(h) + dy cos(h)。
3. 相手の前後範囲は 1.45 ± 5.04/2、左右範囲は ±2.00/2。したがって −1.070 < u < 3.970 かつ −1.000 < v < 1.000 なら右前角は相手の内側にある。

| 走行 | 時刻 (s) | u (m) | v (m) | 右前角の位置 |
|---|---:|---:|---:|---|
| A | 3.300 | 0.3850 | 1.0779 | 相手の側面の外 |
| A | 3.350 | 0.9082 | 0.9560 | 側面から約 44 mm 内側 |
| B | 5.250 | −1.3123 | 0.9344 | 相手の後端の外 |
| B | 5.300 | −1.0363 | 0.8597 | 後端から約 34 mm 内側 |

B の 34 mm は相手の前後軸に沿った自車右前角の入り込み量である。本文の 42 mm は自車の前後軸に沿った相手左後角の入り込み量で、調べた角と軸が異なる。

以下の行番号は各原本の先頭を1とする。CSV はヘッダーと末尾3フレームを掲載し、行末の空白だけを除いた。SHA-256 は抜粋前の全ファイルについて記した。再実行で日時・乱数シード等が変わるログは、衝突行と終了条件を照合する。

### 付録A　cut_in_lht-b011/reference（基準ドライバー PM1）

原本の場所は `.cache/runs/REQ-17/cut_in_lht-b011/reference/`。

**log.txt**（1〜5、8、30、92〜109 行）

```text
esmini GIT REV: v3.13.0-0-28a7fbb7
esmini GIT TAG: v3.13.0
esmini GIT BRANCH: tags/v3.13.0^0
esmini BUILD VERSION: 6533
[] [info] Loaded /workspace/repo/.cache/runs/REQ-17/cut_in_lht-b011/reference/scenario.xosc
[] [info] Run simulation decoupled from realtime, with fixed timestep: 0.05
[] [info] ALKS_R157SM model: ReferenceDriver
[3.350] [info] Collision: true, delay: 0.00, 1 collision(s): Ego and Target, edge: rising
[3.350] [info] Trigger /------------------------------------------------
[3.350] [info] Group 0:
[3.350] [info] TimeUp: false
[3.350] [info] Group 1:
[3.350] [info] Collision: true
[3.350] [info] Triggering entity 0: Ego
[3.350] [info] Trigger  ------------------------------------------------/
[3.350] [info] cut_in_Target_lane_change runningState -> stopTransition -> completeState
[3.350] [info] cut_in_Target_lane_change complete after 1 execution
[3.350] [info] cut_in_Target_lane_change runningState -> endTransition -> completeState
[3.350] [info] TargetManeuver runningState -> endTransition -> completeState
[3.350] [info] TargetGroup complete after 1 execution
[3.350] [info] TargetGroup runningState -> endTransition -> completeState
[3.350] [info] Act runningState -> endTransition -> completeState
[3.350] [info] Story runningState -> endTransition -> completeState
[3.350] [info] storyBoard runningState -> stopTransition -> completeState
[3.350] [info] Closing
```

**sim.csv**（1、132〜137 行）

```csv
time, id, name, x, y, z, h, p, r, roadId, laneId, offset, t, s, speed, wheel_angle, wheel_rot
3.250, 0, Ego, 152.917, 5.750, 0.000, 0.000, 0.000, 0.000, 1, 3, 0.000, 5.750, 152.917, 31.667, 0.000, 5.021
3.250, 1, Target, 157.066, 3.566, 0.000, 0.075, 0.000, 0.000, 1, 2, 1.316, 3.566, 157.066, 21.111, 0.003, 1.253
3.300, 0, Ego, 154.500, 5.750, 0.000, 0.000, 0.000, 0.000, 1, 3, 0.000, 5.750, 154.500, 31.667, 0.000, 3.262
3.300, 1, Target, 158.118, 3.646, 0.000, 0.076, 0.000, 0.000, 1, 2, 1.396, 3.646, 158.118, 21.111, 0.003, 4.269
3.350, 0, Ego, 156.083, 5.750, 0.000, 0.000, 0.000, 0.000, 1, 3, 0.000, 5.750, 156.083, 31.667, 0.000, 1.502
3.350, 1, Target, 159.171, 3.727, 0.000, 0.077, 0.000, 0.000, 1, 2, 1.477, 3.727, 159.171, 21.111, 0.002, 1.002
```

**scenario.xosc**（3、43〜80、172〜194 行）

```xml
  <FileHeader revMajor="1" revMinor="3" date="1970-01-01T00:00:00" author="scenario-factory" description="highway/cut_in_lht cut_in_lht-b011 (ir/1, seed 170933498410018)"/>
  <Entities>
    <ScenarioObject name="Ego">
      <Vehicle name="car_white" vehicleCategory="car">
        <BoundingBox>
          <Center x="1.4" y="0.0" z="0.75"/>
          <Dimensions width="2.0" length="5.04" height="1.5"/>
        </BoundingBox>
        <Performance maxSpeed="69.44444444444444" maxDeceleration="10.0" maxAcceleration="5.0"/>
        <Axles>
          <FrontAxle maxSteering="0.523598775598" wheelDiameter="0.8" trackWidth="1.68" positionX="2.98" positionZ="0.4"/>
          <RearAxle maxSteering="0.523598775598" wheelDiameter="0.8" trackWidth="1.68" positionX="0.0" positionZ="0.4"/>
        </Axles>
      </Vehicle>
      <ObjectController>
        <Controller name="ALKS_R157SM_Controller">
          <Properties>
            <Property name="cruise" value="true"/>
            <Property name="logLevel" value="0"/>
            <Property name="mode" value="override"/>
            <Property name="model" value="ReferenceDriver"/>
          </Properties>
        </Controller>
      </ObjectController>
    </ScenarioObject>
    <ScenarioObject name="Target">
      <Vehicle name="car_red" vehicleCategory="car">
        <BoundingBox>
          <Center x="1.45" y="0.0" z="0.75"/>
          <Dimensions width="2.0" length="5.04" height="1.5"/>
        </BoundingBox>
        <Performance maxSpeed="70.0" maxDeceleration="10.0" maxAcceleration="5.0"/>
        <Axles>
          <FrontAxle maxSteering="0.523598775598" wheelDiameter="0.8" trackWidth="1.68" positionX="2.98" positionZ="0.4"/>
          <RearAxle maxSteering="0.523598775598" wheelDiameter="0.8" trackWidth="1.68" positionX="0.0" positionZ="0.4"/>
        </Axles>
      </Vehicle>
    </ScenarioObject>
  </Entities>
    <StopTrigger>
      <ConditionGroup>
        <Condition name="TimeUp" delay="0.0" conditionEdge="rising">
          <ByValueCondition>
            <SimulationTimeCondition value="10.132" rule="greaterThan"/>
          </ByValueCondition>
        </Condition>
      </ConditionGroup>
      <ConditionGroup>
        <Condition name="Collision" delay="0.0" conditionEdge="rising">
          <ByEntityCondition>
            <TriggeringEntities triggeringEntitiesRule="any">
              <EntityRef entityRef="Ego"/>
            </TriggeringEntities>
            <EntityCondition>
              <CollisionCondition>
                <EntityRef entityRef="Target"/>
              </CollisionCondition>
            </EntityCondition>
          </ByEntityCondition>
        </Condition>
      </ConditionGroup>
    </StopTrigger>
```

原本の SHA-256

```text
14ca289f0157bd92b34b1296898bb102eefe43fce2adb2de6dc39c422bf8f2b9  scenario.xosc
50b21bffa1abf67eca2e8194fad687851589391885825165851dec368911c512  sim.csv
4dc6a122313b58435f701f2638c61e7e4120c91a4a9de0c0eeda31df3bb3d786  log.txt
```

### 付録B　cut_in_lht-b004/v3.4（候補ビルド v3.4）

原本の場所は `.cache/runs/REQ-17/cut_in_lht-b004/v3.4/`。

**log.txt**（1〜5、8、31、93〜110 行）

```text
esmini GIT REV: v3.13.0-0-28a7fbb7
esmini GIT TAG: v3.13.0
esmini GIT BRANCH: tags/v3.13.0^0
esmini BUILD VERSION: 6533
[] [info] Loaded /workspace/repo/.cache/runs/REQ-17/cut_in_lht-b004/v3.4/scenario.xosc
[] [info] Run simulation decoupled from realtime, with fixed timestep: 0.05
[] [info] ALKS_R157SM model: ReferenceDriver
[5.300] [info] Collision: true, delay: 0.00, 1 collision(s): Ego and Target, edge: rising
[5.300] [info] Trigger /------------------------------------------------
[5.300] [info] Group 0:
[5.300] [info] TimeUp: false
[5.300] [info] Group 1:
[5.300] [info] Collision: true
[5.300] [info] Triggering entity 0: Ego
[5.300] [info] Trigger  ------------------------------------------------/
[5.300] [info] cut_in_Target_lane_change runningState -> stopTransition -> completeState
[5.300] [info] cut_in_Target_lane_change complete after 1 execution
[5.300] [info] cut_in_Target_lane_change runningState -> endTransition -> completeState
[5.300] [info] TargetManeuver runningState -> endTransition -> completeState
[5.300] [info] TargetGroup complete after 1 execution
[5.300] [info] TargetGroup runningState -> endTransition -> completeState
[5.300] [info] Act runningState -> endTransition -> completeState
[5.300] [info] Story runningState -> endTransition -> completeState
[5.300] [info] storyBoard runningState -> stopTransition -> completeState
[5.300] [info] Closing
```

**sim.csv**（1、210〜215 行）

```csv
time, id, name, x, y, z, h, p, r, roadId, laneId, offset, t, s, speed, wheel_angle, wheel_rot
5.200, 0, Ego, 178.556, 5.750, 0.000, 0.000, 0.000, 0.000, 1, 3, 0.000, 5.750, 178.556, 24.722, 0.000, 2.877
5.200, 1, Target, 184.121, 3.839, 0.000, 0.060, 0.000, 0.000, 1, 2, 1.589, 3.839, 184.121, 19.167, 0.001, 2.019
5.250, 0, Ego, 179.792, 5.750, 0.000, 0.000, 0.000, 0.000, 1, 3, 0.000, 5.750, 179.792, 24.722, 0.000, 0.125
5.250, 1, Target, 185.078, 3.896, 0.000, 0.060, 0.000, 0.000, 1, 2, 1.646, 3.896, 185.078, 19.167, 0.001, 4.757
5.300, 0, Ego, 181.028, 5.750, 0.000, 0.000, 0.000, 0.000, 1, 3, 0.000, 5.750, 181.028, 24.722, 0.000, 3.657
5.300, 1, Target, 186.034, 3.954, 0.000, 0.060, 0.000, 0.000, 1, 2, 1.704, 3.954, 186.034, 19.167, 0.000, 1.212
```

**scenario.xosc**（3、43〜81、173〜195 行）

```xml
  <FileHeader revMajor="1" revMinor="3" date="1970-01-01T00:00:00" author="scenario-factory" description="highway/cut_in_lht cut_in_lht-b004 (ir/1, seed 170933498410018)"/>
  <Entities>
    <ScenarioObject name="Ego">
      <Vehicle name="car_white" vehicleCategory="car">
        <BoundingBox>
          <Center x="1.4" y="0.0" z="0.75"/>
          <Dimensions width="2.0" length="5.04" height="1.5"/>
        </BoundingBox>
        <Performance maxSpeed="69.44444444444444" maxDeceleration="10.0" maxAcceleration="5.0"/>
        <Axles>
          <FrontAxle maxSteering="0.523598775598" wheelDiameter="0.8" trackWidth="1.68" positionX="2.98" positionZ="0.4"/>
          <RearAxle maxSteering="0.523598775598" wheelDiameter="0.8" trackWidth="1.68" positionX="0.0" positionZ="0.4"/>
        </Axles>
      </Vehicle>
      <ObjectController>
        <Controller name="ALKS_R157SM_Controller">
          <Properties>
            <Property name="cruise" value="true"/>
            <Property name="lateralTrigDistance" value="2.0"/>
            <Property name="logLevel" value="0"/>
            <Property name="mode" value="override"/>
            <Property name="model" value="ReferenceDriver"/>
          </Properties>
        </Controller>
      </ObjectController>
    </ScenarioObject>
    <ScenarioObject name="Target">
      <Vehicle name="car_red" vehicleCategory="car">
        <BoundingBox>
          <Center x="1.45" y="0.0" z="0.75"/>
          <Dimensions width="2.0" length="5.04" height="1.5"/>
        </BoundingBox>
        <Performance maxSpeed="70.0" maxDeceleration="10.0" maxAcceleration="5.0"/>
        <Axles>
          <FrontAxle maxSteering="0.523598775598" wheelDiameter="0.8" trackWidth="1.68" positionX="2.98" positionZ="0.4"/>
          <RearAxle maxSteering="0.523598775598" wheelDiameter="0.8" trackWidth="1.68" positionX="0.0" positionZ="0.4"/>
        </Axles>
      </Vehicle>
    </ScenarioObject>
  </Entities>
    <StopTrigger>
      <ConditionGroup>
        <Condition name="TimeUp" delay="0.0" conditionEdge="rising">
          <ByValueCondition>
            <SimulationTimeCondition value="12.680695652173913" rule="greaterThan"/>
          </ByValueCondition>
        </Condition>
      </ConditionGroup>
      <ConditionGroup>
        <Condition name="Collision" delay="0.0" conditionEdge="rising">
          <ByEntityCondition>
            <TriggeringEntities triggeringEntitiesRule="any">
              <EntityRef entityRef="Ego"/>
            </TriggeringEntities>
            <EntityCondition>
              <CollisionCondition>
                <EntityRef entityRef="Target"/>
              </CollisionCondition>
            </EntityCondition>
          </ByEntityCondition>
        </Condition>
      </ConditionGroup>
    </StopTrigger>
```

原本の SHA-256

```text
4469e904aafe9f94a0dfac4699020044c94010d0029de2e93687090fcf8f35da  scenario.xosc
910e4b8fbb7a33935b6d2875804a132e6ae564ec5350b6761e4584b2ceb58a70  sim.csv
4d2ae25f0f95ba9c6aca68d2908fc3e4829d5b53ba19d85bc4bf988b04d97d69  log.txt
```
