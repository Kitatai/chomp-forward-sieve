# Boundary/period theorem performance screen

Intel Core i7-13700K, GCC 13.3, Release `-O3 -DNDEBUG -march=native -flto`, one worker, three repetitions, median process wall time including startup and output. Reference is chomp-fast Forward V1 commit `5441d3ca283c250b4334b74b203be42690ac7892`; source checksum and raw samples are in [the report](../results/research/chomp-boundary-period-comparison.json). Recursive binaries before (`e9982b5`) and after (`bfa6634`) both configured for 8x32; cold dense memo, `--no-cache`.

## Matched complete P-catalog workload

| Board | chomp-fast seconds | Our default forward seconds | Speed ratio | Reference / ours RSS MiB |
|---|---:|---:|---:|---:|
| 8x24 | 0.055810 | 0.026342 | 2.12x | 4.88 / 4.88 |
| 8x32 | 0.348789 | 0.158109 | 2.21x | 12.75 / 14.44 |

Complete catalogs matched byte for byte in every repetition. The new theorems do not alter the default forward sweep.

## Recursive rectangle-opening workload (different output/task)

| Board | Before seconds | After seconds | Time increase | Before / after RSS MiB |
|---|---:|---:|---:|---:|
| 8x24 | 2.758551 | 2.901150 | 5.2% | 5.81 / 5.44 |
| 8x32 | 16.463039 | 17.342400 | 5.3% | 18.94 / 18.75 |

Before/after opening lists matched in every repetition; 8x32 openings also matched the full reference P catalog. These are opening lists, whereas the reference table above computes the full P catalog, so no matched-task recursive/reference speed ratio is asserted. Three samples are a screen, not a statistical significance claim.

The new predicates show no speed benefit on these rectangle workloads; their checking cost exceeds saved work here. Do not market this mathematical refinement as a runtime improvement. Peak RSS differences are small and do not establish an algorithmic memory reduction. The rules remain on the research branch pending cheaper applicability checks or a workload demonstrating a benefit.
