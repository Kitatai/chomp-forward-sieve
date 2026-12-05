# Algorithm sources and attribution


The forward engine was written here **after reading both the documentation and source** of George Yancey's `chomp-fast`, not merely its project description. The core forward-sieve algorithm and the following design choices are based on that work; this repository does not claim to have invented them. No source file from that repository is vendored here.

Reference examined: [`georgeyanceyjr-hash/chomp-fast` at commit `5441d3ca283c250b4334b74b203be42690ac7892`](https://github.com/georgeyanceyjr-hash/chomp-fast/tree/5441d3ca283c250b4334b74b203be42690ac7892), specifically:

- [Forward Sieve V1 documentation](https://github.com/georgeyanceyjr-hash/chomp-fast/blob/5441d3ca283c250b4334b74b203be42690ac7892/README_FORWARD_V1.md).
- [Forward Sieve V1 source](https://github.com/georgeyanceyjr-hash/chomp-fast/blob/5441d3ca283c250b4334b74b203be42690ac7892/forward_sieve_v1.cpp), SHA-256 `bac3e38afede67b1a5f2ded6181285f1253167a91df7be65e69f22d64034d8a6`.
- [Timing scope and caveats](https://github.com/georgeyanceyjr-hash/chomp-fast/blob/5441d3ca283c250b4334b74b203be42690ac7892/timing-forward-v1.md), [manifest](https://github.com/georgeyanceyjr-hash/chomp-fast/blob/5441d3ca283c250b4334b74b203be42690ac7892/FORWARD_V1_MANIFEST.json).
- [Earlier V12 documentation](https://github.com/georgeyanceyjr-hash/chomp-fast/blob/5441d3ca283c250b4334b74b203be42690ac7892/README_V12.md) and [implementation notes](https://github.com/georgeyanceyjr-hash/chomp-fast/blob/5441d3ca283c250b4334b74b203be42690ac7892/implementation-notes.md), inspected for rectangular traversal, lookup and restart context. The current engine follows Forward V1 rather than V12's membership-query solver.

| Referenced design | Reference location | Use in this repository |
|---|---|---|
| Increasing-rank P discovery followed by forward N marking; cursor distinguishes unknown from P | `Sieve::run` | `run` / `run_absorbing`; same topological invariant, with additional proved absorption flags |
| Row-profile combinatorial rank and precomputed per-row binomial terms | `Sieve` constructor, `term`, `Context::unrank` | `terms_`, `rank`, `decode`; binary-search decoding, bounded suffix lookup and prefix reuse are local implementation choices |
| Generate predecessors by extending constant-length row plateaus | `Context::propagate`, `extend` | `propagate`, `extend`; this predecessor construction is based on the reference design |
| Update only changed row contributions to rank | `Context::extend` | `value - old_term + new_term` in extension generation |
| Scan zero bits wordwise and observe marks created inside the current word | `Sieve::run` | `std::countr_zero` scan and refreshed bitmap reads |
| Collapse a zero-row suffix to a contiguous rank interval; handle a final row as a range | `Context::extend`, `mark` | `extend`, `mark_range`; positive plateaus are not assumed contiguous |
| Specialize one-row plateaus instead of recursing | `Context::propagate` | `propagate` direct marking loop |
| Raw boundary-key P catalog and full-catalog verification | `Context::key`, catalog documentation and verifier workflow | Optional `--catalog` emits matching little-endian keys; comparison checks every byte |

The inherited work from `chomp-memoized-search` remains substantial in the recursive baseline, board representation, Ferrers ranking, combinatorial helper, build and validation infrastructure. It should not be confused with authorship of the new forward-sieve algorithm. Local choices include a full bitmap without retained P sources, binary-search decoding, runtime bounds/budget checks, opening-move queries and verification against the retained solver.

### Further lessons not yet implemented

| Reference technique | Potential benefit | Correctness or resource constraint |
|---|---|---|
| Segmented bitmap and replay of earlier P sources | Bound bitmap size for larger boards | Retained P sources consume extra memory; bitmap size is not total RAM |
| Bucket P sources by the final segment they can affect | Avoid useless replay and free expired sources | The maximum reachable rank must be exact or a conservative upper bound |
| Rank bounds on extension branches | Skip branches outside the active segment | Discard only branches proven disjoint from that segment |
| Parallel replay with atomic OR, then a join before discovery | Parallelize independent known-P marking | New P discovery within a segment remains ordered; naively parallelizing it can misclassify positions |
| Separate computation, replay and catalog-validation timings | Identify bottlenecks and compare fairly | Match workers, bitmap policy, output and compiler flags; published cross-machine times are not controlled comparisons |

The current reference Forward V1 speed build **does not support resume**. Its earlier V12 checkpoint machinery is a different implementation; it must not be presented as a feature already present here.


## Subsequent local integrations

The deferred streaming arena and fixed-checkpoint completion mask apply the cited completion theorem to the reference sieve. See [checkpoint correctness](checkpoint-segmentation.ja.md). The experimental parallel replay uses the reference atomic-OR and join-barrier design, as documented in [parallel evaluation](parallel-replay.ja.md). Segmentation is implemented experimentally; parallel replay was tested and not adopted. Statements in the older “not yet implemented” screening list above describe that earlier assessment.

Proofs, finite checks, conjectures and performance adoption are separate. Mathematical priority is not claimed. Both the original repository history and the [license](../LICENSE) remain intact.

## Related computational results

Padhi’s [arXiv:2608.11290v2](https://arxiv.org/abs/2608.11290v2) is cited for reported Chomp results, including the 10×42 triple. See [our checked overlap](padhi-comparison.md) for the scope of numerical agreement. This comparison is distinct from the chomp-fast algorithm/source attribution above.
