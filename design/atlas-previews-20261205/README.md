# 盤面一覧のデザイン検討

実験中の図とは別の、固定スナップショットによる配色・見せ方の候補です。自動更新や本番への採用はしていません。図中の表記は英語です。何を数えた図かを明示するタイトル・具体的な凡例・軸・優先順位の説明を残し、デザイン名・配色の説明・カテゴリ件数は図から外しています。

[3案の比較](comparison.png)

|案|意図|PNG|SVG|
|---|---|---|---|
|A / Porcelain|柔らかな青緑、琥珀、紫。穏やかな案|[PNG](porcelain.png)|[SVG](porcelain.svg)|
|B / Blueprint|青の濃淡と紫紅。2手・3手の位置を強調|[PNG](blueprint.png)|[SVG](blueprint.svg)|
|C / Midnight|暗い背景、金、ラベンダー。画面向け|[PNG](midnight.png)|[SVG](midnight.svg)|

大量の「1」と転置記号を省略し、2手・3手の数字を残しました。強い罫線は細い隙間へ変更し、軸目盛りを間引いています。小さな数字には背景とのコントラストが高い文字色を選びます。

未探索・計算未完了は灰色です。P1〜P9と実行中の枠は勝ち手の分類とは別に扱います。データの変更・推測はしていません。表示範囲は高さ1〜32、幅1〜62。1×1の既知の負けを除き、入力にない結果は未確定のままです。正方形の定理による追加補完も行っていません。

転置由来の情報と全勝ち手は入力スナップショットに保持しています。`manifest.json`に元データのハッシュ、カテゴリ件数、優先順位、配色を記録しました。3案は全て同じ入力です。

## 再生成

リポジトリのルートで実行します。以下は実験中のデータを再読込せず、保存済みのスナップショットから再現します。

```sh
python3 scripts/render_design_previews.py \
  --results design/atlas-previews-20261205/results.snapshot.json \
  --status design/atlas-previews-20261205/status.snapshot.json \
  --sequence design/atlas-previews-20261205/sequence.snapshot.json \
  --output-dir design/atlas-previews-20261205
```

## 全体表示の60×60版

[PNG](porcelain-60x60-full.png) · [SVG](porcelain-60x60-full.svg)

上下両側を表示し、記録のないマスは全て同じ灰色です。符号化の範囲を示す斜線や注記は付けていません。元の横長版とは別ファイルで、実験中の図は変更していません。現在の記録だけを使い、未記録マスの理論補完はしていません。

```sh
python3 scripts/render_square_preview.py \
  --snapshot-dir design/atlas-previews-20261205 --size 60 --layouts full
```

現在の進捗を反映する自動更新版は、リポジトリの`images/chomp_winning_moves_60x60.png`です。このフォルダの図は固定スナップショットです。
