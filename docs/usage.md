# Building, engine selection and verification

[Results](../README.md) · [日本語](usage.ja.md)

## Build and run

Requires CMake 3.15+, a C++20 compiler supporting `unsigned __int128` (GCC or Clang), and Linux/POSIX facilities for the disk-backed experiments. Python 3 is used for research checks and experiment tools; plotting also requires Matplotlib.

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j2
./build/chomp_forward --board 8 32
./build/chomp_forward --max 8 32
ctest --test-dir build --output-on-failure
```

Coordinates are zero-based `(row, column)`; `(0,0)` is poison. Catalog-free forward solving accepts height in 1..63 and width in 1..10000 when the rank count fits 64-bit arithmetic and the allocation budget. P catalogs require height + width ≤ 63. Segmented solving also accepts wider boards when the full rank fits uint64; internal scratch records use lossless rank deltas. [Proof and checks](wide-rank-forward.md). These limits do not imply a practical running time.

## Engines

| Target | Purpose | Status |
|---|---|---|
| `chomp_forward` | Deferred streaming, shared completion/work arena | Default CLI engine, one worker |
| `chomp_segmented` | Fixed completion checkpoint and disk-backed replay | Exact experimental engine for lower peak memory |
| `chomp_enum` | Memoized recursive search | Retained for research and independent checking |
| `chomp_parallel_research` | Parallel replay with atomic OR | Tested; not adopted because overall gains were insufficient |
| `chomp_core` | Grouped completion families | Research; not the default |
| `chomp_four_research`, `chomp_durfee_research`, `chomp_rectangle_research` | Specialized exact oracles | Research tools |

`chomp_forward --help` lists options. Its `--bitmap-mib` limits the work view, **not total process memory**; completion storage and other allocations must also be budgeted. `--retain-positions` retains arbitrary-position queries. `--catalog NEW_FILE` writes all nonempty P positions in rank order as little-endian 64-bit boundary keys.

```sh
# Small example of the disk-backed experimental engine.
./build/chomp_segmented --max 8 9 --checkpoint 7 --memory-bytes 1073741824
```

Temporary replay files are bounded to 32 GiB and removed on exit. Neither engine supports resuming an interrupted solve; the completion checkpoint is an in-memory algorithmic structure. Partial output is not a finished result.

## Verification

Tests check complete P catalogs, every subrectangle opening, independent exhaustive outcomes, representation boundaries and failure paths. Parallel research additionally has ASan/UBSan and ThreadSanitizer checks. [Correctness proof and resource limits](../docs/checkpoint-segmentation.ja.md).

Dedicated technical benchmark reports retain pinned chomp-fast comparisons with board, workers, output scope, compiler settings and repetitions. Measured RSS, array-capacity estimates and different output scopes are distinguished. See the [measurement index](../docs/README.md#measurements-and-hardware), not historical tables as claims about today's default.

## Repository map

| Path | Contents |
|---|---|
| `src/`, `include/` | Reusable solver implementations and interfaces |
| `tests/` | Independent exhaustive verification |
| [experiments/](../experiments/README.md) | Experimental CLIs, oracles, checks and benchmarks |
| [scripts/](../scripts/README.md) | Survey supervision, exports and reproducibility tools |
| [docs/](../docs/README.md) | Correctness proofs, research status and measurements |
| [results/](../results/README.md) | Recorded research evidence and published atlas |
| [ops/](../ops/README.md) | Survey service operation |
| `runs/`, `build/` | Ignored local runtime files and build products |

[One-hour wide-rectangle survey and live diagnostics](wide-hour-survey.md).
