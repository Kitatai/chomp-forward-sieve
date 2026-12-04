# 射影条件の速度測定（2026-12-04）

結論：今回の追加条件は小さな早期判定の改善に留まり、正方形近傍の大幅高速化にはならなかった。13×14では中央値の短縮は約0.13%で、実測範囲が重なっている。全局面方式のメモリを削減する結果でもない。

自動探索をSTOPファイルとsystemd停止で完全停止してから計測した。計測後も停止したまま。取得済み結果は保持。

## 条件

Intel Core i7-13700K、論理CPU 2へ全プロセスを固定、各方式1 worker、直列実行。GCC 13.3、-O3 -DNDEBUG -march=nativeとLTO。再帰・既定版はC++20、参照はC++17。各盤面7回、方式の実行順を巡回。中央値はプロセス起動から終了までで初期化・出力を含む。各回新プロセス、永続キャッシュなし。計測外で正しさ検証。

再帰版は最大14×16で両方を同条件ビルドし、--cache-mib 64。変更前src/search.cppはac6d307、変更後は29708e7。差は射影による早期判定の追加。既定のchomp_forwardは今回の変更を含まない。

参照はchomp-fast Forward Sieve V1 commit5441d3ca283c250b4334b74b203be42690ac7892、ソースSHA256 bac3e38afede67b1a5f2ded6181285f1253167a91df7be65e69f22d64034d8a6。参照と既定版はともに256MiBの主ビットマップ上限と全Pカタログ出力を指定。今回の盤面はセグメント分割を要しない。

**処理範囲の違い**：新旧再帰版は全勝ち初手のみ。既定全局面版とchomp-fastは全Pカタログを出力する。後者2つだけが同じ全局面列挙範囲の性能比較であり、再帰版との時間差を同一アルゴリズムの速度差とは扱わない。参照の初手抽出とカタログ照合は計測外。

## 時間（秒、中央値）

|盤面|再帰・変更前|再帰・変更後|今回条件による短縮|既定全局面版|chomp-fast|
|---|---:|---:|---:|---:|---:|
|11×12|0.234929|0.229911|2.14%|0.006740|0.010028|
|12×13|1.148293|1.134803|1.17%|0.018989|0.032448|
|13×14|3.804113|3.799307|0.13%|0.064433|0.117261|

## 最大RSS（MiB、各回最大値の中央値）

|盤面|再帰・変更前|再帰・変更後|既定全局面版|chomp-fast|
|---|---:|---:|---:|---:|
|11×12|67.69|67.69|4.12|4.12|
|12×13|67.69|67.69|4.50|4.12|
|13×14|67.69|67.69|7.12|6.00|

今回条件による再帰版のメモリ差は確認できなかった。既定全局面版とchomp-fastの速度・メモリ差は既存実装どうしの差であり、射影条件の成果ではない。

## 正しさと再現

全7回で両全局面版のPカタログをソート後に完全一致照合。新旧再帰版と参照カタログからの全勝ち初手も一致。11×12は(8,8)、12×13は(9,10),(10,8)、13×14は(2,2)。座標0始まり。

[生データとバイナリハッシュ](../results/research/projection-benchmark-20261204.json)に全標本・最小最大値・RSSを保存。実行ハーネスは`experiments/benchmark_projection.py`。カタログ初手検査器は`experiments/catalog_openings.cpp`。

```bash
# 同じソース集合で変更前・後を作る。両方とも同一コンパイラ・同一上限。
git show ac6d307:src/search.cpp > /tmp/search-before.cpp
g++ -std=c++20 -O3 -DNDEBUG -march=native -flto \
  -DCHOMP_N_GRID_SIZE=14 -DCHOMP_M_GRID_SIZE=16 -I include \
  src/main.cpp src/ferrers_key.cpp src/memo_table.cpp src/row_state.cpp \
  src/solve.cpp /tmp/search-before.cpp -o /tmp/chomp-before
g++ -std=c++20 -O3 -DNDEBUG -march=native -flto \
  -DCHOMP_N_GRID_SIZE=14 -DCHOMP_M_GRID_SIZE=16 -I include \
  src/main.cpp src/ferrers_key.cpp src/memo_table.cpp src/row_state.cpp \
  src/solve.cpp src/search.cpp -o /tmp/chomp-after
g++ -std=c++20 -O3 experiments/catalog_openings.cpp -o /tmp/catalog-openings
python3 experiments/benchmark_projection.py \
  --before /tmp/chomp-before --after /tmp/chomp-after \
  --forward build/native/chomp_forward \
  --reference /tmp/chomp-forward-reference-native \
  --reference-source /tmp/chomp-forward-reference.cpp \
  --opening-checker /tmp/catalog-openings --work-dir /tmp/projection-repeat
```

大きな盤面への外挿はしない。少なくとも今回の3盤面では、初期盤面を丸ごと省略する定理に代わる規模の改善は得られていない。
