# Published atlas

This directory contains the reviewed publication snapshot, separate from the running survey. The observation date is recorded in `report.json`; Git tracks publication revisions. See [conditions and validation](../../docs/results.md).

- `results.json`: exact source records, including provenance and explicitly supplied transposes.
- `report.json`: source hash, scope, binary hashes, elapsed wall times and measured peak RSS.
- `porcelain-60x60-full.png` / `.svg`: public figure generated from these records plus the known square-board theorem; search priorities are omitted.
- `square-60x60-manifest.json`: displayed counts, overlay setting and theorem-derived square sizes.

A recorded list is complete for that board; missing non-square cells remain unresolved; square-theorem additions are separate from numerical records. Large-board full P catalogs were not exported. The 19×22 time includes a measurement pause. Publish future discoveries by explicitly updating this snapshot and its metadata together; the running survey never rewrites it automatically.
