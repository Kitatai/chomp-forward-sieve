# Preliminary results: conditions and validation (2026-12-05)

The public [English README](../README.md) / [日本語README](../README.ja.md) reports the current computational findings. This note records the technical scope. No mathematical novelty or exhaustive classification is claimed.

## Snapshot and figure

[Snapshot records](../results/preliminary-20261205/results.json) and [measurement metadata](../results/preliminary-20261205/report.json) are fixed for this preliminary release. The report JSON includes the SHA-256 of the source records. The Porcelain figure displays height and width 1..60, with all missing records uniformly gray. Transposed records are included explicitly; unseen square boards are not filled by inference. Priority overlays describe the saved queue, not solved cells.

The ASCII names such as 6x13 and 10x42 in the READMEs are aliases of 6×13 and 10×42, provided alongside the full coordinates for text search. Move coordinates are zero-based (row,column), with (0,0) poisoned. A transposed board exchanges the coordinates. The complete recorded lists are compared across both orientations before generating the tables. Contradictions, duplicate records, duplicate or illegal moves stop generation.

## Large-board measurements

GCC13.3, Release -O3 -DNDEBUG -march=native, LTO, C++20; one worker and one run per listed board. The 20×21 run uses deferred streaming; 19×22, 20×22 and 21×22 use the fixed-checkpoint segmented engine with C=20. Each run outputs winning-opening lists for every subrectangle inside its bounds. No full P catalog is saved for these large runs.

Reported time is elapsed wall clock from solver launch to exit, including the process wrapper; it is not CPU time. Reported memory is the measured maximum RSS, converted from KiB to decimal GB (1 GB = 10^9 B). The exact values and solver binary hashes are in report.json. An OS memory limit of 45,000,000,000 B applies to the complete supervised job; the planner reserves extra headroom.

The 19×22 run was SIGSTOP-paused for isolated parallel-replay measurements, then resumed without restarting the numerical computation. Its 00:57:08 includes that pause. Do not treat it as an uninterrupted timing measurement or estimate active computation time by subtracting an imprecise pause interval. The 20×22 and 21×22 times do not include that pause.

## Correctness evidence and limits

Large runs ended successfully, passed their full-domain classification counts, and produced every required subrectangle opening list. Before import, all overlaps with existing records were checked and inconsistencies would reject the result. These large runs were not independently byte-checked against a separately generated complete P catalog.

The algorithmic justification and finite implementation checks are separate. See [checkpoint segmentation proof](checkpoint-segmentation.ja.md), [completion theory and prior literature](completion-theorem.md), and [order-aware absorption](absorption-mask.md). Small-board verification includes independent exhaustive outcomes, complete P-catalog equality, all subrectangle openings, representation boundaries, and error injection, with native and ASan/UBSan checks. Parallel research is isolated and is not the deployed engine.

The 10×42 opening list (4,35), (6,29), (7,25) was checked against the pinned chomp-fast P catalog in the earlier [survey record](rectangle-survey.ja.md). Its appearance here is a recorded result and validation, not a claim that this project first discovered it. The [source attribution](attribution.md) gives the exact reference commit and maps the borrowed algorithm and concrete designs.

This is a personal research project. Tests and successful runs do not exclude implementation, mathematical or reporting mistakes. Unfinished boards are not claimed solved, and no general uniqueness theorem for arbitrary rectangles is asserted.

## Reproduction and updates

Build and usage are described [here](usage.md). To regenerate the frozen report figure and README result blocks from the repository root:

```sh
python3 scripts/render_square_preview.py --snapshot-dir results/preliminary-20261205 --size 60 --layouts full
python3 scripts/update_readme_results.py --report-dir results/preliminary-20261205
python3 scripts/update_readme_results.py --report-dir results/preliminary-20261205 --check
```

Future reports should use a newly captured completed-results snapshot, rather than silently changing the evidence behind this release. The background survey continues independently; [operations](operations.ja.md) identifies live files and services.
