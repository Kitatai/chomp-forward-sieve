# 自動探索の状態確認と運用

この手順は2026-12-05時点の時間無制限キューについてのものです。以前のサービス設定や時間予算は[実験履歴](rectangle-survey.ja.md)として残しています。

## 現在の制御

- ユーザーサービス：`chomp-unlimited-sequence.service`。
- キュー：`runs/unlimited-sequence-20261204/status.json`。
- 各実験：同ディレクトリ配下の`19x22/`など。固定バイナリ、metadata.json、status.jsonを保持。
- 計算ログ：`runs/rectangles-20261203/盤面名.stdout`。
- 公開先：`results/rectangles-20261203/`と`images/chomp_winning_moves_wide.png`。

1コア、OSサービス全体45,000,000,000 B、計画上限40 GiBと管理処理等の余裕を使います。サービスのRuntimeMax、全体・各盤面の時間上限は無効です。初期優先順は19×22→20×22→21×22、その後は未探索の実行可能候補を局面数順に進みます。完了した先行ジョブに含まれる盤面は重複計算しません。

## 図の更新と探索優先順位

図は1件専用の状態だけでなく、実行バイナリの所属先から全体キューを読み、完了済み・重複を除いたP1〜P9を表示します。P1の枠は現在実行中であることを示します。計算自体は1件ずつです。`metadata.json`の`sequence_status_path`で参照したキューを確認できます。

60×60のPorcelain版は、公開結果ディレクトリの`porcelain-60x60-full.png`・`.svg`と、`images/chomp_winning_moves_60x60.png`へ同期されます。未記録マスは全て同じ灰色です。`metadata.json`の`square_report`に優先順位と件数を記録します。データ・優先順位・描画処理が変わらない間は、この図の再描画を省きます。

`design/atlas/`は比較用の固定スナップショットのままです。現在の進捗を見る場合は自動更新版を使ってください。

## 確認

```sh
systemctl --user status chomp-unlimited-sequence.service
cat runs/unlimited-sequence-20261204/status.json
cat runs/rectangles-20261203/status.json
```

`active_board`が現在の対象です。各実験の`target_jobs[].state`がdoneまたはcoveredであることを確認します。外側のfinishedやcampaignのcompleteだけでは成功とは限りません。timeout・failed・blockedは未解決です。以前のSIGSTOP一時停止を含む19×22の壁時計時間には注記があり、速度比較には使いません。

## 停止

```sh
touch runs/unlimited-sequence-20261204/STOP
systemctl --user stop chomp-unlimited-sequence.service
```

途中結果を確定保存しません。再開用チェックポイントはなく、未完了の盤面は最初から計算する必要があります。STOPや固定バイナリを手動で変更してから再起動すると、別の条件で実験してしまうため、再実行時は新しい実行ディレクトリと明示した条件を使います。

## 整理・開発時の注意

実行中に`runs/`の移動・削除、固定バイナリの上書き、制御ファイルの書き換えをしません。ビルド先と実行バイナリは別です。`results/rectangles-20261203/`と画像は実験が更新する公開成果物です。ソース整理のコミットへまとめて取り込みません。

現在のキューはtransientなユーザーサービスです。ログアウト・OS再起動後の継続は保証していません。`ops/chomp-survey-autopilot.service`は旧方式の設定例であり、現在のキューを開始するものではありません。

## パス整理について

公開用の固定成果は `results/atlas/`、デザイン案は `design/atlas/` に整理しています。実行中サービスが使う日付入りの `runs/` と `results/rectangles-20261203/` は稼働中の互換性のため維持します。新しい公開物は日付でフォルダを増やさず、日時をメタデータ、版をGitで管理します。[構成と移行方針](repository-layout.md)。
