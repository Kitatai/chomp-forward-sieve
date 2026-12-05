# Research evidence

Files are named by method and configuration. Historical benchmarks are preserved byte-for-byte, with their original timestamps and source/binary hashes. They do not describe every later solver revision.

- `chomp-*-comparison*.json`, `*-benchmark.json`: matched timings and resource measurements.
- `checkpoint-segmentation-*`, `parallel-replay-*`, `*-verification.json`: exactness checks and sanitizer results.
- `durfee-*`, `four-row-*`, `core-*-certificate.json`: specialized research evidence.
- `runtime-calibration.json`: fixed baseline shared by the atlas boundary and survey planner.
- `padhi-reference.json`, `padhi-agreement.json`: pinned literature transcription and current checked overlap.
- `survey-*`: preserved earlier survey/reference checks.

A finite check is not a general proof; an allocation calculation is not measured peak RSS. See the [documentation index](../../docs/README.md) for interpretation and reproduction conditions.
