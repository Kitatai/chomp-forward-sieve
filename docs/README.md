# Documentation index / 資料索引

Start with the [current README](../README.md) / [日本語](../README.ja.md). For the running survey, use [operations](operations.ja.md). Historical measurements, proof status and implementation adoption are separate; an experiment is not automatically the default engine.

## Usage and preliminary report

- [Build, engine selection and verification](usage.md) / [日本語](usage.ja.md)
- [Preliminary results: conditions, validation and snapshot](results.md)
- [Agreement with Padhi’s Chomp census](padhi-comparison.md)

## Current engines and correctness

- [Wide rank-only forward solving and validation](wide-rank-forward.md)

- [固定補完マスクと分割前方ふるい](checkpoint-segmentation.ja.md)
- [先頭行ブロック単位の前向き探索](streaming-forward.ja.md)
- [Order-aware one-bit absorption mask](absorption-mask.md)
- [順序を利用した1ビット吸収マスク](absorption-mask.ja.md)
- [Completion, absorption, and certified Chomp pruning](completion-theorem.md)
- [補完・吸収定理と、証明に基づくChompの枝刈り](completion-theorem.ja.md)

## Measurements and hardware

- [並列復元の検証と採用判断](parallel-replay.ja.md)
- [Streaming前向き探索の速度・メモリ比較](streaming-forward-benchmark.ja.md)
- [射影条件の速度測定](projection-benchmark.ja.md)
- [Durfee表による再帰探索の打ち切り：統合と構築込み計測](durfee-integration-benchmark.ja.md)
- [大盤面での追加測定と採用判断](durfee-large-benchmark.ja.md)
- [Boundary/period theorem performance screen](research-performance.md)
- [Low-level review and screening](lowlevel-review.md)
- [GPUへの切り出しの検討](gpu-review.ja.md)
- [Grouped core-family completion engine](core-family-engine.md)
- [局面族単位の実験エンジン](core-family-engine.ja.md)

## Completion and periodicity research

- [補完関数による探索削減の研究](research-summary.ja.md)
- [Completion size-bound equality classification (proved candidate; priority unclaimed)](research-boundary.md)
- [A proved mod-4 completion family (priority not claimed)](research-period.md)
- [Bounded-deletion lemma for near-extremal completion](research-deletion.md)
- [Fixed-core arm completion: finite-state certificate](core-periodicity.md)
- [任意の固定形を有限状態で扱う周期認定](core-periodicity.ja.md)
- [Interior-deficit upper bound candidate — NOT PROVED](interior-deficit-conjecture.md)

## Four-row and near-square research

- [4×n Chomp literature check ](four-row-literature.md)
- [4×nで既知のことと証明の目標](four-row-status.ja.md)
- [4×n初手一意性の証明研究：進捗](four-row-proof-progress.ja.md)
- [Four-row opening: common-child reply confinement](four-row-fork-geometry.md)
- [Four-row audit of the three-row rightmost-hole method](four-row-rightmost-hole.md)
- [4行境界の第1・第2欠落定理](four-row-two-holes.ja.md)
- [正方形近傍の探索省略：証明済みの射影証明書と残る課題](near-square-pruning.ja.md)
- [最大内接正方形による、閉じた局面族の完全判定](durfee-pruning.ja.md)
- [Durfee正方形から、長方形を避ける閉じた局面族へ](durfee-rectangle-extension.ja.md)

## Operations, sources and history

- [自動探索の状態確認と運用](operations.ja.md)
- [Algorithm sources and attribution](attribution.md)
- [広い長方形盤面の実探索](rectangle-survey.ja.md)
- [Repository layout and naming](repository-layout.md)

Earlier README versions are retained in Git history, rather than duplicated here.

- [One-hour wide rectangles: limits, targets and live diagnostics](wide-hour-survey.md)
