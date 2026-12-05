# 長方形盤面の実探索と照合記録

現在の図は [60×60 PNG](../results/atlas/winning-openings.png)・[SVG](../results/atlas/winning-openings.svg)、結果は [JSON](../results/atlas/results.json) です。現在の操作は [自動探索の運用](operations.ja.md) にまとめています。以前の制御スクリプト・日付入りパス・時間予算はGit履歴に残しています。

## 10×42の全勝ち手の照合

0始まりの全勝ち手は `(4,35), (6,29), (7,25)` です。未変更のchomp-fast Forward V1 `5441d3ca283c250b4334b74b203be42690ac7892` の完全Pカタログと全419合法初手を照合し、3手が過不足なく一致しました。[照合記録](../results/research/survey-10x42-reference-validation.json)。[Padhi論文との照合](padhi-comparison.md)も別に記録しています。

## 以前の単独比較

10×32の完全Pカタログを同じ条件で出す比較を3回実施しました。i7-13700K、GCC13.3、native+LTO、各1ワーカー、起動から出力完了までの中央値は、固定参照chomp-fastが8.4546秒、当時の既定版が3.5328秒でした。全カタログは毎回完全一致しています。[全標本・条件・バイナリハッシュ](../results/research/survey-benchmark.json)。これは当時の版の比較であり、現在の全構成の性能を保証しません。

## 記録の扱い

正常終了、完全な部分長方形出力と既存記録との一致を確認した結果だけを公開します。時間切れや停止した盤面の途中出力は未解決のままです。既知の正方形の定理による図の補完は数値探索結果と区別します。過去の試行ログと測定はローカルの `runs/` と研究記録に保持しています。
