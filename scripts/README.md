# Survey and reproduction tools

Run from the repository root. [Current operations](../docs/operations.ja.md) is the source of truth for the active service and stop markers.

| Tools | Purpose |
|---|---|
| `run_chomp_sequence.py` | Serial priority queue, followed optionally by memory-feasible unsolved boards |
| `run_dedicated_chomp.py` | Supervise one rectangle and publish completed results |
| `run_chomp_campaign.py` | Budgeting, execution, overlap checking and durable result collection |
| `plot_chomp_campaign.py`, `export_chomp_campaign.py` | Read the actual sequence for P1–P9 and publish both legacy and Porcelain 60×60 views |
| `render_design_previews.py`, `render_square_preview.py` | Isolated fixed-snapshot visual studies, including the full 60×60 view |
| `auto_chomp_campaign.py`, `continue_chomp_campaign.py`, `extend_chomp_campaign.py` | Earlier survey controllers; not the current active queue |
| `compare_forward.py`, `compare_theorem.py`, `compare_core.py` | Matched pinned chomp-fast comparisons |
| `verify_padhi_results.py` | Check published counts and tabulated coordinates against Padhi’s pinned Chomp census |
| `verify_research.py`, `check_four_rolling.py` | Independent mathematical/research checks |
| `certify_core_period.py`, `generate_core_period_data.py` | Fixed-core periodic certificates and data |

Inspect `--help` before launching a controller. Passing `--unbounded` removes the campaign deadline only; `--no-job-time-limit` separately removes per-board timeouts. The current dedicated sequence explicitly uses both. Changing a time limit in an old control file does not override `--no-job-time-limit`.

Only successful complete outputs enter the atlas, with overlap checks against existing records. Temporary output and a parent process's finished status are not proof of a completed board. Keep runtime files in ignored `runs/`; source cleanup must not move live paths or stage evolving published artifacts indiscriminately.

`update_readme_results.py --report-dir results/atlas` regenerates only the marked result blocks in both READMEs from the fixed snapshot, validating coordinates and transposition agreement. Add `--check` to verify without editing. This is a deliberate release step, not an automatic rewrite of the public report as experiments run.
