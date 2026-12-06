# ビルド・実装の使い分け・検証

[成果報告](../README.ja.md) · [English](usage.md)

## ビルドと実行

CMake 3.15以上、C++20と`unsigned __int128`に対応したGCCまたはClangが必要です。ディスクを使う実験版はLinux/POSIX環境を前提にします。研究検証・実験管理にはPython 3、図の生成にはMatplotlibも使います。

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j2
./build/chomp_forward --board 8 32
./build/chomp_forward --max 8 32
ctest --test-dir build --output-on-failure
```

座標は0始まりの`(行, 列)`、`(0,0)`が毒です。高さは1〜63・幅は1〜10000、全局面の組合せ順位が64ビットに収まる範囲を扱います。Pカタログ出力には高さ＋幅≤63が必要です。表現できることと、実用的な時間で完了することは別です。

## 実装の使い分け

|実行ファイル|用途|状態|
|---|---|---|
|`chomp_forward`|補完情報を段階的に広げ、作業領域と共有する前方ふるい|CLI既定、1ワーカー|
|`chomp_segmented`|固定した補完情報とディスク再生による分割探索|省メモリ向けの厳密な実験版|
|`chomp_enum`|メモ化した再帰探索|研究・独立検証用に維持|
|`chomp_parallel_research`|atomic ORによる並列復元|検証済みだが全体の改善が小さく、未採用|
|`chomp_core`|補完関数の族をまとめて処理|研究用、既定では使わない|
|`chomp_four_research`・`chomp_durfee_research`・`chomp_rectangle_research`|限定した局面集合の厳密な計算|研究用|

詳細は`chomp_forward --help`を参照してください。`--bitmap-mib`は作業領域の上限であり、**プロセス全体の上限ではありません**。補完情報なども含めた見積りが必要です。任意局面の照会を残す場合は`--retain-positions`を使います。`--catalog NEW_FILE`は全非空P局面を、順位順・リトルエンディアン64ビット境界キーで出力します。

```sh
# ディスクを使う分割実験版の小さな実行例
./build/chomp_segmented --max 8 9 --checkpoint 7 --memory-bytes 1073741824
```

一時再生ファイルは32 GiBを上限とし、終了時に回収されます。途中停止からの再開機能はありません。「補完チェックポイント」はメモリ上の計算用構造であり、途中の出力を完成結果として扱いません。

## 正確性と測定

完全Pカタログ、全ての部分長方形の勝ち手、独立全探索、表現上限と異常系を照合しています。並列研究版はASan/UBSan・ThreadSanitizerでも検査しました。[正確性の証明と資源上限](../docs/checkpoint-segmentation.ja.md)。

詳細な技術ベンチマークでは固定版chomp-fastとの比較、盤面・ワーカー数・出力範囲・コンパイラ設定・反復数を明示します。実測RSS、配列容量の計算値、異なる出力範囲は区別します。[測定資料の索引](../docs/README.md#measurements-and-hardware)から各条件を確認できます。過去の表を現在の既定版の性能として扱いません。

## ディレクトリ案内

|場所|内容|
|---|---|
|`src/`・`include/`|再利用する探索実装とインターフェース|
|`tests/`|独立した全探索による検証|
|[experiments/](../experiments/README.md)|実験用CLI・オラクル・検証・ベンチマーク|
|[scripts/](../scripts/README.md)|自動探索の管理、結果出力、再現用ツール|
|[docs/](../docs/README.md)|設計の証明、研究の到達点、測定資料|
|[results/](../results/README.md)|研究の検証記録と公開図表|
|[ops/](../ops/README.md)|サービスの説明と旧設定例|
|`runs/`・`build/`|Git管理しない実行状態とビルド成果物|

カタログを出さない前方探索は、高さ63以下・幅10000以下・順位が64ビットに収まる範囲を扱います。Pカタログは従来どおり高さ＋幅≤63です。分割版の内部保存はそれより広い盤面にも対応し、順位差を可逆圧縮します。[正確性と照合結果](wide-rank-forward.md)。

[One-hour wide-rectangle survey and live diagnostics](wide-hour-survey.md).
