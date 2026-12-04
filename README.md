[日本語](README.ja.md)

# Chomp Forward Sieve

An experimental C++20 solver that classifies rectangular Chomp positions with a forward sieve. Derived from [Kitatai/chomp-memoized-search](https://github.com/Kitatai/chomp-memoized-search), with its Git history preserved. The improved recursive solver remains available for comparison and verification.

The forward engine is a reimplementation informed directly by the documentation **and source** of [George Yancey's chomp-fast](https://github.com/georgeyanceyjr-hash/chomp-fast). Its algorithm and several concrete design choices come from that work; see the detailed attribution below.

## Parallel replay evaluation: not adopted

A 4/8-worker replay prototype passed exact P-catalog/opening checks, ASan/UBSan, and ThreadSanitizer. On 16×17, three-run medians were 5.839s for the deployed single-worker solver, 5.853s for the 8-worker prototype, and 6.276s for pinned chomp-fast with 8-worker segmented replay. Replay itself improved about 2.18×, but additional serial cost eliminated the overall gain. The default remains unchanged; research code is isolated in `chomp_parallel_research`. [Conditions, correctness, and complete comparisons](docs/parallel-replay.ja.md). The original frozen-binary survey has resumed.

## Experimental fixed-checkpoint segmentation

The new `chomp_segmented` keeps completion flags through width C, segments later blocks, and replays all later P sources from a bounded temporary file. It uses exact classification without sampling or approximate position matching. For 21×22 with C=20, its principal-array allocation is **34.46 GB**, versus 67.28 GB for the deferred default. That target has not been run; speed and RSS superiority, including against chomp-fast, remain unmeasured.

The C++ implementation passed 100 configurations checking complete P catalogs and every subrectangle opening, with ASan/UBSan checks. Complete catalogs also match pinned chomp-fast on ten supported boards. [Design, correctness proof, attribution, and resource limits](docs/checkpoint-segmentation.ja.md). A dedicated sequence runs 19×22, then 20×22 and 21×22 on one core under a 45 GB OS memory cap, without time limits. It then advances through other unsolved memory-feasible candidates in state-count order. Only successful exact results update the atlas; failures stop the queue. The experimental engine is not the CLI default.

The default engine now also grows completion flags lazily and shares their arena with work storage. Its 20×21 principal arrays require 17.23 GB; that experiment completed. The following table records the earlier streaming variant, before deferred arena sharing.

## Block-streaming absorption: earlier measurements

The CLI reuses work storage per top-row length and borrows the absorption mask for the final block. All winning openings and the complete P catalog are preserved. Use `--retain-positions` for the original stored-position mode; the C++ library still defaults to retained storage.

One worker, GCC13.3 native/LTO, complete P catalog output included, five rotated-order repetitions. Cells show time / median peak RSS.

|Board|Previous|Streaming|chomp-fast|
|---|---:|---:|---:|
|10×32|3.575s / 220.9MiB|3.349s / 78.1MiB|8.471s / 178.9MiB|
|12×24|3.546s / 202.5MiB|3.381s / 87.5MiB|7.782s / 152.8MiB|
|16×17|4.371s / 210.1MiB|4.199s / 106.9MiB|7.967s / 142.7MiB|

Every complete catalog matched byte-for-byte. Time fell by about 4–6% and peak RSS by 49–65% against the previous solver. At that stage, the principal-array estimate for 20×21 fell from about 50.05 to 25.03 GB. [Proof](docs/streaming-forward.ja.md), [measurements and pinned chomp-fast comparison](docs/streaming-forward-benchmark.ja.md).

## Retained absorption mode (previous CLI default)

The following tables record the historical retained-position engine, before streaming.

The completion research is now used in the default forward sieve. A one-bit tail mask records that a P completion has already been discovered, instead of keeping the projected engine's byte-valued completion table. Increasing first-row order makes those flags sufficient to suppress **all first-row inverse propagation**. Completed main-bitmap words are reused as P bits, so no second full bitmap is needed. [Proof of the sweep and representation invariants](docs/absorption-mask.md).

GCC 13.3, native CPU optimization and LTO, one worker, same i7-13700K/Linux and identical canonical P catalog output. Five-repeat medians with rotated execution order; startup/output/coverage checks included, byte-for-byte validation excluded. Reference is the pinned chomp-fast Forward V1 below; new and legacy modes share one binary.

| Board | chomp-fast | Legacy (`--no-absorption-mask`) | New default | Reference / new |
|---|---:|---:|---:|---:|
|8x32|0.348 s|0.194 s|0.160 s|2.17x|
|10x32|8.431 s|4.838 s|3.546 s|2.38x|
|12x24|7.747 s|4.593 s|3.521 s|2.20x|

Median peak RSS:

| Board | chomp-fast | Legacy | New default |
|---|---:|---:|---:|
|8x32|12.8 MiB|13.1 MiB|14.6 MiB|
|10x32|178.9 MiB|179.2 MiB|220.5 MiB|
|12x24|152.6 MiB|152.8 MiB|202.2 MiB|

Every complete catalog matched in every repetition. [Raw results and binary hashes](benchmarks/chomp-absorption-comparison.json). This is a speed/memory tradeoff, not a memory saving against chomp-fast or the legacy engine. The auxiliary mask adds `8*(ceil(C(W+H-1,H-1)/64)+1)` bytes during the sweep and is freed afterward. The main bitmap budget excludes this additional mask and decoder tables.

```bash
./build/chomp_forward --board 8 32                       # streaming default
./build/chomp_forward --board 8 32 --no-absorption-mask  # legacy retained bitmap
python3 scripts/compare_theorem.py --reference /path/to/reference   --reference-source /path/to/reference.cpp --solver ./build/native/chomp_forward   --board 8x32 --board 10x32 --board 12x24 --repeats 5 --compare-legacy   --build-description 'GCC 13.3 native + LTO; reference C++17 pthread, local C++20'   --report comparison.json
```

Tests cover both representations with every decoder configuration and independent exhaustive queries, including 2x61/61x2. Native and portable/sanitizer builds are checked. Full-word saturation summaries and rank-enclosure pruning were also screened but were slower, so no code from those variants was retained. [Rejected-variant screening](benchmarks/rejected-certificate-screening.json).

The older tables below describe prior versions, before this absorption-mask default. No 10x42 run or parallel speedup is claimed.

## Build and run

Requires CMake 3.15+, a C++20 compiler, and support for `unsigned __int128` (e.g. GCC or Clang).

```bash
git clone https://github.com/Kitatai/chomp-forward-sieve.git
cd chomp-forward-sieve
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j

# List winning first moves for all rectangles through 8x32.
./build/chomp_forward --max 8 32

# List only the 8x32 opening moves; still classify all positions in that box.
./build/chomp_forward --board 8 32

ctest --test-dir build --output-on-failure
```

Coordinates are zero-based `(row, column)`; `(0,0)` is poisoned. Width and height are supplied at runtime. The default bitmap budget is 256 MiB; `--bitmap-mib MiB` raises or lowers it. Requests exceeding the budget are rejected before bitmap allocation. Height and width must be positive and sum to at most 63. Encoding limits do not guarantee a computation is practical.

This is a single-thread prototype with a full bitmap. Checkpoints, resume and segmented bitmaps are not implemented. Optional `--catalog NEW_FILE` exports all nonempty P positions as headerless little-endian 64-bit boundary keys in combinatorial-rank order, matching the reference format. Existing output paths are rejected; partial output after interruption is not a checkpoint. A 10x42 bitmap would need about 1.98 GB, but **10x42 has not been run with this implementation**.

## What comes from chomp-fast

The forward engine was written here **after reading both the documentation and source** of George Yancey's `chomp-fast`, not merely its project description. The core forward-sieve algorithm and the following design choices are based on that work; this repository does not claim to have invented them. No source file from that repository is vendored here.

Reference examined: [`georgeyanceyjr-hash/chomp-fast` at commit `5441d3ca283c250b4334b74b203be42690ac7892`](https://github.com/georgeyanceyjr-hash/chomp-fast/tree/5441d3ca283c250b4334b74b203be42690ac7892), specifically:

- [Forward Sieve V1 documentation](https://github.com/georgeyanceyjr-hash/chomp-fast/blob/5441d3ca283c250b4334b74b203be42690ac7892/README_FORWARD_V1.md).
- [Forward Sieve V1 source](https://github.com/georgeyanceyjr-hash/chomp-fast/blob/5441d3ca283c250b4334b74b203be42690ac7892/forward_sieve_v1.cpp), SHA-256 `bac3e38afede67b1a5f2ded6181285f1253167a91df7be65e69f22d64034d8a6`.
- [Timing scope and caveats](https://github.com/georgeyanceyjr-hash/chomp-fast/blob/5441d3ca283c250b4334b74b203be42690ac7892/timing-forward-v1.md), [manifest](https://github.com/georgeyanceyjr-hash/chomp-fast/blob/5441d3ca283c250b4334b74b203be42690ac7892/FORWARD_V1_MANIFEST.json).
- [Earlier V12 documentation](https://github.com/georgeyanceyjr-hash/chomp-fast/blob/5441d3ca283c250b4334b74b203be42690ac7892/README_V12.md) and [implementation notes](https://github.com/georgeyanceyjr-hash/chomp-fast/blob/5441d3ca283c250b4334b74b203be42690ac7892/implementation-notes.md), inspected for rectangular traversal, lookup and restart context. The current engine follows Forward V1 rather than V12's membership-query solver.

| Referenced design | Reference location | Use in this repository |
|---|---|---|
| Increasing-rank P discovery followed by forward N marking; cursor distinguishes unknown from P | `Sieve::run` | `run` / `run_absorbing`; same topological invariant, with additional proved absorption flags |
| Row-profile combinatorial rank and precomputed per-row binomial terms | `Sieve` constructor, `term`, `Context::unrank` | `terms_`, `rank`, `decode`; binary-search decoding, bounded suffix lookup and prefix reuse are local implementation choices |
| Generate predecessors by extending constant-length row plateaus | `Context::propagate`, `extend` | `propagate`, `extend`; this predecessor construction is based on the reference design |
| Update only changed row contributions to rank | `Context::extend` | `value - old_term + new_term` in extension generation |
| Scan zero bits wordwise and observe marks created inside the current word | `Sieve::run` | `std::countr_zero` scan and refreshed bitmap reads |
| Collapse a zero-row suffix to a contiguous rank interval; handle a final row as a range | `Context::extend`, `mark` | `extend`, `mark_range`; positive plateaus are not assumed contiguous |
| Specialize one-row plateaus instead of recursing | `Context::propagate` | `propagate` direct marking loop |
| Raw boundary-key P catalog and full-catalog verification | `Context::key`, catalog documentation and verifier workflow | Optional `--catalog` emits matching little-endian keys; comparison checks every byte |

The inherited work from `chomp-memoized-search` remains substantial in the recursive baseline, board representation, Ferrers ranking, combinatorial helper, build and validation infrastructure. It should not be confused with authorship of the new forward-sieve algorithm. Local choices include a full bitmap without retained P sources, binary-search decoding, runtime bounds/budget checks, opening-move queries and verification against the retained solver.

### Further lessons not yet implemented

| Reference technique | Potential benefit | Correctness or resource constraint |
|---|---|---|
| Segmented bitmap and replay of earlier P sources | Bound bitmap size for larger boards | Retained P sources consume extra memory; bitmap size is not total RAM |
| Bucket P sources by the final segment they can affect | Avoid useless replay and free expired sources | The maximum reachable rank must be exact or a conservative upper bound |
| Rank bounds on extension branches | Skip branches outside the active segment | Discard only branches proven disjoint from that segment |
| Parallel replay with atomic OR, then a join before discovery | Parallelize independent known-P marking | New P discovery within a segment remains ordered; naively parallelizing it can misclassify positions |
| Separate computation, replay and catalog-validation timings | Identify bottlenecks and compare fairly | Match workers, bitmap policy, output and compiler flags; published cross-machine times are not controlled comparisons |

The current reference Forward V1 speed build **does not support resume**. Its earlier V12 checkpoint machinery is a different implementation; it must not be presented as a feature already present here.

## Why one bit is enough

For a padded nonincreasing row profile `a[0..H-1]`, rank is

```
rank(a) = sum(C(H - i - 1 + a[i], H - i), i = 0..H-1)
```

Every legal move decreases rank. Scan nonempty positions in increasing rank. In the basic algorithm an unmarked position is losing (P): all earlier P positions have already marked every position that can reach them. Generate every larger position that can reach this new P position and mark it winning (N).

Future main-bitmap words hold explicit N marks; the absorption mask supplies implicit first-row wins. In the default engine, a fully processed word is replaced by its P bits, so the sweep cursor determines which representation applies. With `--no-absorption-mask`, the legacy engine instead retains N bits and interprets processed zeros as P. Empty is excluded. Predecessors extend constant-length plateaus while preserving row order.

The main bitmap takes `8 * ceil(C(H+W,H)/64)` bytes. The default additionally uses the one-bit tail mask described above and bounded decoder tables; the legacy mode omits the tail mask. It is not compatible with the recursive solver's memo files.

## Verification and measurements

Tests compare all diagrams through 6x7 against both the recursive solver and an independent exhaustive row-model solver. Every diagram through 7x8 and 3x42 is also checked independently. Tests cover opening moves, transposition, legacy ranks, hash collisions, bounded-cache eviction, persistence, truncated files, and thin boards. AddressSanitizer and UndefinedBehaviorSanitizer checks passed; LeakSanitizer was disabled because it is unsupported in the execution environment.

Performance results are reported with a chomp-fast baseline below. The recursive solver is retained as a correctness oracle and for comparisons with the original approach.

## Earlier cached-decoding baseline

The next optimization round adds implementation choices developed here on top of the credited forward-sieve design:

- Pack up to four suffix row lengths into a small rank-indexed table. Its default limit is **256 KiB**; reduce the suffix length automatically if necessary.
- Reuse a prefix over its exact rank interval. For prefix rank contribution `base`, last prefix length `cap`, and `k` suffix rows, that interval is `[base, base + C(cap+k,k))`. Increasing-rank discovery often stays in the same interval, so the prefix does not need decoding again.
- When a prefix changes, reuse individual previous row lengths if their binomial intervals still contain the residual rank.
- On Linux, request transparent huge-page advice for bitmap allocations of at least 32 MiB. The request is best-effort: acceptance does not guarantee physical huge pages. Unsupported platforms retain normal allocation.

These are local implementation optimizations, not a new forward-sieve algorithm. Extra memory consists of the bounded decode table and small bookkeeping; the main bitmap still uses one bit per state. Experiments with grouped writes, plateau skipping and extra catalog buffering did not show a dependable improvement and were not retained.

Controls for reproducible ablation:

```bash
./build/chomp_forward --board 8 32 --decode-tail 0 --no-huge-pages  # original binary decoder
./build/chomp_forward --board 8 32 --decode-tail 4 --no-prefix-cache --no-huge-pages
./build/chomp_forward --board 8 32 --decode-tail 4 --no-huge-pages
./build/chomp_forward --board 8 32                              # current defaults
```

The runtime prints the effective suffix size, lookup-table bytes, and whether huge-page advice was accepted. The lookup budget is additional to the bitmap budget. `--decode-tail` sets a maximum (0..4), not a guarantee that this many rows will fit.

### Direct comparison: GCC native build

Same Intel Core i7-13700K/Linux machine, one worker, same full bitmap and raw P catalog output. Both builds use GCC 13.3, `-O3 -DNDEBUG -march=native` and LTO; reference is C++17 with `-pthread`, ours is C++20. These are five-repeat medians with alternating order, including process startup, catalog output and coverage checking; comparison time is excluded. The reference source is the same pinned Forward V1 listed above.

| Board | chomp-fast | This solver | Reference / ours | Reference peak RSS | Our peak RSS |
|---|---:|---:|---:|---:|---:|
| 8x32 | 0.348 s | 0.194 s | 1.79x | 12.8 MiB | 13.1 MiB |
| 10x32 | 8.418 s | 4.784 s | 1.76x | 178.9 MiB | 179.2 MiB |
| 12x24 | 7.749 s | 4.612 s | 1.68x | 152.6 MiB | 153.0 MiB |

Every catalog in every repetition matched byte-for-byte. [Raw samples and hashes](benchmarks/chomp-fast-comparison-cached-native.json). The reference receives no source modifications; Linux huge-page advice is an explicit optimization in our implementation. Both use the same logical bitmap size. These measurements show a speed advantage, not a memory saving over chomp-fast.

```bash
cmake -S . -B build/native -DCMAKE_BUILD_TYPE=Release \
  -DCHOMP_NATIVE=ON -DCMAKE_INTERPROCEDURAL_OPTIMIZATION=ON
cmake --build build/native -j
```

For the matching reference build, use `g++ -O3 -DNDEBUG -march=native -flto -pthread -std=c++17 reference.cpp -o reference`, then use the comparison script below with `--solver ./build/native/chomp_forward`. Native binaries target the build machine and are not the portable default.

### Compiler cross-check

Clang 18.1.3 was also tested with `-O3 -DNDEBUG -march=native`, without LTO for either solver. Three-repeat medians, otherwise the same catalog and one-worker protocol:

| Board | chomp-fast | This solver | Reference / ours |
|---|---:|---:|---:|
|8x32|0.376 s|0.274 s|1.37x|
|10x32|9.504 s|6.721 s|1.41x|
|12x24|8.616 s|6.228 s|1.38x|


[Raw Clang samples](benchmarks/chomp-fast-comparison-cached-clang.json). GCC was faster for both implementations on this machine. Compiler, CPU and workload matter; these results do not establish a universal ordering across systems.

All decoder sizes 0..4, prefix reuse on/off, and a zero lookup-table budget are checked against the independent small-board solver and exact catalog output. The wider-board independent tests and sanitizer checks are retained.

Performance-reporting policy: always include chomp-fast results and the matching workload, workers, output, compiler and timing scope. If a configuration has not been measured, say so instead of extrapolating. **No 10x42 or parallel/segmented performance claim is made here.** The current engine remains a single-worker full-bitmap engine; bounded-memory segmentation and dependency-safe replay parallelism are separate future work.

## Initial direct comparison with chomp-fast

After implementing bulk range marking and catalog export, both solvers were run on the **same machine**, one worker each, with **the same full-bitmap size** and the **same raw P catalog output**. Source reference: Forward V1 at the pinned commit above. GCC 13.3 was used for both (`-O3 -DNDEBUG`, no `-march=native`; reference C++17 with `-pthread`, this solver C++20). Hardware: Intel Core i7-13700K, Linux x86-64.

Five repetitions per board, alternating which solver runs first. Values below are median process-launch-through-exit times, including catalog output and coverage checks; catalog verification is excluded. **Every byte of every catalog was compared**, not just P counts or opening moves.

| Board | chomp-fast Forward V1 | This solver | Reference time / our time | Nonempty P positions |
|---|---:|---:|---:|---:|
| 8x32 | 0.346 s | 0.243 s | 1.42x | 812,330 |
| 10x32 | 8.441 s | 5.737 s | 1.47x | 12,079,512 |
| 12x24 | 7.721 s | 5.251 s | 1.47x | 9,478,387 |

Median peak RSS was essentially equal: approximately 12.6/12.9 MiB (reference/ours) at 8x32, 178.7/178.9 MiB at 10x32, and 152.6/152.6 MiB at 12x24. **This does not establish a memory advantage over chomp-fast.** The one-bit memory reduction is relative to the retained two-bit recursive baseline; chomp-fast also uses one-bit marking.

[Raw samples, source/binary hashes, catalog hashes and machine information](benchmarks/chomp-fast-comparison.json). These results support a speed advantage on these three single-worker, full-bitmap cases. They do not establish superiority for all boards, under constrained RAM, against the reference's parallel segmented mode, or at 10x42. No 10x42 run was restarted. The reference's segmentation trades extra replay work and retained P-source memory for a smaller bitmap; our current full-bitmap engine cannot replace that capability.

The matching catalogs validate the two implementations against each other; small-board independent exhaustive tests provide a separate check. The benchmark has not isolated which implementation choices account for the speed difference, so no per-optimization causal speedup is claimed.

Reproduce after building this repository:

```bash
# Fetch only the pinned reference source into a temporary directory.
bench_dir=$(mktemp -d)
curl -fsSL https://raw.githubusercontent.com/georgeyanceyjr-hash/chomp-fast/5441d3ca283c250b4334b74b203be42690ac7892/forward_sieve_v1.cpp -o "$bench_dir/reference.cpp"
g++ -O3 -DNDEBUG -pthread -std=c++17 "$bench_dir/reference.cpp" -o "$bench_dir/reference"
python3 scripts/compare_forward.py \
  --reference "$bench_dir/reference" --reference-source "$bench_dir/reference.cpp" \
  --solver ./build/chomp_forward --board 8x32 --board 10x32 --board 12x24 \
  --repeats 5 --report "$bench_dir/comparison.json"
```

The script verifies the reference source SHA-256, alternates execution order, uses fresh temporary catalog files, checks full equality, and records wall time and GNU `/usr/bin/time` peak RSS. It needs Python 3 and GNU `time`; published reference binaries are not vendored. For performance work, the next candidates are profiling/ablation of decoding and marking, bounded-memory segmentation, and dependency-safe parallel replay, with correctness and matched-workload measurements retained.

## Theorem-based pruning and completion research

[Proofs and cited mathematical reductions](docs/completion-theorem.md) distinguish mathematical justification, finite testing and prior literature. Completion existence/uniqueness and the area bound have earlier general antecedents in Huddleston--Shurman's *Transfinite Chomp* (2002), Theorem 5.1 and Corollary 5.2; the three-row recurrence is in Brouwer et al. (2005). **This is not a claimed discovery of a new mathematical theorem.**

The following proven rules are now used:

- A P position of area A, width w and height h must satisfy `A >= 2*max(w,h)-1`. Violations return N immediately in recursive search; passing the test does not imply P.
- For an actual position `(p,2^a,1^b)`, P is equivalent to `p=C(a,b)`, where C is `b+floor(3*(a+1)/2)` for even b and `b+1+min(floor(a/2),floor((b-1)/2))` for odd b. The proof reduces completion to the published finite two-wide Grundy formula. The recursive solver recognizes this infinite family arithmetically.
- Nontrivial rectangular openings cannot win on the first row or first column. Winning bites form an antichain, so after finding a winning bite, later rows only need smaller columns. These rules prune `solve` and `opening_moves`; for 8x32 the checked opening candidates drop from the unpruned 255 to 56, with the same complete answers. This is an opening-query reduction, not a claimed reduction of bulk P enumeration time.

### Optional projected sieve

For every tail T, define `S(p,T)=(p,min(p,t1),...)`. There is a unique positive completion F(T). If clipping T to maximum s-1 gives completion below s, that value is inherited. The projected engine processes tails first, stops a top-length family after its P completion, and **omits inverse first-row propagation**. The proof also covers clipping/absorption and W+1 saturation; fixing an unclipped tail need not admit any P completion.

```bash
./build/chomp_forward --board 8 32 --projected
./build/chomp_forward --board 10 32 --projected --completion-mib 512
```

This is a research mode, **off by default**. Its separate completion table is a byte per tail, with a default 256 MiB limit controlled by `--completion-mib`. The number of entries is `C(W+H-1,H-1)` rather than `C(W+H,H)` full diagrams, but it still retains the full N bitmap. Canonical catalog export additionally buffers keys by top length. Those costs make it use more RAM than the default despite the smaller completion domain. Completed projected queries read the completion table, because its bitmap intentionally omits first-row wins.

### Matched comparison of the three modes

Same i7-13700K/Linux, one worker, GCC 13.3, `-O3 -DNDEBUG -march=native` and LTO, identical full bitmap and canonical P catalog output. Three-repeat medians, execution order rotated, process startup/output included and byte-for-byte validation excluded. Reference remains pinned Forward V1; default and research modes share the same binary.

| Board | chomp-fast | Default sieve | Projected research |
|---|---:|---:|---:|
|8x32|0.342 s|0.199 s|0.254 s|
|10x32|8.402 s|4.874 s|6.189 s|
|12x24|7.740 s|4.604 s|6.117 s|

Median peak resident memory:

| Board | chomp-fast | Default sieve | Projected research |
|---|---:|---:|---:|
|8x32|12.6 MiB|13.1 MiB|34.2 MiB|
|10x32|178.9 MiB|179.2 MiB|621.8 MiB|
|12x24|152.6 MiB|153.0 MiB|632.7 MiB|

Every complete catalog matched for all three modes and all repetitions. [Raw samples and hashes](benchmarks/chomp-theorem-comparison.json). Projected mode is currently slower and uses more memory than the default, so it does not replace it. A direct backward-mex prototype was also slower and was not retained. A smaller mathematical parameter domain alone does not establish a faster search.

Reproduce with the native builds described above:

```bash
python3 scripts/compare_theorem.py --reference /path/to/reference   --reference-source /path/to/reference.cpp --solver ./build/native/chomp_forward   --board 8x32 --board 10x32 --board 12x24 --repeats 3   --build-description 'GCC 13.3 native + LTO; reference C++17 pthread, local C++20'   --report comparison.json
```

Tests independently check every clipped completion family through 6x7, 7x8 and 3x42, exact default/projected catalog equality, completion bounds, the two-wide formula by independent mex through size parameter 128, memory-budget rejection, and pruned versus unpruned opening lists. All 256 rectangle answers through 8x32 also match the earlier unpruned implementation. Sanitizer checks passed.

A plausible stronger bound was **rejected**, not implemented: `width <= 2*second_row+height-2` fails at the proved P position `(9,2,2,2,2,2)`. The proof document records that counterexample and the limits of the conclusions. No global new-theorem priority or new 10x42 run is claimed.

## Additional hardware review

[Low-level review and rejected micro-optimizations](docs/lowlevel-review.md) record the sub-agent findings and matched screens. [GPU offload assessment (Japanese)](docs/gpu-review.ja.md) describes an RTX 4070/CUDA environment and a possible CPU-discovery/GPU-future-marking pipeline. No GPU implementation or GPU speedup has been measured.

## Retained recursive solver

`chomp_enum` uses memoized win/loss search, transpose normalization and Ferrers ranks. Compile-time limits default to 10x42. Change them with `CHOMP_N_GRID_SIZE` and `CHOMP_M_GRID_SIZE`.

```bash
./build/chomp_enum --yes --board 8 32 --no-cache
./build/chomp_enum --yes --board 8 32 --cache-mib 64
```

Without `--no-cache`, dense mode loads and saves `memo_NxM.bin` in the working directory. Its table/file needs `ceil(C(N+M,N)/4)` bytes; the default 10x42 table is 3,955,006,055 bytes. Atomic replacement additionally needs space for a temporary copy. Do not run concurrent writers to the same file.

`--cache-mib` selects an exact-key bounded replacement cache and disables disk persistence. Evicted positions are recomputed, so results remain exact, but small budgets can cause severe slowdowns. Budgets limit table size, not total process memory.

## Origins and license

- Original code, history and MIT license: [Kitatai/chomp-memoized-search](https://github.com/Kitatai/chomp-memoized-search).
- Forward-sieve algorithm and concrete design reference (detailed above): [georgeyanceyjr-hash/chomp-fast](https://github.com/georgeyanceyjr-hash/chomp-fast).
- The original recursive board representation, ranking and test infrastructure remain alongside the new forward implementation. The forward engine is newly implemented; it does not use the recursive memo table or board class.

See [LICENSE](LICENSE).

## Further proved completion refinements

The research branch documents a [complete classification of equality in the known size bound](docs/research-boundary.md), a [period-four explicit completion formula for tails `(3,3,1^c)`](docs/research-period.md), and a [bounded-deletion necessary condition near that bound](docs/research-deletion.md). The first two are used by the retained recursive solver; the deletion condition is proved but not implemented. The default forward sweep is unchanged.

These use the completion framework and Size Lemma of [Huddleston–Shurman (2002)](https://library.slmath.org/books/Book42/files/huddleston.pdf), including its published two-column formula. [Sun (2002)](https://ftp.gwdg.de/pub/misc/EMIS/journals/INTEGERS/papers/cg1/cg1.pdf) supplies related explicit families. We have not located the exact equality classification or period-four formula in these sources, but do not claim mathematical priority. Finite checks are evidence separate from the inductive proofs. No new speed improvement is claimed without a matched chomp-fast measurement.

[研究結果の日本語説明](docs/research-summary.ja.md)。

## General fixed-core periodic certificates (research)

[The finite-state proof](docs/core-periodicity.md) specializes [Byrnes' Poset Game Periodicity (2003)](https://math.colgate.edu/~integers/dg3/dg3.pdf) to clipped completion: for **any** fixed core A, `F(A,1^(c+q))=F(A,1^c)+q` eventually. The prototype `python3 scripts/certify_core_period.py --core 4,4 --ones 1000000000000` certifies a period by comparing the full joint state of all subcores, rather than guessing from output repetitions. This is prior general periodicity, with our explicit implementation-oriented reduction and certificate prototype; no mathematical priority or speedup is claimed. The default engine is unchanged.

A separate [global interior-deficit bound](docs/interior-deficit-conjecture.md) is **unproved** and is not used for classification or pruning.

[任意固定形の周期認定：日本語説明](docs/core-periodicity.ja.md)。

## Grouped core-family engine: measured research result

`chomp_core` implements contiguous family processing and startup-verified periodic suffix lookup without the full N bitmap. It is **slower and uses more memory on the measured wide-board catalog tasks**, so it is not enabled in the default engine. [Design, matched chomp-fast comparison and rejection rationale](docs/core-family-engine.md) / [日本語](docs/core-family-engine.ja.md).

```bash
./build/native/chomp_core --board 32 4 --completion-mib 1
./build/native/chomp_core --board 32 4 --completion-mib 1 --no-periods
```

## Broad rectangle survey

A bounded one-hour survey uses the default forward engine, records complete winning-opening lists, and marks unavailable sizes gray. [Expanded plot](images/chomp_winning_moves_wide.png) · [Japanese run notes and live-output paths](docs/rectangle-survey.ja.md) · [Recorded results](results/rectangles-20261203/results.json). Artifacts are synchronized as completed survey results are added and exported again at completion. The original20x20 figure is preserved.

10x42 openings `(4,35), (6,29), (7,25)` were independently confirmed against the complete pinned chomp-fast P catalog. This correctness check used its segmented mode and is not a matched10x42 performance claim. The separate serial10x32 full-catalog benchmark measured8.4546s for chomp-fast and3.5328s for our default (three-repeat medians, one worker, GCC13.3 native/LTO).

The survey is supervised by the enabled user service `chomp-survey-autopilot.service`, independently of model responses. Gray cells show current priorities `P1`–`P9`; `*` marks an active target. These overlays never count as solved results. The service also synchronizes published figures as priorities/results change. [Operation and stopping instructions](docs/rectangle-survey.ja.md).

[Four-row proof research](docs/four-row-proof-progress.ja.md): an exact finite check through n=1000, a proved common-child reply bound, and explicit counterexamples to overstrong proof generalizations. Unbounded four-row opening uniqueness remains unproved here.

Research: [Durfee-bounded closed subspaces (Japanese)](docs/durfee-pruning.ja.md) gives a proof and experimental exact oracle for varied intermediate positions; it is not enabled in the default solver and does not solve the full 20×21 board.

The recursive solver optionally accepts `--durfee D` to construct an exact closed-subspace table before search (disabled by default). [Construction-inclusive measurements and chomp-fast comparison](docs/durfee-integration-benchmark.ja.md) show mixed results: a modest gain on 13×14 and regressions on smaller cases; table memory is additional to `--cache-mib`.

Research extension: [Rectangular closed subspaces](docs/durfee-rectangle-extension.ja.md) generalize the square bound and support combining different shape families. [Larger-board measurements](docs/durfee-large-benchmark.ja.md) did not confirm a D4 gain with 1 GiB cache, so automatic adoption was deferred; `--durfee D` remains optional.
