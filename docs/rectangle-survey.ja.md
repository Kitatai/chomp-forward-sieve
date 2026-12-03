# 広い長方形盤面の実探索

2026-12-03、ユーザー指定の約1時間を上限に開始。実測で速かった既定の `chomp_forward` を使用し、研究用coreエンジンは使いません。

## 図とデータ

- [広域PNG](../images/chomp_winning_moves_wide.png)：横62、縦32。数字は勝ち手の個数。
- [詳細SVG](../results/rectangles-20261203/chomp_winning_moves_detail.svg)、[PDF](../results/rectangles-20261203/chomp_winning_moves_detail.pdf)：各マスの全勝ち手。
- [単体HTML](../results/rectangles-20261203/chomp_winning_moves.html)：ダウンロードしてブラウザで開くと、マスの選択で全勝ち手と出所を表示。
- [CSV](../results/rectangles-20261203/chomp_winning_moves.csv)、[全結果JSON](../results/rectangles-20261203/results.json)。

水色は勝ち手1個、橙は複数、灰色は未取得（未探索・時間切れ・対象外を含む）です。1×1の既知の負けは白のL。座標は0始まりで、(0,0)が毒です。転置から得た結果にはTを付け、出所の計算盤面を記録しています。図の外側の記録はJSONに保持し、表示時だけ切り出します。

実行中はローカルの `runs/rectangles-20261203/` に結果と図を更新します。上記の `results/` と `images/` は開始時のスナップショットで、探索終了時に最終版へ自動コピーされます。旧20×20図は上書きしていません。既存画像の画素を読み取って未検証の値を埋めることもしません。

## 実行方針

`--max H W`で一度全局面を分類すると、H×W以内の全長方形の初手を照会できます。これを利用して大きな境界盤面だけを実行し、盤面ごとの繰り返し探索を避けます。まず細長い1×62〜9×54、10×42などの節目、次にメモリ範囲内の境界へ進みます。

同時2ジョブ、各ジョブの主ビットマップ＋補助マスク推定12GiB以内。開始前にはMemAvailableを確認し、PC用に8GiB以上を残します。各ジョブは最大5分、全体は元の開始から最大1時間。境界ジョブが時間切れなら、残り時間で幅を1つ下げる適応的な追加段階を実行します。追加段階は元の1時間予算を延長しません。

終了コード0かつH×W件すべての出力を確認したジョブだけを反映します。途中で切れたジョブは部分結果を採用しません。重複する盤面では勝ち手の完全一致を確認し、取得済み結果と転置結果を保持します。ビットマップのチェックポイント機能ではありませんが、完了済み盤面のJSONは各ジョブ後に保存します。

進捗は `runs/rectangles-20261203/status.json`、各ジョブの記録は `events.jsonl`。停止は `touch runs/rectangles-20261203/STOP` で行えます。継続監視も停止指示に従います。実行中に同じ出力先で二重起動しないでください。

## 10×42の確認

既定版で得た全勝ち手は `(4,35), (6,29), (7,25)`。未変更のchomp-fast Forward V1 `5441d3ca283c250b4334b74b203be42690ac7892` の完全Pカタログとも全3手が一致しました。全419合法初手を照合し、余分な勝ち手がないことも確認しています。[照合記録](../results/rectangles-20261203/10x42-reference-validation.json)。

参照版には1GiBのビットマップ上限があるため、この確認では参照版の分割モードを使いました。探索と並行した正しさの検査であり、10×42の公平な速度比較としては扱いません。

## chomp-fastとの性能比較

探索の並列ジョブを始める前に、同じ10×32の完全Pカタログを出す条件で単独比較を3回実施。i7-13700K、GCC13.3、native+LTO、各1ワーカー、起動から出力完了までの中央値は、chomp-fast **8.4546秒**、既定版 **3.5328秒**（約2.39倍）でした。全カタログが毎回完全一致しています。[バイナリ・ソースのハッシュと生データ](../results/rectangles-20261203/benchmark.json)。

広域探索のジョブ時間は同時実行で競合するため、この単独比較と混同しません。各広域サイズの未測定なchomp-fast性能を推定値で埋めません。

## 再現

```bash
python3 scripts/run_chomp_campaign.py \
  --solver build/native/chomp_forward \
  --output runs/new-survey --seconds 3600 --job-seconds 300 \
  --memory-gib 12 --workers 2 --plotter scripts/plot_chomp_campaign.py
```

参照比較を含める場合は `--reference` と `--reference-source` にREADMEで固定した参照実装を指定してください。`continue_chomp_campaign.py` は元の予算内の幅縮小、`export_chomp_campaign.py` は表示・保存用の最終コピーを担当します。`plot_chomp_campaign.py` だけでも保存済みJSONから図を再生成できます。
