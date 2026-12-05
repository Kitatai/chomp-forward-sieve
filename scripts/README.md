# Survey and publication tools

Run from the repository root. [Operations](../docs/operations.ja.md) documents the active service, resource limits and data paths.

| Tool | Purpose |
|---|---|
| `manage_survey.py` | Start, inspect or stop the single survey service |
| `survey_plan.py` | Shared memory and 24-hour forecast; edge-first candidate order |
| `run_chomp_sequence.py` | Serial queue, frozen solvers and restart-safe attempts |
| `run_dedicated_chomp.py`, `run_chomp_campaign.py` | Supervise a job, validate full output and collect exact results |
| `plot_chomp_campaign.py`, `render_atlas.py` | Adopted 60×60 figure and local CSV/HTML lookup |
| `export_chomp_campaign.py` | Validate and publish completed results, figure, measurements and README |
| `update_readme_results.py` | Regenerate or `--check` marked result sections |
| `verify_padhi_results.py` | Check reported overlap with Padhi’s pinned census |
| `compare_forward.py`, `compare_theorem.py`, `compare_core.py` | Matched pinned chomp-fast comparisons |
| `verify_research.py`, `check_four_rolling.py` | Independent research checks |
| `certify_core_period.py`, `generate_core_period_data.py` | Periodic certificates and data |

Old survey controllers and alternative figure generators were removed; Git retains their history. Keep runtime state under ignored `runs/`. Successful publication is local and does not automatically commit or push.
