# 自動探索の操作

操作はリポジトリのルートから行います。探索は会話を待たず、ユーザーサービス `chomp-survey.service` で1件ずつ動きます。

```sh
python3 scripts/manage_survey.py start
python3 scripts/manage_survey.py status
python3 scripts/manage_survey.py stop
```

## 対象と制限

- 図の破線と同じ、1盤面24時間以内の推定範囲から未取得盤面を選びます。
- 縦横は60まで。既知の正方形の定理を使うため、未取得の正方形を数値探索しません。1〜3行を重複探索しません。
- 端を優先します。通常の前方探索でメモリ予算内に収まる盤面には、幅広の盤面も含めて前方探索を使います。分割が必要で全局面の順位が64ビットに収まるなら分割版、それ以外は既存の128ビット再帰版を使います。
- 1件24時間の実行上限、1コア、最も低い通常CPU優先度 `Nice=19`、計画予算40 GiB、サービス全体45,000,000,000 Bです。
- 時間切れは未解決として次へ進み、不一致や計算失敗はキューを停止します。範囲の予測は再帰版の速度保証ではありません。

停止した盤面は途中から再開できません。再開時には確定済み盤面を省略し、中断した盤面を含む未取得候補からキューを再計算します。同じ盤面の再試行は `-attempt-2` など別の記録を作り、以前の測定を上書きしません。

## ファイル

|パス|内容|
|---|---|
|`runs/sequence/status.json`|全体キュー、実行中の `active_board`、完了・時間切れ一覧|
|`runs/sequence/盤面名/`|各実行の固定バイナリ・引数・状態・終了時記録|
|`runs/survey/results.json`|確定結果の原本|
|`runs/survey/盤面名.stdout`|計算出力。未完了の出力は結果として取り込まない|
|`runs/survey/events.jsonl`|実行履歴|
|`runs/bin/versions/`|内容ハッシュ別に固定した実行エンジン|
|`results/atlas/`|公開用の結果・図・測定情報|

`runs/` はGit管理外です。再生成できる図・キャッシュは一時物ですが、確定結果、出力ログ、測定記録と固定バイナリは再現性のため保持します。稼働中には移動・削除しません。

## 自動更新

確定結果の検証後、`results/atlas/winning-openings.png`・`.svg`、JSONと日英READMEを自動更新します。採用済みの60×60表示・英語表記・正方形の理論補完・24時間予測線を共用し、図にはP番号を表示しません。キュー優先順位は実行状態JSONに残します。

これはローカルファイルの更新です。GitHubへの公開はコミット・push時で、自動pushはしません。

```sh
python3 scripts/export_chomp_campaign.py --campaign runs/survey --destination results/atlas
python3 scripts/update_readme_results.py --report-dir results/atlas --check
```

正常終了、全域出力、既存結果との一致、座標の合法性を確認した結果のみ採用します。19×22の過去の一時停止を含む実測時間は注記を保持します。アルゴリズムのチェックポイントは中断再開用ファイルではありません。

起動時に `build/native/` の検証済みバイナリを内容ハッシュ別に保存し、各試行へコピーします。過去のバイナリを上書きしません。幅広盤面の切替検証は [こちら](wide-rank-forward.md)。

分割版はH+W>63でも全局面の組合せ順位がuint64に収まれば可逆圧縮した順位差の一時ファイルを使用します。11×60はC=54、予備込み推定37.94 GBで選択されます。一時ファイル上限32 GiBとOSメモリ上限45 GBは維持し、近似へ切り替えません。詳細は[分割方式](checkpoint-segmentation.ja.md)を参照してください。

横長の新計画は `python3 scripts/manage_survey.py start --profile wide-hour` で選択します。高さ4〜10を対象に各1時間上限です。旧atlasプロファイルは再開しません。[対象・正確性・途中出力](wide-hour-survey.md)。
