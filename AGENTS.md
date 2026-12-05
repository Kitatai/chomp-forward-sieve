# Public README policy

The user requests a results-focused preliminary README, with board sizes, all winning-opening coordinates and measured large-board resources. Keep build instructions, implementation detail and measurement conditions in linked documents. Prioritize readability over search-keyword duplication; write board sizes once using × (e.g. 6×13), without parenthesized ASCII aliases. Clearly credit chomp-fast and its concrete algorithm/design contributions. Do not include head-to-head performance comparisons with chomp-fast in the public README (user instruction, 2026-12-05). Public README figures omit P1–P9 and running-job outlines. Their dashed boundary estimates at most 24 hours per individual board within the planner memory budget. Record the empirical runtime model and uncertainty; exclude key-width restrictions from the resource estimate and disclose wider-key support needs. It does not guarantee completion or change result colors. Fill n×n squares for n≥2 using the established unique-opening theorem, while keeping 1×1 losing and proof-derived cells separate from numerical records.

# Performance reporting

Outside the public README, dedicated performance reports should retain the previously requested pinned chomp-fast comparisons. The README exception above takes precedence there.

- Show the reference and this solver side by side; do not report an internal speedup alone.
- State board, worker count, output, compiler/build options, timing scope and repetitions.
- Pin the reference source version and verify complete P catalogs for matched comparisons.
- Distinguish measured results from estimates, and speed gains from memory gains.
- Preserve detailed attribution of the algorithm and concrete designs borrowed from chomp-fast.

# Result presentation

Keep only the adopted atlas figure and its production renderer. Do not commit palette candidates, visual comparison studies, preview snapshots or design-discussion documents.

# Survey operation

Use `scripts/manage_survey.py` and stable `runs/survey/`, `runs/sequence/` paths. Select only unknown nonsquare boards within the shared 24-hour atlas forecast, prioritizing wide edges. The existing exact recursive engine handles wider keys. Validate completed output and overlaps before updating `results/atlas/` and both READMEs. Keep raw runtime logs local and never publish partial results.

# Git-managed history

Do not display repository work dates, update timestamps or copied revision logs in README text or document headings. Use Git history for these. Preserve scientific observation timestamps, measured durations and external publication years where they carry independent meaning.
