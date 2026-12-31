# REQ-9　本線割り込みの未達セルの補充

## 対象と不足数

[Issue #9](https://github.com/riita10069/scenario-master/issues/9) が指定した初期車間 40〜60 m × 自車速度 100〜120 km/h は、作業開始時の main（7b5e509）で唯一の未達セルだった。`coverage/SUMMARY.md` の穴リスト先頭と `coverage/cut_in_lht.json` の両方で、有効 1 件（`cut_in_lht-b028`）、目標 3 件、優先度 0.28 を確認した。既存の 1 件を残し、不足する 2 件だけを追加する。依頼のリリース判定用の比較には、`sut/registry.yaml` の模擬 SUT v3.3 を基準、v3.4 を候補として使う。結果はデモ用の合成条件に限られる。

## 条件の解釈と承認範囲

指定ファミリー `highway/cut_in_lht` の本線カットイン（S-HW-03）を対象とする。左側通行の直線で、自車より遅い車が右の追越車線から自車前方へ移る。根拠ログが主指標 `gap_x_ego` のセルを指定しているため、「初期車間」は接近開始時の自車前端から相手車後端までの距離と解釈した。車線変更開始時には 1〜3 秒の接近で車間が変わるため、その時点の距離への読み替えは行わない。

論理シナリオ `cut_in_lht.osc` の初期車間は 10〜80 m、自車速度は 80〜120 km/h で、指定範囲は両軸の既存バケツに一致する。機能記述に残る車間下限 20 m との差は今回のセルに影響しない。相対速度、横速度、割り込み開始時刻の追加指定はない。承認済みの制約と目標を維持できるため、`in_range` の `fill_coverage` として申請する。

## 重複の確認

未完了・完了の両方を対象に、GitHub の `scenario-request` Issue と `factory/REQ-*` PR を検索した。[Issue #5](https://github.com/riita10069/scenario-master/issues/5) と [PR #6](https://github.com/riita10069/scenario-master/pull/6) は同じセル・同じビルド比較のため、REQ-5 を重複履歴に記録した。PR はマージ済みで、Issue は終了し、デモのリセット記録がある。現行 main に REQ-5 の証跡はなく、上記の不足が残っている。同一条件で進行中の別依頼はない。

現行の `evidence/requests/*/request.yaml` では、REQ-0 は manifest の設定でこのセルを意図的に 1 件に留めた初期構築に当たる。REQ-7（#7、PR #8）および過去の PR #2、#4 は車間 10〜20 m を扱い、今回のセルとは重ならない。
