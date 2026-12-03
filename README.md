[日本語](README.ja.md)

# Chomp Forward Sieve

An experimental C++20 solver that classifies rectangular Chomp positions with a forward sieve. Derived from [Kitatai/chomp-memoized-search](https://github.com/Kitatai/chomp-memoized-search), with its Git history preserved. The improved recursive solver remains available for comparison and verification.

The forward engine is a reimplementation informed directly by the documentation **and source** of [George Yancey's chomp-fast](https://github.com/georgeyanceyjr-hash/chomp-fast). Its algorithm and several concrete design choices come from that work; see the detailed attribution below.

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
| Increasing-rank P discovery followed by forward N marking; cursor distinguishes unknown from P | `Sieve::run` | `ForwardSieve::run`; same algorithmic invariant |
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

Every legal move decreases rank. Scan nonempty positions in increasing rank. An unmarked position is losing (P): all earlier P positions have already marked every position that can reach them. Generate every larger position that can reach this new P position and mark it winning (N).

A zero bit ahead of the scan cursor is unclassified; a zero bit already visited is P. Thus the bitmap plus cursor distinguish three states, using one bit per position. The empty board is excluded. Predecessors are generated by extending a constant-length plateau of the P row profile while preserving row order.

The bitmap takes `8 * ceil(C(H+W,H)/64)` bytes, plus small row/binomial tables. It is not compatible with the recursive solver's memo files.

## Verification and measurements

Tests compare all diagrams through 6x7 against both the recursive solver and an independent exhaustive row-model solver. Every diagram through 7x8 and 3x42 is also checked independently. Tests cover opening moves, transposition, legacy ranks, hash collisions, bounded-cache eviction, persistence, truncated files, and thin boards. AddressSanitizer and UndefinedBehaviorSanitizer checks passed; LeakSanitizer was disabled because it is unsupported in the execution environment.

Performance results are reported with a chomp-fast baseline below. The recursive solver is retained as a correctness oracle and for comparisons with the original approach.

## Cached decoding and current performance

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
