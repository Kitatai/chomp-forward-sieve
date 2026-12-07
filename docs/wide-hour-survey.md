# One-hour surveys of wide rectangles

The active `wide-hour` profile extends heights 4..10 beyond the original 60-column view. Height 11 is excluded because 11×60 is already complete. Initial targets are 4×3000, 5×750, 6×300, 7×165, 8×109, 9×80 and 10×63. Each successful run returns all subrectangle opening lists and their transposes. These are conservative first targets, not proved maximum widths.

Each job has a 3,600-second limit; the queue uses a 40 GiB planning budget, 45 GB OS memory cap, one CPU and Nice 19. A timed-out job contributes no final numerical results and the queue proceeds to the next height. Errors and conflicting old results stop the queue. The previous atlas profile stays stopped until explicitly selected.

```sh
python3 scripts/manage_survey.py start --profile wide-hour
python3 scripts/manage_survey.py status
python3 scripts/manage_survey.py stop
```

The live `runs/sequence/status.json` identifies the active attempt. Its `status.json` reports `progress` and `multiple_opening_boards`. Raw output is `runs/survey/<HxW>.stdout`. `Progress: top=p/W classified=a/b` reports fully completed width slices and classified state counts. `Multiple-openings:` records the complete winning-move list for a rectangle in a finished width slice. These diagnostic messages are separate from final `n=..., m=...` output; they are not admitted as completed survey results. Absence of a diagnostic event says nothing about widths still in progress. A width slice that is underway may take time without a new message.

The public atlas remains the adopted 60×60 view. Validated wider numerical records and resource metadata are retained in the same results/report JSON files, including transposes. The export checks transpose agreement beyond width 60 as well. Expanding the public view is a separate presentation change.

## Exactness and representation

Catalog-free normal forward solving now permits heights 1..63 and widths 1..10000, subject to a checked full rank below UINT64_MAX−63 and allocation limits. Binomial counting checks that threshold at every step before a rejected large input could overflow uint128. All subsequent rank terms are bounded by the accepted full count. The upper width is an explicit supported dimension bound, not a claim that every such board is feasible.

The packed decoder stores each row length in eight bits. At widths above 255 it is disabled, and the existing exact integer unranking path restores every row. Projected byte-valued completions reject widths above 255. External boundary-word catalogs still require H+W<=63. Segmented and parallel research binaries retain their separate dimension limits. No game theorem, approximation, fingerprint or pruning assumption is added.

Native verification includes every two-row shape through width 260 against an independent all-legal-move recurrence, eager/deferred streaming opening lists, byte-boundary handling and rejection of an overflowing 63×10000 request. Existing native CTests, pipeline regressions and ASan/UBSan pass. A temporary 4×300 campaign also completed and matched all recorded overlaps. A 6×13 diagnostic event matched its final two winning moves.

## Screening and attribution

[Screening measurements](../results/research/wide-hour-screening.json) estimate the targets. Width extensions use a temporary build with byte decoding disabled; these are short single samples, not final one-hour experiments. State-count extrapolation may change with memory locality, P density and wider propagation. The later 8×65 and 11×34 samples overlap briefly, so neither is an isolated comparative benchmark.

The algorithm and inverse range marking credit George Yancey's chomp-fast Forward V1, pinned to commit `5441d3ca283c250b4334b74b203be42690ac7892`. Its unmodified H+W<=63 format rejects the wide screening boards, so there is no same-board timing or memory comparison. The existing [supported-board comparison](wide-rank-forward.md) separately records both engines and matching complete catalogs. No speed gain over chomp-fast is claimed by this extension.

For the requested five-row-only experiment, use `python3 scripts/manage_survey.py start --profile five-hour`. This runs 5×750 with the same 3,600-second limit and stops without starting other heights.

The `six-hour` profile runs only 6×256, with a 3,600-second limit, then stops. Interrupted five-row evidence is preserved locally in `runs/archives/5x750-timeout/`; it is diagnostic evidence, not a completed result or restart checkpoint.

