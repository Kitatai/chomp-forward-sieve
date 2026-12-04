[English](README.md)

# Chomp Forward Sieve

[Kitatai/chomp-memoized-search](https://github.com/Kitatai/chomp-memoized-search)のGit履歴を引き継いだ、Chompの勝敗を厳密に計算するC++20実装です。前方ふるいはGeorge Yancey氏の[chomp-fast](https://github.com/georgeyanceyjr-hash/chomp-fast)の説明とソースを直接参照しています。[出所と対応箇所](docs/attribution.md)。

本リポジトリは個人のプロジェクトです。実装や研究結果の検証を行っていますが、コード・数学的な議論・説明・報告結果に誤りが含まれる可能性があり、正確性を保証するものではありません。誤りを発見された場合は、ぜひご報告ください。

## ビルドと実行

CMake 3.15以上、C++20と`unsigned __int128`に対応したGCCまたはClangが必要です。ディスクを使う実験版はLinux/POSIX環境を前提にします。研究検証・実験管理にはPython 3、図の生成にはMatplotlibも使います。

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j2
./build/chomp_forward --board 8 32
./build/chomp_forward --max 8 32
ctest --test-dir build --output-on-failure
```

座標は0始まりの`(行, 列)`、`(0,0)`が毒です。高さ・幅は正数、高さ＋幅は63以下です。表現できることと、実用的な時間で完了することは別です。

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

完全Pカタログ、全ての部分長方形の勝ち手、独立全探索、表現上限と異常系を照合しています。並列研究版はASan/UBSan・ThreadSanitizerでも検査しました。[正確性の証明と資源上限](docs/checkpoint-segmentation.ja.md)。

性能報告では固定版chomp-fastとの比較、盤面・ワーカー数・出力範囲・コンパイラ設定・反復数を明示します。実測RSS、配列容量の計算値、異なる出力範囲は区別します。[測定資料の索引](docs/README.md#measurements-and-hardware)から各条件を確認できます。過去の表を現在の既定版の性能として扱いません。

## 自動探索と結果

設定した優先順は19×22→20×22→21×22、その後はメモリ内に収まる未探索候補です。1コア・OSメモリ上限45 GB・時間制限なしで動かします。正常完了し、既存結果との重複も一致したものだけを図へ反映し、未完了のマスは灰色のままです。現在の対象は静的な説明ではなく、実行状態ファイルで確認します。

[盤面一覧の図](images/chomp_winning_moves_wide.png) · [公開結果](results/rectangles-20261203/results.json) · [状態確認と停止手順](docs/operations.ja.md)。

## ディレクトリ案内

|場所|内容|
|---|---|
|`src/`・`include/`|再利用する探索実装とインターフェース|
|`tests/`|独立した全探索による検証|
|[experiments/](experiments/README.md)|実験用CLI・オラクル・検証・ベンチマーク|
|[scripts/](scripts/README.md)|自動探索の管理、結果出力、再現用ツール|
|[design/](design/README.md)|本番の図とは別の配色・見せ方の検討|
|[docs/](docs/README.md)|設計の証明、研究の到達点、測定資料|
|[results/](results/README.md)|研究の検証記録と公開図表|
|[benchmarks/](benchmarks/README.md)|以前の固定条件ベンチマーク・証明書|
|[ops/](ops/README.md)|サービスの説明と旧設定例|
|`runs/`・`build/`|Git管理しない実行状態とビルド成果物|

## 由来とライセンス

[chomp-fastとの対応表](docs/attribution.md)に参照したコミットと具体的な設計の出所を記載しています。補完理論には先行研究があり、証明・有限照合・未証明の予想を区別しています。[LICENSE](LICENSE)を参照してください。

以前の長いREADME、性能表、再現コマンドは[履歴スナップショット](docs/history/README-20261205.ja.md)へ保存しました。

## 以前の節へのリンク

<a id="並列復元の評価既定版への採用は見送り"></a>
[並列復元の評価：既定版への採用は見送り](docs/history/README-20261205.ja.md#並列復元の評価既定版への採用は見送り)

<a id="固定チェックポイントによる分割実験版"></a>
[固定チェックポイントによる分割実験版](docs/history/README-20261205.ja.md#固定チェックポイントによる分割実験版)

<a id="ブロック単位のstreaming前段階の測定"></a>
[ブロック単位のstreaming：前段階の測定](docs/history/README-20261205.ja.md#ブロック単位のstreaming前段階の測定)

<a id="従来の保持方式1ビット吸収マスク"></a>
[従来の保持方式：1ビット吸収マスク](docs/history/README-20261205.ja.md#従来の保持方式1ビット吸収マスク)

<a id="chomp-fastから何を参考にしたか"></a>
[chomp-fastから何を参考にしたか](docs/history/README-20261205.ja.md#chomp-fastから何を参考にしたか)

<a id="まだ取り込んでいない知見"></a>
[まだ取り込んでいない知見](docs/history/README-20261205.ja.md#まだ取り込んでいない知見)

<a id="1ビットで分類できる理由"></a>
[1ビットで分類できる理由](docs/history/README-20261205.ja.md#1ビットで分類できる理由)

<a id="検証と測定"></a>
[検証と測定](docs/history/README-20261205.ja.md#検証と測定)

<a id="吸収マスク導入前復号改善時点の性能"></a>
[吸収マスク導入前：復号改善時点の性能](docs/history/README-20261205.ja.md#吸収マスク導入前復号改善時点の性能)

<a id="gccのcpu最適化ビルドでの直接比較"></a>
[GCCのCPU最適化ビルドでの直接比較](docs/history/README-20261205.ja.md#gccのcpu最適化ビルドでの直接比較)

<a id="コンパイラの違いも確認"></a>
[コンパイラの違いも確認](docs/history/README-20261205.ja.md#コンパイラの違いも確認)

<a id="初期版とchomp-fastの直接比較"></a>
[初期版とchomp-fastの直接比較](docs/history/README-20261205.ja.md#初期版とchomp-fastの直接比較)

<a id="証明に基づく枝刈りと補完関数の研究"></a>
[証明に基づく枝刈りと補完関数の研究](docs/history/README-20261205.ja.md#証明に基づく枝刈りと補完関数の研究)

<a id="選択式の射影前方ふるい"></a>
[選択式の射影前方ふるい](docs/history/README-20261205.ja.md#選択式の射影前方ふるい)

<a id="3方式の同条件比較"></a>
[3方式の同条件比較](docs/history/README-20261205.ja.md#3方式の同条件比較)

<a id="追加のハードウェア検討"></a>
[追加のハードウェア検討](docs/history/README-20261205.ja.md#追加のハードウェア検討)

<a id="残している再帰探索"></a>
[残している再帰探索](docs/history/README-20261205.ja.md#残している再帰探索)
