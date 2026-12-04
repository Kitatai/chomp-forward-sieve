[日本語](README.ja.md)

# Chomp Forward Sieve

An exact C++20 Chomp solver derived from [Kitatai/chomp-memoized-search](https://github.com/Kitatai/chomp-memoized-search), with its Git history retained. The forward sieve directly draws on George Yancey's [chomp-fast](https://github.com/georgeyanceyjr-hash/chomp-fast) documentation and source. [Detailed attribution](docs/attribution.md).

This is a personal project. Although the implementation and research results are checked, the code, mathematical arguments, documentation, and reported results may contain errors, and their accuracy is not guaranteed. Please report any errors you find.

## Build and run

Requires CMake 3.15+, a C++20 compiler supporting `unsigned __int128` (GCC or Clang), and Linux/POSIX facilities for the disk-backed experiments. Python 3 is used for research checks and experiment tools; plotting also requires Matplotlib.

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j2
./build/chomp_forward --board 8 32
./build/chomp_forward --max 8 32
ctest --test-dir build --output-on-failure
```

Coordinates are zero-based `(row, column)`; `(0,0)` is poison. Runtime bounds must be positive with height + width ≤ 63. Encoding limits do not imply a practical running time.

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

Tests check complete P catalogs, every subrectangle opening, independent exhaustive outcomes, representation boundaries and failure paths. Parallel research additionally has ASan/UBSan and ThreadSanitizer checks. [Correctness proof and resource limits](docs/checkpoint-segmentation.ja.md).

Every performance claim must include a pinned chomp-fast comparison with board, workers, output scope, compiler settings and repetitions. Measured RSS, array-capacity estimates and different output scopes are distinguished. See the [measurement index](docs/README.md#measurements-and-hardware), not historical tables as claims about today's default.

## Survey and results

The current configured sequence prioritizes 19×22 → 20×22 → 21×22, then unsolved memory-feasible candidates. It uses one core, a 45 GB OS memory cap and no time limit. Only successfully completed, overlap-checked results update the atlas; unfinished cells remain gray. Consult live status for the current target rather than this static description.

[Atlas image](images/chomp_winning_moves_wide.png) · [Published results](results/rectangles-20261203/results.json) · [Operations and stopping](docs/operations.ja.md).

## Repository map

| Path | Contents |
|---|---|
| `src/`, `include/` | Reusable solver implementations and interfaces |
| `tests/` | Independent exhaustive verification |
| [experiments/](experiments/README.md) | Experimental CLIs, oracles, checks and benchmarks |
| [scripts/](scripts/README.md) | Survey supervision, exports and reproducibility tools |
| [design/](design/README.md) | Separate fixed-snapshot presentation studies |
| [docs/](docs/README.md) | Design proofs, research status and measurements |
| [results/](results/README.md) | Recorded research evidence and published atlas |
| [benchmarks/](benchmarks/README.md) | Earlier pinned benchmark and certificate records |
| [ops/](ops/README.md) | Service documentation and legacy unit template |
| `runs/`, `build/` | Ignored local runtime files and build products |

## Origins and license

The [attribution map](docs/attribution.md) links the exact reference commit and explains which algorithms and concrete designs come from chomp-fast. Completion theory has prior mathematical literature; proved reductions, finite checks and unproved conjectures are labeled separately. See [LICENSE](LICENSE).

The former long README, including historical performance tables and reproduction commands, is preserved in [the history snapshot](docs/history/README-20261205.md).

## Historical section links

<a id="parallel-replay-evaluation-not-adopted"></a>
[Parallel replay evaluation: not adopted](docs/history/README-20261205.md#parallel-replay-evaluation-not-adopted)

<a id="experimental-fixed-checkpoint-segmentation"></a>
[Experimental fixed-checkpoint segmentation](docs/history/README-20261205.md#experimental-fixed-checkpoint-segmentation)

<a id="block-streaming-absorption-earlier-measurements"></a>
[Block-streaming absorption: earlier measurements](docs/history/README-20261205.md#block-streaming-absorption-earlier-measurements)

<a id="retained-absorption-mode-previous-cli-default"></a>
[Retained absorption mode (previous CLI default)](docs/history/README-20261205.md#retained-absorption-mode-previous-cli-default)

<a id="what-comes-from-chomp-fast"></a>
[What comes from chomp-fast](docs/history/README-20261205.md#what-comes-from-chomp-fast)

<a id="further-lessons-not-yet-implemented"></a>
[Further lessons not yet implemented](docs/history/README-20261205.md#further-lessons-not-yet-implemented)

<a id="why-one-bit-is-enough"></a>
[Why one bit is enough](docs/history/README-20261205.md#why-one-bit-is-enough)

<a id="verification-and-measurements"></a>
[Verification and measurements](docs/history/README-20261205.md#verification-and-measurements)

<a id="earlier-cached-decoding-baseline"></a>
[Earlier cached-decoding baseline](docs/history/README-20261205.md#earlier-cached-decoding-baseline)

<a id="direct-comparison-gcc-native-build"></a>
[Direct comparison: GCC native build](docs/history/README-20261205.md#direct-comparison-gcc-native-build)

<a id="compiler-cross-check"></a>
[Compiler cross-check](docs/history/README-20261205.md#compiler-cross-check)

<a id="initial-direct-comparison-with-chomp-fast"></a>
[Initial direct comparison with chomp-fast](docs/history/README-20261205.md#initial-direct-comparison-with-chomp-fast)

<a id="theorem-based-pruning-and-completion-research"></a>
[Theorem-based pruning and completion research](docs/history/README-20261205.md#theorem-based-pruning-and-completion-research)

<a id="optional-projected-sieve"></a>
[Optional projected sieve](docs/history/README-20261205.md#optional-projected-sieve)

<a id="matched-comparison-of-the-three-modes"></a>
[Matched comparison of the three modes](docs/history/README-20261205.md#matched-comparison-of-the-three-modes)

<a id="additional-hardware-review"></a>
[Additional hardware review](docs/history/README-20261205.md#additional-hardware-review)

<a id="retained-recursive-solver"></a>
[Retained recursive solver](docs/history/README-20261205.md#retained-recursive-solver)

<a id="further-proved-completion-refinements"></a>
[Further proved completion refinements](docs/history/README-20261205.md#further-proved-completion-refinements)

<a id="general-fixed-core-periodic-certificates-research"></a>
[General fixed-core periodic certificates (research)](docs/history/README-20261205.md#general-fixed-core-periodic-certificates-research)

<a id="grouped-core-family-engine-measured-research-result"></a>
[Grouped core-family engine: measured research result](docs/history/README-20261205.md#grouped-core-family-engine-measured-research-result)

<a id="broad-rectangle-survey"></a>
[Broad rectangle survey](docs/history/README-20261205.md#broad-rectangle-survey)

<a id="latest-default-one-bit-absorption"></a>
[Earlier one-bit absorption section](docs/history/README-20261205.md#retained-absorption-mode-previous-cli-default)