The `seven-hour` profile runs only 7×165, with a 3,600-second limit, then stops.

## Completed six-row extension

6×256 completed in 941.09 seconds with measured maximum RSS 2,328,672 KiB (2.38 GB), one worker, GCC13.3 native Release/LTO, all subrectangle opening lists and no P catalog. The unique opening is (2,107), zero-based. Within the entire six-row range through width 256, the only multiple-opening rectangles are 6×13 with (3,11), (4,8), and 6×93 with (1,51), (2,38). All overlapping recorded opening lists matched. The run also supplies exact subrectangle results through 5×256. Full numerical records and measured provenance are in the atlas results/report JSON; raw evidence is locally archived at `runs/archives/6x256-complete/`.

The pinned unmodified chomp-fast reference cannot represent 6×256 because H+W exceeds 63. No matched same-board timing comparison is available; the measured extension is not a claim of comparative speed.

## Completed seven-row extension

7×165 completed in 2055.35 seconds with measured peak RSS 7,489,356 KiB (7.67 GB), using the same one-worker native Release/LTO forward build and all subrectangle opening-list output. All recorded overlaps matched. Seven-row multiple-opening widths through 165 are exactly 29, 30, 57 and 143. At width 143 the moves are (4,110) and (5,109), zero-based. Exact coordinates and measured provenance are retained in the results/report JSON; raw evidence is archived locally at `runs/archives/7x165-complete/`. The pinned unmodified chomp-fast reference rejects 7×165 (H+W>63), so no matched same-board performance comparison is available.

The `eight-hour` profile runs only 8×109 with a 3,600-second limit and then stops.

## Completed eight-row extension

8×109 completed in 2095.49 seconds with measured peak RSS 10,699,784 KiB (10.96 GB), one worker, native Release/LTO, all subrectangle opening lists and no P catalog. The winning opening is (7,97), zero-based. All previously recorded overlaps matched. Numerical results and measurement provenance are in the results/report JSON; raw logs are archived locally at `runs/archives/8x109-complete/`. The unmodified pinned chomp-fast reference rejects this size (H+W>63), so no matched same-board timing comparison is available.

Eight-row rectangles with multiple winning openings through width 109:

|Board|Winning openings (zero-based)|
|---|---|
|8×10|(3,8), (4,5)|
|8×22|(1,8), (2,6)|
|8×23|(6,17), (7,15)|
|8×73|(5,65), (6,56)|
|8×83|(5,54), (6,47)|
|8×89|(3,39), (4,34)|
|8×101|(3,55), (4,53)|

The `nine-hour` profile runs only 9×80 with a 3,600-second limit, then stops. Its planned major allocations are approximately 14.61 GB, within the existing budget. This is an estimate, not a completed measurement.

The `ten-hour` profile runs only 10×63 with a 3,600-second limit, then stops. Its estimated major allocations are approximately 18.62 GB.

## Completed nine-row and ten-row extensions

|Board|Measured wall time|Measured peak RSS|
|---|---:|---:|
|9×80|2006.49 s|14.61 GB|
|10×63|2217.45 s|18.62 GB|

Both runs completed with one worker, native GCC13.3 Release/LTO, all subrectangle winning-opening lists and no P catalog. All previously recorded overlaps matched. 9×80 has the sole opening (1,28). The new ten-row widths have sole openings 10×61: (1,15), 10×62: (2,16), 10×63: (3,26), all zero-based. No new multiple-opening board appeared beyond the previously recorded nine-row width 60 or ten-row width 60. Full records and measured provenance are in the atlas results/report JSON; local raw evidence is archived under `runs/archives/9x80-complete/` and `runs/archives/10x63-complete/`. The pinned unmodified chomp-fast reference rejects both dimensions (H+W>63), so no matched same-board speed comparison is available. The survey is stopped.
