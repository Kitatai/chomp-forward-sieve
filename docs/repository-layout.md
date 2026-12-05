# Repository layout and naming

| Path | Purpose |
|---|---|
| `src/`, `include/` | Solver implementations and shared code |
| `tests/` | Native correctness tests |
| `experiments/` | Research harnesses and independent verification |
| `scripts/` | Survey control, plotting, export and publication tools |
| `results/atlas/` | Reviewed publication snapshot used by both READMEs |
| `results/research/` | Measurement and verification records, named by method and configuration |
| `design/atlas/` | Fixed-input palette and layout studies |
| `docs/` | Usage, correctness arguments, research notes and operations |
| `benchmarks/` | Earlier benchmark evidence |
| `ops/` | Service templates |
| `images/` | Original and live exported figures |
| `runs/`, `build/` | Ignored local runtime state, binaries and builds |

Use stable names describing purpose. Record observation dates and provenance in metadata; use Git for revision history rather than copying READMEs or adding work dates to directory names. Keep distinct configurations in filenames when their measurements are different evidence. Raw measurement records retain their original timestamps, paths and hashes.

## Running-service exception

The currently running service still refers to `runs/unlimited-sequence-20261204/`, `runs/rectangles-20261203/`, frozen binaries in `runs/19x22-20261204/` and `runs/20x21-20261204/`, and the live export `results/rectangles-20261203/`. These paths remain untouched while the service runs. This exception protects ongoing work; it is not the naming scheme for new publications.

After an explicit stop and before a future restart, migrate the live campaign/export to `runs/survey/`, `runs/sequence/` and `results/survey/`, updating service arguments and controller-state paths together. Do not rename live directories, overwrite frozen binaries, or launch a second controller during cleanup. Follow [operations](operations.ja.md).

## Publication

```sh
python3 scripts/render_square_preview.py --snapshot-dir results/atlas --size 60 --layouts full
python3 scripts/update_readme_results.py --report-dir results/atlas
python3 scripts/update_readme_results.py --report-dir results/atlas --check
```

The renderer reads public records directly from `results/atlas/results.json`; redundant copies of records and unused queue snapshots are not needed. Design studies retain their own fixed inputs because their figures represent a different observation snapshot.
