# Wide boards without a boundary-key catalog

The original forward sieve required H+W<=63 for every mode. That is necessary for its exported 64-bit boundary-word catalog, but it is stronger than the arithmetic requirements of catalog-free classification. This extension preserves the credited forward-sieve algorithm; it is not a new theorem of Chomp.

## Separation of representations

A bounded Ferrers diagram has a combinatorial rank in [0, C(H+W,H)). The existing propagation, completion flags and opening capture operate on that rank and the explicit row profile. They do not use the boundary word unless a catalog is requested. Removing the catalog does not remove any state or legal move.

The constructor now checks dimensions individually in 1..63, computes the state count in exact 128-bit arithmetic and rejects it before any cast unless it is at most UINT64_MAX−63. That margin makes the subsequent rounded-word expressions safe. Existing allocation budgets still apply. Every binomial rank term and working/completion domain is bounded by the full state count.

`run(catalog)` rejects H+W>63 before writing any bytes, and the CLI rejects such an export before creating its file. `boundary_key()` has a defensive guard as well. The segmented engine separately supports exact ranked scratch records, as described in [checkpoint segmentation](checkpoint-segmentation.ja.md). Exported boundary catalogs retain their original width restriction.

## Correctness

The rank order and every propagation step are unchanged. Legal children have smaller ranks, while inverse moves mark only larger ranks. Completion and absorption invariants are exactly those in [the existing proof](completion-theorem.md). Retained, projected and streaming computation do not depend on boundary-word length. Thus the existing induction applies whenever the rank and allocation bounds hold.

## Validation

Tests compare every shape in 2×63, 63×2 and 3×62 with an independent all-legal-move recursion, and compare streaming/eager/deferred opening lists. Wide catalog rejection is checked before output; unrepresentable state counts are rejected. Existing complete-catalog and original-dimension tests remain enabled. All of these passed native and ASan/UBSan checks; LeakSanitizer itself is unavailable in the sandbox's tracing environment, so those runs disable leak detection explicitly.

Before adoption, wide production examples must also match every previously recorded subrectangle opening. Benchmark reports distinguish new samples from older survey measurements, and record that the fixed chomp-fast reference rejects the wide dimensions. A separate supported-size matched catalog comparison is retained.

## Production adoption and measured cases

Only the dimension/rank and catalog checks are adopted in the production engine. The experimental recursive certificate and parallel implementations are separate and disabled. [Production validation](../results/research/wide-rank-production-validation.json) checks all 44 previously recorded boards newly eligible for forward solving within 40 GiB; all match, along with 916 overlapping recorded entries including transposes. Unchanged narrow-forward regions were not rerun at the user's request.

[Three-run measurements](../results/research/wide-rank-forward-benchmark.json) use the isolated research build, with recursive experimental options disabled. Production adoption extracts only the wide-rank checks and is validated separately. One pinned logical CPU, native GCC13.3/LTO, including initialization and all subrectangle output:

|Board|New median wall time|New median peak RSS|Historical recursive wall time|
|---|---:|---:|---:|
|6×60|0.114 s|5.70 MB|68.19 s|
|7×60|1.266 s|24.38 MB|746.60 s|
|8×60|15.395 s|198.38 MB|6696.15 s|

Historical values are existing survey runs, with different process priority/affinity and background conditions; they are not paired benchmark repetitions. New timings were recorded while the previous recursive survey was still running. The pinned chomp-fast reference rejects these dimensions. For a supported 8×32 box, the same report records complete-catalog agreement (812,330 P positions) and process times of 0.164 s here and 0.365 s for chomp-fast. Both write the full catalog; this CLI also prints the root openings, so this is not a precisely matched opening-output timing claim. The raw report records all hashes, samples and conditions.

The active queue now selects catalog-free forward solving whenever its estimated memory fits; segmentation uses lossless rank-delta scratch records when H+W>63 and the full rank fits uint64. Wider rank domains retain the exact recursive fallback, with its 24-hour attempt limit. Runtime predictions are estimates, not part of outcome classification. Frozen production binaries are named by content hash and copied into each attempt; prior binaries and interrupted logs remain available.
