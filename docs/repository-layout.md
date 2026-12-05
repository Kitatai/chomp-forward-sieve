# Repository layout

| Path | Purpose |
|---|---|
| `src/`, `include/` | Exact solver implementations and shared code |
| `tests/` | Native correctness and survey-pipeline regression tests |
| `experiments/` | Research harnesses, specialized engines and independent verification |
| `scripts/` | Survey operation, planning, validation and publication |
| `results/atlas/` | Completed result records and the adopted figure used by both READMEs |
| `results/research/` | Benchmark, verification and literature-comparison evidence |
| `docs/` | Usage, correctness arguments, measurements and research status |
| `ops/` | Survey service configuration and operation notes |
| `runs/`, `build/` | Ignored local runtime state, frozen binaries and builds |

Use stable names describing purpose. Dates and provenance belong in metadata; Git preserves revisions. Keep different experimental configurations separate when they represent different evidence. Original measurement paths remain historical provenance, even after runtime directories move.

## Source of truth and publication

`runs/survey/results.json` holds completed local records. `runs/sequence/status.json` holds the serial queue. Neither partial solver output nor queue overlays are results. `results/atlas/` is refreshed automatically after validation, including both README result blocks; GitHub changes only on push.

```sh
python3 scripts/manage_survey.py start
python3 scripts/manage_survey.py status
python3 scripts/manage_survey.py stop
python3 scripts/render_atlas.py --report-dir results/atlas
```

The atlas and queue use `scripts/survey_plan.py` and the fixed `results/research/runtime-calibration.json` for the 24-hour forecast. Repeated publication does not silently change the baseline. Catalog-free forward handles wide boards when its memory fits; recursive fallback is retained for cases that cannot use the current segmented representation. Its runtime prediction is uncalibrated and attempts are capped at 24 hours. See [operations](operations.ja.md).
