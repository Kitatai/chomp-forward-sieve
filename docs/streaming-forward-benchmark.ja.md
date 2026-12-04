# Streaming前向き探索の速度・メモリ比較

先頭行ブロックごとの作業領域再利用と最終吸収マスクの転用を実装した。CLIの既定はstreamingとし、`--retain-positions`で以前の保持方式を選べる。ライブラリの既定は任意局面照会ができる保持方式のまま。[証明とメモリ式](streaming-forward.ja.md)。

## 条件

Intel Core i7-13700K、論理CPU 2固定、各1 worker、直列実行。自動探索はSTOPファイルとOSサービス停止のまま。GCC13.3、-O3 -DNDEBUG -march=native、LTO。こちらC++20、参照C++17。実行順を巡回した5回の中央値。起動から終了までで、配列確保、全列挙、完全Pカタログ出力と対象盤面の初手出力を含む。検証は計測外。

全方式に256MiBの主作業ビットマップ上限を指定。今回の参照は全ビットが一つのセグメントに収まる。参照は必須の完全カタログ出力を行い、対象初手の抽出は計測外。新旧のこちらはその完全カタログに加えて初手を出力する。

chomp-fast Forward Sieve V1固定commit5441d3ca283c250b4334b74b203be42690ac7892、ソースSHA256 bac3e38afede67b1a5f2ded6181285f1253167a91df7be65e69f22d64034d8a6。旧バイナリは変更前のnativeビルド（SHA256 7fa4c506a76651f1bceb44ee2350e517dd9ee5d549843c1d4a877ae04861eea8）。新エンジンはcfc20dfを固定した。後続でCLI既定を変えたが、実測はこの固定バイナリへ`--streaming`/`--retain-positions`を明示して実施した。

## 時間と最大RSS

各セルは秒／MiB。RSSは各実行の最大値を取り、その中央値。仮想メモリ量や配列の計算値ではない。

|盤面|従来版|新streaming|chomp-fast|
|---|---:|---:|---:|
|10×32|3.575秒 / 220.9MiB|3.349秒 / 78.1MiB|8.471秒 / 178.9MiB|
|12×24|3.546秒 / 202.5MiB|3.381秒 / 87.5MiB|7.782秒 / 152.8MiB|
|16×17|4.371秒 / 210.1MiB|4.199秒 / 106.9MiB|7.967秒 / 142.7MiB|

|盤面|従来版からの時間短縮|従来版からのRSS削減|chomp-fast÷streaming時間|
|---|---:|---:|---:|
|10×32|6.34%|64.63%|2.53倍|
|12×24|4.65%|56.81%|2.30倍|
|16×17|3.93%|49.13%|1.90倍|

同じ新バイナリの`--retain-positions`も測定し、通常の単一盤面モードでは従来版とほぼ同等の時間・RSSだった。全標本と最小最大値を生データに残す。今回の改善は主にP履歴の保存をやめることで得ており、任意局面を後から問い合わせる保持モードのメモリが同じように減ったわけではない。

## 実際の自動探索に近い--maxも確認

10×32までの全320長方形の初手を出力する`--max`も各3回測定した。こちらの全320初手が新旧一致し、全方式の完全Pカタログはバイト一致した。

|方式|秒（中央値）|最大RSS（MiBの中央値）|
|---|---:|---:|
|従来版|3.562|220.9|
|新streaming|3.370|78.1|
|chomp-fast|8.502|178.9|

参照は完全カタログのみ、こちらは全初手も出力する。保持版の--max測定には時間の揺れがあり、その全標本も残した。これを保持版自体の安定した高速化とは扱わない。

## 正しさ・再現

全3盤面×全5回で、旧保持版、新保持版、新streaming、参照の完全Pカタログがバイト単位で一致。対象初手も一致。小局面では全ての部分長方形の初手、単一対象だけの集約、任意局面照会の拒否、最終群の出力失敗を確認。通常CTestとASan/UBSanも通過。

- [単一盤面測定の全標本とバイナリハッシュ](../results/research/streaming-forward-benchmark-20261204.json)
- [全320長方形の初手出力を含む測定](../results/research/streaming-forward-max-benchmark-20261204.json)
- [CLI割当と計画側メモリ式の検証](../results/research/streaming-budget-verification.json)

```bash
python3 experiments/benchmark_streaming.py \
  --before /path/to/previous/chomp_forward --after build/native/chomp_forward \
  --reference /tmp/chomp-forward-reference-native \
  --reference-source /tmp/chomp-forward-reference.cpp \
  --opening-checker /tmp/catalog-openings --work-dir /tmp/streaming-repeat
# --board 10x32 --all-openings --repetitions 3 で範囲内の全初手も比較
```

旧版の再構築には3b3b646のソースを別worktreeへ取り出し、同じRelease/native/LTO条件で`chomp_forward`をビルドする。参照はREADMEの固定ソースを同じコンパイラ条件で構築。検査器は`experiments/catalog_openings.cpp`から構築する。

## 20×21については容量計算のみ

主要配列の計算値は約50.05GB→約25.03GB。自動探索の見積もりは小さいdecode表・初手集約・出力バッファの余裕も含め約25.027GB。これは20×21を走らせた最大RSSではなく、速度の外挿もしていない。chomp-fastの20×21での新規計測も未実施。

20×21の本探索も、停止済み自動探索の再開も行っていない。新方式は今後のCLI・自動探索に設定済み。サービス全体45GB・1件30分・1コア・PC用8GiB確保の上限は維持する。方式・バイナリが変わった全局面方式は、再開時に過去の時間切れを新方式で再試行できるよう履歴を区別した。
