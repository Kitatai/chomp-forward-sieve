[English](README.md)

# Chomp Forward Sieve

Chompの局面を前方ふるいで分類するC++20の実験実装です。[Kitatai/chomp-memoized-search](https://github.com/Kitatai/chomp-memoized-search)からGit履歴を引き継いだ派生版です。改良済みの再帰探索も、比較・検証用に残しています。

[George Yancey氏のchomp-fast](https://github.com/georgeyanceyjr-hash/chomp-fast/blob/main/README_FORWARD_V1.md)で説明されている前方印付けの考え方を参考に、行長と組合せ順位を使って独立に実装しました。相手のソースコードは取り込んでいません。

## ビルドと実行

CMake 3.15以上、C++20、`unsigned __int128`に対応したコンパイラ（GCCやClang）が必要です。

```bash
git clone https://github.com/Kitatai/chomp-forward-sieve.git
cd chomp-forward-sieve
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j

# 8×32以下の全長方形の必勝初手を表示
./build/chomp_forward --max 8 32

# 8×32の初手だけを表示（内部では枠内の全局面を分類）
./build/chomp_forward --board 8 32

ctest --test-dir build --output-on-failure
```

座標は0始まりの `(行, 列)` で、`(0,0)`が毒です。縦横の上限は実行時に指定します。
ビットマップ上限は既定で256 MiB、`--bitmap-mib MiB`で変更できます。超える指定は割り当て前に拒否します。
高さ・幅は正数、高さ＋幅は63以下です。表現可能であることと実用的に計算可能であることは別です。

現在は単一スレッド・全面ビットマップの試作です。チェックポイント、再開、分割ビットマップ、必敗局面カタログ出力は未実装です。
10×42ならビットマップ本体は約1.98 GBですが、**この実装での10×42はまだ実行していません**。

## 1ビットで分類できる理由

末尾を0で埋めた非増加の行長 `a[0..H-1]` に、次の順位を付けます。

```
rank(a) = sum(C(H - i - 1 + a[i], H - i), i = 0..H-1)
```

合法手で移動すると順位が必ず小さくなります。非空局面を順位の小さい順に走査し、未印の局面を必敗（P）と確定します。
その局面へ1手で移動できる全ての大きい局面を生成し、勝ち（N）と印付けします。

0ビットは「走査位置より先なら未確定、走査済みなら必敗」です。ビットと走査位置を合わせて3状態を区別します。
空盤面は除外します。逆向きの局面生成は、必敗局面の等しい行長の区間を、行長の順序を保ちながら伸ばして行います。

ビットマップ本体は `8 * ceil(C(H+W,H)/64)` バイトで、別途小さな行長・二項係数テーブルが必要です。
再帰探索のメモファイルとは互換性がありません。

## 検証と測定

6×7以下の全Ferrers図形について、再帰探索と独立した単純な全探索を照合しています。
7×8、3×42の全図形も独立した全探索と一致しています。
必勝初手、転置、旧ハッシュとの一致と衝突、容量制限キャッシュの追い出し、ファイル保存・読み込み・切り詰め検出、細長い盤面を検証しています。
AddressSanitizerとUndefinedBehaviorSanitizerも通過しました。実行環境で非対応のためLeakSanitizerは無効にしています。

2026-12-03、GCC 13.3、`-O3 -DNDEBUG`、単一スレッド、ディスク入出力なし、**双方8×32用の設定**で256長方形を比較した単回測定です。

|方式|時間|最大常駐メモリ|
|---|---:|---:|
|改良済み再帰探索|24.91秒|18.9 MiB|
|前方ふるい試作|0.25秒|12.6 MiB|

全256盤面の必勝手一覧が一致しています。10×42の倍率予測や、chomp-fastとの性能比較ではありません。
比較を再現するビルド・実行コマンドは[英語README](README.md#verification-and-measurements)にあります。

## 残している再帰探索

`chomp_enum` はメモ化した勝敗探索、転置正規化、Ferrers順位を使います。
ビルド時の上限は既定で10×42、`CHOMP_N_GRID_SIZE`と`CHOMP_M_GRID_SIZE`で変更できます。

```bash
./build/chomp_enum --yes --board 8 32 --no-cache
./build/chomp_enum --yes --board 8 32 --cache-mib 64
```

`--no-cache`を付けない密なテーブル方式は、実行ディレクトリの`memo_NxM.bin`を読み書きします。
テーブルとファイルのサイズは `ceil(C(N+M,N)/4)` バイトで、既定の10×42では3,955,006,055バイトです。
更新時には一時ファイル用の空き容量も必要です。同じファイルへ並行保存しないでください。

`--cache-mib`はキーを完全照合する置換キャッシュで、ディスク保存を無効にします。
追い出した局面は再計算するため結果の厳密性を保ちますが、容量不足では極端に遅くなることがあります。
容量指定はテーブルの上限であり、プロセス全体の上限ではありません。

## 由来とライセンス

- 元コード・履歴・MITライセンス：[Kitatai/chomp-memoized-search](https://github.com/Kitatai/chomp-memoized-search)
- 前方ふるいの考え方の参照先：[georgeyanceyjr-hash/chomp-fast](https://github.com/georgeyanceyjr-hash/chomp-fast)
- 元の盤面表現・順位付け・検証基盤は、再帰探索とともに残しています。前方ふるいの中核は新規実装で、再帰探索のメモテーブルや盤面クラスは直接使いません。

[LICENSE](LICENSE)を参照してください。
