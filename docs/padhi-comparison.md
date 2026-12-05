# Agreement with Padhi’s Chomp results

Jaideep Sai Padhi, *Solutions to Five Challenge Problems in Enumerative and Algorithmic Combinatorics, with an Account of the Human-Machine Methodology Employed*, [arXiv:2608.11290v2](https://arxiv.org/abs/2608.11290v2), August 2026. We compare the Chomp census in Section 4.5 and Table 1, rather than assessing the paper’s other results.

## Checked overlap

The [published snapshot](../results/atlas/results.json) matches the reported winning-opening counts on **448** nontrivial board sizes, counting transposes once. All coordinates match for **17** shared Table 1 entries (16 doubles and the triple). The paper uses one-based coordinates; ours subtract one from each component. Its 10×42 triple becomes `(4,35), (6,29), (7,25)` here. The Table 1 boards 6×93 and 7×57 are absent from this snapshot and are not counted as verified.

For other overlapping boards, only the reported move count is compared: the paper does not tabulate their coordinates. No full P catalogs or runtime measurements were compared. Agreement is limited to this numerical overlap; it is not validation of every claim in the paper or a claim of discovery priority.

## Reproduction

[Reference entries](../results/research/padhi-reference.json) were manually transcribed from the pinned paper version. [Comparison output](../results/research/padhi-agreement.json) records the checked sizes, missing entries and SHA-256 hashes of both inputs. Counts for unlisted nontrivial boards follow the census statement within its stated region.

```sh
python3 scripts/verify_padhi_results.py
```

This reads the public snapshot, converts reference coordinates, and rejects count or tabulated-coordinate mismatches. It does not run new Chomp searches or alter live results.
