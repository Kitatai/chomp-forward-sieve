# Experimental programs

Run commands from the repository root. These paths are kept stable because live experiment controllers and saved reproduction commands reference them. [Engine choices](../docs/usage.md#engines) · [Research documents](../docs/README.md).

| C++ source | CMake target | Role |
|---|---|---|
| `forward_main.cpp` | `chomp_forward` | Default streaming CLI |
| `segmented_forward.cpp` | `chomp_segmented` | Exact fixed-checkpoint experiment |
| `parallel_replay.cpp` | `chomp_parallel_research` | Parallel research, not adopted |
| `core_main.cpp` | `chomp_core` | Family engine, not adopted |
| `four_row_rolling.cpp` | `chomp_four_research` | Four-row oracle |
| `durfee_oracle.cpp` | `chomp_durfee_research` | Durfee-bounded subspace |
| `durfee_rectangle_oracle.cpp` | `chomp_rectangle_research` | Rectangular closed subspace |
| `catalog_openings.cpp`, `four_row_holes.cpp` | Standalone research utilities | Catalog checks and hole geometry |

Python `verify_*.py` and `check_*.py` check exact outcomes or allocations; `benchmark_*.py` measure matched variants; `analyze_*.py` analyze saved evidence. Start each tool with `--help` where supported; these scripts have different CLI contracts. In particular, budget verification does not launch the large target board.

Use CTest for the normal regression checks. Pinned-reference comparisons require the external chomp-fast source and binary named in each report; they are not vendored. Preserve hashes, output scope and full-catalog validation when recording new measurements.
