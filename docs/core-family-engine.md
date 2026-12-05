# Grouped core-family completion engine

[日本語](core-family-engine.ja.md)

This is a research executable, `chomp_core`, not a replacement for the default forward engine. It implements the [fixed-core completion reduction](core-periodicity.md) as consecutive tail-family processing, eliminating the full-board N bitmap and inverse propagation. It uses a byte per clipped tail completion and independent, uncapped verification of built-in periodic certificates.

## Exact processing and correctness

Write each tail uniquely as `(A,1^c)`, where every row of A is >=2, and M=H−1. Its existing Ferrers rank is

`rank(A,1^c) = base(A)+c`,

because each unit row contributes `C(M−i,M−i)=1`. Thus one core's family is a contiguous interval of length M−len(A)+1. Increasing-length DFS preorder over cores visits these intervals consecutively. Any positive-length core bite produces a lexicographically earlier core at the same total tail height. A zero-length bite gives a constant prefix, and a bite in the ones suffix gives an earlier member of the same family.

`visit` precomputes each core child's base and row count once; the address then increases by one per height. A cumulative bit mask represents prior same-family completion values. Absorption is checked before the remaining child reads. All values are capped at W+1; ignoring capped children for mex among1..W is exact, as is absorption comparison against a width<=W. The capped data are never used to certify infinite periodicity. Different core bites give distinct child profiles, so no child sorting/deduplication is required.

The built-in certificates cover subcores of `(4,4)` and `(3,3,3)`. On startup, an independent uncapped all-child recurrence reconstructs each history mask at the onset and one period later, checks their full joint equality, checks closure, safe thresholds and every exported offset. After validation, certified family suffixes use direct periodic values. `--no-periods` disables the certificate path for an ablation. Regenerate the data with:

```bash
python3 scripts/generate_core_period_data.py --output /tmp/core_period_data.inc
cmp /tmp/core_period_data.inc src/core_period_data.inc
```

The full catalog is emitted in existing top-row/full-rank order by scanning valid tail-rank prefixes for each top length. Absorbed completions are not duplicated as actual P profiles. No P-catalog buckets or main bitmap are retained. Catalog scanning nevertheless makes states−1 byte comparisons, and each P must be decoded for output.

## Matched comparison

Intel Core i7-13700K; GCC13.3 Release `-O3 -DNDEBUG -march=native -flto`, C++20 ours/C++17 reference; one worker; three repetitions; medians include launch, certificate verification, allocation and identical complete raw P-catalog output. Validation is outside timing. Reference is chomp-fast Forward V1 `5441d3ca283c250b4334b74b203be42690ac7892`; source and binary hashes are in the [raw report](../results/research/chomp-core-family-comparison.json).

| Board | chomp-fast s | Default forward s | Core periods s | Core no periods s |
|---|---:|---:|---:|---:|
| 8x24 | 0.054999 | 0.027821 | 1.064357 | 1.054184 |
| 8x32 | 0.345687 | 0.162032 | 8.237783 | 8.216950 |
| 32x4 | 0.003053 | 0.006642 | 0.016888 | 0.016608 |

| Board | chomp-fast RSS MiB | Default RSS MiB | Core RSS MiB |
|---|---:|---:|---:|
| 8x24 | 4.88 | 5.06 | 6.19 |
| 8x32 | 12.75 | 14.62 | 18.19 |
| 32x4 | 3.94 | 3.94 | 3.94 |

All four complete catalogs matched byte for byte on every repetition; the opening lists also matched. The32x4 task is so short that launch overhead and noise are substantial; its small mode differences do not establish a speed benefit. The unmodified pinned reference restricts height<=32; a proposed58x4 comparison was rejected by that bound and replaced with32x4, without modifying the reference.

## What this experiment rejects

On8x32, 12,620,256 cores cover15,380,937 tails: average family length is only1.219. Its tail height is at most7, below the currently certified onsets, so no periodic values apply. The direct mex engine performs1,065,920,319 child reads. Reducing inverse writes did not compensate for those reads and per-core preparation. On32x4,199 periodic values are used among52,360 tails, still too few to accelerate the full task.

A byte per tail can exceed the default main bitmap plus absorption mask; removing the main bitmap does NOT imply lower memory. Raw table ratio is approximately `8H/(W+2H)` relative to the current default bitmaps, ignoring rounding/decoder/process memory. It is4/3 on8x32, consistent with the measured increase.

The general theorem and certificates are valid but this processing layout is rejected as a default optimization. The default solver is unchanged. Future integration should target large certified regions whose omitted work exceeds dependency processing, or a compact transfer representation of the core itself. Adding more per-profile theorem checks is not justified by these measurements.

## Validation

Native tests compare exact catalogs with and without periods on6x7,24x3,3x24,1x62,62x1;24x3 exercises certified suffixes. Position queries also match the independent exhaustive game oracle on6x7. Empty tails, budget rejection, INT_MIN/INT_MAX dimensions and repeated certificate regeneration are checked. ASan/UBSan verification passes with leak detection disabled for the environment. Performance comparison independently validates8x24,8x32,32x4 against chomp-fast.

## Sources

Completion, absorption and size bounds: Huddleston–Shurman (2002), as attributed in [completion-theorem.md](completion-theorem.md). General fixed-core periodicity: [Byrnes (2003)](https://math.colgate.edu/~integers/dg3/dg3.pdf). Rank conventions and existing repository infrastructure are retained from our solver. chomp-fast remains the credited forward-design reference and pinned performance/correctness baseline; this new direct mex engine is not its inverse-propagation algorithm. No mathematical priority or new performance improvement is claimed.
