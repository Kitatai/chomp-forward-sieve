# Order-aware one-bit absorption mask

[日本語](absorption-mask.ja.md)

This is the default engine's application of the [completion/absorption theorem](completion-theorem.md). It does not store a numeric completion for every tail and does not change to projected processing order. The underlying completion theorem is prior work; this note proves the implementation's order-dependent compression and word reuse, without claiming mathematical priority.

## 1. A flag is enough in increasing first-row order

Let `S(p,T)=(p,min(p,t1),...)`, with unique P completion `F(T)`. After discovering a P position `S(u,U)`, flag every tail T satisfying

```
clip(T,u) = U.
```

The completion theorem gives `F(T)=u` for every flagged T. Flags never need clearing.

The full combinatorial rank is

```
rank(p,T) = C(H-1+p,H) + rank_tail(T).
```

Thus increasing full rank visits first-row lengths p in increasing order, and tail ranks in increasing order within each p. Every already-discovered completion has u<=p when a current candidate is examined.

Suppose that candidate is an actual profile, so `max(T)<=p`, and its tail is flagged. If u<p, cutting the first row to u reaches P, so the candidate is N. If u=p, then `clip(T,p)=T`, so T=U: this is the very same P position that set the flag, already consumed by the sweep. Any other tails newly flagged at u=p have maximum greater than p and are not valid candidates in this p block.

**Consequently every unconsumed valid candidate whose flag is set is N.** The numeric value u is unnecessary because the sweep order supplies the comparison. This is not a general replacement for numeric completion queries outside that order.

The flag sets of distinct P sources are disjoint: a shared T would imply equal completion widths by uniqueness, and then equal source tails by clipping. Thus every logical tail flag is introduced at most once, rather than replicated for every larger first-row length.

## 2. Which tails are flagged

For a discovered actual P profile `(u,U)`, all rows of U are at most u. Rows below the leading plateau equal to u must stay unchanged in a tail T with `clip(T,u)=U`; rows in that plateau may grow, nonincreasingly, up to W. If no tail row equals u, only U itself is flagged.

`record_completion` and `extend_completion` enumerate exactly these tails using the existing binomial rank contributions. This is one dimension fewer than explicitly extending the original first-row plateau. Positive plateaus are not assumed to occupy contiguous ranks. Only a final-row range, whose contribution is linear, is written as a contiguous interval.

The mask has one bit per tail, plus one zero padding word for shifted loads:

```
8 * (ceil(C(W+H-1,H-1)/64) + 1) bytes.
```

Ignoring rounding, this is H/(W+H) times the main bitmap size. It is additional peak memory, not a claimed memory reduction against the legacy engine. The auxiliary mask is released after the sweep.

## 3. All first-row inverse propagation is redundant

Any larger position that reaches a discovered P by a first-row bite has a tail T in the clipping class above and a first row p>u. Its flag certifies N when that position's p block is visited. This includes first-row bites that also truncate a leading plateau of tail rows.

Therefore `propagate` only enumerates inverse bites starting in rows 1,...,H-1 when the absorption mask is active. The main N bitmap supplies all tail-move witnesses; the auxiliary mask supplies all first-row witnesses. No winning case is omitted and no unknown position is assumed to be N.

A candidate unmarked by both structures has no P option: every smaller full rank has been classified, all tail-move P options were propagated, and all first-row P options would set the appropriate flag. It is therefore P. Discovering it may change flag bits, but inside the same p-block/word intersection the only newly flagged valid position is the P bit already removed from eligibility. The remaining eligible flag mask is therefore invariant and may be cached at intersection entry. The main N bitmap still changes for remaining candidates and must be reloaded. The current implementation conservatively reloads both; a hoisted prototype did not demonstrate an additional speed gain in the recorded screen.

## 4. Shifted masks must respect p blocks

A machine word may straddle two or more p blocks. For each intersection of a word and a p block, the scanner forms an eligibility mask. It aligns tail flags by subtracting `C(H-1+p,H)` from the full-word rank; an initial partial word instead shifts tail word zero to the right full-rank offset.

Only the intersection's eligible bits are interpreted. A padding word prevents an out-of-range read on the final unaligned load. No shift by the machine-word width is permitted; zero-shift and block-boundary cases are handled separately.

## 5. Reuse completed words as P storage

The main bitmap initially stores N witnesses for future positions. It does not contain every N position, because some N cases are represented only by the auxiliary flags. It cannot be used directly for final N queries.

Within a word, keep a local P-bit mask. After every position of that word has been processed, replace the word's N bits by its P bits. This is safe: every inverse extension has strictly larger full rank than its P source. Future sources and their extensions therefore never write a completed word. A word spanning p blocks is replaced only after all those intersections have been consumed.

At termination, the main bitmap is a complete P bitmap. `winning` returns the negation of its bit. The legacy engine, selected by `--no-absorption-mask`, retains its original N-bit meaning; the projected engine queries its numeric completion table. These representations are selected explicitly, not inferred from a zero bit.

The scanner counts certified N positions as they are consumed and P positions as they are discovered. It checks `N+P+1=total` (the extra one is empty), and independently checks the final P-bitmap popcount against the P count.

## 6. Verification and scope

Default and legacy modes, all decoder sizes and prefix-cache choices are checked against independent exhaustive results and exact P catalogs. Tests include every profile through 6x7, 7x8 and 3x42, plus 2x61 and 61x2 near the representation bound, one-dimensional bars, partial words and multiple p blocks per word. Sanitizers check bounds and shifts. Larger comparisons check every byte of complete catalogs against pinned chomp-fast Forward V1 and the legacy mode.

The engine is still single-threaded. Concurrent flag writes or premature word replacement would require a different synchronization proof. No checkpoint/resume semantics are introduced.
