# Durfee表による再帰探索の打ち切り：統合と構築込み計測

最大内接正方形の辺長d≤Dの全局面を先に解き、再帰探索と候補子の早期判定からこの表を参照する機能を追加した。研究oracleと再帰版は`include/durfee_oracle.hpp`の同一計算を共有する。公開CLIは`chomp_enum --durfee D`、既定では無効。

幅・高さが表の範囲外、またはd>Dなら通常探索へ戻る。表引きは行長・列長からFrobenius座標を直接作るため、子局面の追加コピーや全高の走査は不要。構築完了後にのみ検索側へ公開する。ヒット数は繰り返し参照も含み、削減した固有ノード数ではない。

## 測定条件

自動探索はSTOPファイルとsystemdで停止したまま。Intel Core i7-13700K、論理CPU 2固定、1 worker、方式を巡回順に直列実行、各7回の中央値。GCC 13.3、-O3 -DNDEBUG -march=nativeとLTO。再帰・既定全局面版C++20、参照C++17。

再帰版は全方式とも同一バイナリ（最大14×16）、64MiB有限キャッシュ、各回新規プロセス、永続キャッシュなし。`--durfee`なしとD=2,3,4,5を比較する。計時は起動から終了までで、メモリ初期化・Durfee表の構築・検索・出力を全て含む。構築時間だけを除外して高速化とはしない。

chomp-fast固定版Forward Sieve V1 commit5441d3ca283c250b4334b74b203be42690ac7892、ソースSHA256 bac3e38afede67b1a5f2ded6181285f1253167a91df7be65e69f22d64034d8a6。参照と既定全局面版は256MiBの主ビットマップ上限と完全Pカタログ出力を指定する。今回の対象ではセグメント分割不要。

**出力範囲の違い**：再帰版は対象長方形の全勝ち初手。既定全局面版とchomp-fastは完全Pカタログまで出力する。後者2つが同じ列挙範囲の比較であり、再帰版との時間差は出力範囲が異なる比較として読む。初手抽出と正しさ検証は計測外。

## 時間（秒、中央値）

|盤面|再帰・無効|D2|D3|D4|D5|既定全局面版|chomp-fast|
|---|---:|---:|---:|---:|---:|---:|---:|
|11×12|0.228609|0.231208|0.229110|0.238491|0.305829|0.006686|0.010117|
|12×13|1.123014|1.158698|1.130004|1.116974|1.233604|0.019100|0.032448|
|13×14|3.736985|3.853711|3.705406|3.421384|3.405288|0.064315|0.116843|

## メモリ（最大RSSの中央値、MiB）

|盤面|再帰・無効|D2|D3|D4|D5|既定全局面版|chomp-fast|
|---|---:|---:|---:|---:|---:|---:|---:|
|11×12|67.69|67.69|67.69|67.69|67.69|4.12|4.12|
|12×13|67.69|67.69|67.69|67.69|67.88|4.50|4.12|
|13×14|67.69|67.69|67.69|67.88|68.06|7.12|6.00|

## 判断

13×14ではD4で約8.45%、D5で約8.88%短縮した。D4は表構築約0.258秒、D5は約1.292秒を含む。D4とD5の時間範囲は重なっており、D5が安定して優れるとは主張しない。ヒットはD4で13,183,639回あるが、これは候補子の繰り返し照会も含む。

11×12ではD4が約4.3%遅く、D5は約33.8%遅い。12×13のD4は約0.5%短縮に留まり、範囲も重なる。D2は今回の全3盤面で遅くなった。従ってデフォルトでは無効とし、対象とDを指定する実験機能として残す。

64MiBキャッシュを維持しているため、メモリ削減はない。13×14のD4は勝敗表103,392 bytesが追加され、最大RSSは約67.69→67.88MiB。全局面版は変えておらず、20×21全体のメモリ見積もりは改善しない。今回の3盤面で再帰版がchomp-fastや既定全局面版より高速になった結果でもない。

## 検証

- D2〜D6の各統合設定で6×7内の全非空局面を独立P/Nと照合。早期判定単体も照合し、表が実際に参照されたことを確認。
- 共有した研究oracleの全小局面を独立Python再帰と、固定版chomp-fastカタログで検証。
- 全計測回で全方式の初手が一致。既定全局面版とchomp-fastの完全Pカタログもソート後に完全一致。
- 通常CTestとASan/UBSanの全テストが通過。

[全標本・構築時間・ヒット数・バイナリハッシュ](../results/research/durfee-integration-benchmark-20261204.json)。今回測定用の再帰ビルドは最大14×16で、--cache-mib 64を使用。独立Python検証は`experiments/verify_durfee_oracle.py`。

## 再現

```bash
g++ -std=c++20 -O3 -DNDEBUG -march=native -flto \
  -DCHOMP_N_GRID_SIZE=14 -DCHOMP_M_GRID_SIZE=16 -I include \
  src/main.cpp src/ferrers_key.cpp src/memo_table.cpp src/row_state.cpp \
  src/solve.cpp src/search.cpp -o /tmp/chomp-durfee-recursive
/tmp/chomp-durfee-recursive --yes --board 13 14 --cache-mib 64 --durfee 4
python3 experiments/benchmark_durfee.py \
  --recursive /tmp/chomp-durfee-recursive --forward build/native/chomp_forward \
  --reference /tmp/chomp-forward-reference-native \
  --reference-source /tmp/chomp-forward-reference.cpp \
  --opening-checker /tmp/catalog-openings --work-dir /tmp/durfee-repeat
```

`/tmp/catalog-openings`は`experiments/catalog_openings.cpp`から構築する。Durfee表は各CLI実行で構築し、永続化しない。最大勝敗表512MiBの制限があり、その容量は再帰キャッシュとは別枠。自動探索は今回も停止のまま、専用バイナリは更新していない。

追加測定：[1GiBキャッシュでの大盤面比較と採用判断](durfee-large-benchmark.ja.md)。この記録の64MiBでの改善を、大容量キャッシュ・大盤面の効果へそのまま外挿しない。
