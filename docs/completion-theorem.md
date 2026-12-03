# Completion, absorption, and certified Chomp pruning

[日本語](completion-theorem.ja.md)

This note gives self-contained completion and pruning proofs, and an explicit narrow-family reduction to a published Grundy formula, for the rules implemented on the `research-completion-theorem` branch. Finite exhaustive tests are additional checks, not substitutes for these proofs.

## Prior work and novelty status

The three-row clipped completion function, positive-mex recurrence and bound `f(q,r) <= q+r+1` appear in Brouwer, Horváth, Molnár-Sáska and Szabó, **On three-rowed Chomp**, Integers 5 (2005), G07, Section 8.1 ([publisher-version PDF](https://pure.tue.nl/ws/portalfiles/portal/1993931/624288.pdf#page=6)). Rectangle strategy stealing and two-row results are also discussed in Section 7.

The arguments below formulate completion and absorption for an arbitrary finite number of rows and justify this implementation's projected processing order. We make **no claim of a new theorem's priority**. The winning-move antichain fact is an elementary consequence of the game rules, not an invention of this repository. What is being contributed here is a checked proof-to-code application and an experimental integration with the credited forward sieve.

The earlier, more general completion result and size bound are already Theorem 5.1 and Corollary 5.2 in Huddleston and Shurman, **Transfinite Chomp**, More Games of No Chance (2002), Section 5 ([original paper](https://library.slmath.org/books/Book42/files/huddleston.pdf#page=6)). Thus even the arbitrary-row formulation is not claimed as a new mathematical discovery. The proof below specializes the reasoning to the finite row notation used by the code.

## 1. Definitions

A position is a nonincreasing positive row profile; trailing zero rows may be padded or omitted. A legal non-poison bite `(i,j)` replaces every row `r >= i` by `min(a[r],j)`. A position is P if the player to move loses and N otherwise. The poisoned singleton is P. Every other finite position is P exactly when all legal non-poison options are N.

For a nonincreasing tail `T=(t1,...,td)`, possibly zero padded, define

```
S(p,T) = (p, min(p,t1), ..., min(p,td)),   p >= 1.
```

Clipping is essential: **keeping an actual tail unchanged does not always give a P completion**. For example, `T=(5,1)` has clipped completion 2, giving `(2,2,1)`; all actual positions `(p,5,1)` with `p>=5` are N.

A tail bite is allowed at any existing tail cell, including its own `(0,0)`, because that is row 1 of the original position and is not the poison. Write `T -> U` for such a bite. There are exactly `|T|=sum(ti)` such moves and every one decreases tail area.

## 2. Unique completion and its recurrence

**Theorem.** For every finite tail T, there is exactly one positive integer `F(T)` for which `S(F(T),T)` is P. Moreover,

```
1 <= F(T) <= |T| + 1.
```

If T is empty/zero, `F(T)=1`. Otherwise put `s=t1`, `Tminus=clip(T,s-1)`, and `c=F(Tminus)`. Then

```
if c < s: F(T) = c;
otherwise: F(T) = mex_positive { F(U) : T -> U }.
```

In the second case the mex is at least s. Thus it is enough to search values `s,s+1,...`.

**Uniqueness.** If `p<q`, one legal first-row bite `(0,p)` takes `S(q,T)` to `S(p,T)`. Two P positions cannot be related by a legal move. Hence the family contains at most one P position.

**Existence and recurrence: induction on tail area.** Zero tails give one-row bars, with P only at p=1. Assume completion is defined for every smaller tail. Every U above and Tminus has smaller area.

If `c<s`, clipping at c makes T and Tminus identical. Consequently `S(c,T)=S(c,Tminus)` is P, proving the absorption branch.

Now assume `c>=s`. For every `p<s`, `S(p,T)=S(p,Tminus)` is N by the inductive uniqueness statement. All first-row options of such a position have still smaller first rows, hence are N as well. Its winning reply must therefore be a tail bite. That reply lifts to a legal `T -> U`, and clipping commutes with the bite, so `S(p,U)` is P and `F(U)=p`. Thus every positive p below s occurs in the forbidden set.

Let m be its positive mex, so `m>=s`. For any `s<=p<m`, some tail U has `F(U)=p`; since p is at least the maximum tail length, that tail bite is legal in `S(p,T)` and reaches P. Hence these positions are N too. Every first-row option of `S(m,T)` is therefore N. Every tail option is `S(m,U)` and is N because `m!=F(U)`. Thus `S(m,T)` is P, establishing existence and the mex branch.

Finally, the forbidden set has at most `|T|` distinct values, so its positive mex is at most `|T|+1`. In the absorption branch, `c<s<=|T|`, giving the bound there too. This completes the induction.

## 3. Area bound: a safe negative test

**Corollary.** If a P position has area A, width w and height h, then

```
A >= 2*max(w,h) - 1.
```

Indeed, using its actual tail T, `w=F(T)<=|T|+1=A-w+1`, hence `A>=2w-1`. Transposition preserves legal moves and outcomes, giving `A>=2h-1` too. Balanced hooks attain equality, so the bound is sharp.

This is a **necessary, not sufficient**, condition for P. Violating it certifies N; satisfying it does not certify P. For example, a 3x3 rectangle satisfies the inequality but is N.

`early_judgment` uses the width form after transpose normalization. It sums lower-row area only until enough area is present; it does not assume a position passing the test is P.

## 4. Why projected forward processing is correct

For configured height H and width W, keep

```
FW(T) = min(F(T), W+1)
```

for tails with at most H-1 rows and maximum length W. There are `C(W+H-1,H-1)` tails, versus `C(W+H,H)` full diagrams (including empty). This is a reduction in the completion-table domain, not a guarantee of less runtime or total RAM.

Process tails in increasing combinatorial rank. Every tail bite decreases this rank. For current T, form Tminus and read its earlier completion:

1. If `FW(Tminus)<s`, it is the exact value of F(T); absorb the entire family without probing any actual top length.
2. Otherwise no completion lies below s. Inspect `p=s,...,W` in increasing order and take the first unmarked `(p,T)` as P; if all are marked, store W+1.
3. A discovered P marks **only inverse tail bites**, keeping its top length fixed. These reach larger tail ranks, so all dependencies are respected.

At a probe `(p,T)`, a mark means a known tail move to P. If no mark is present, no tail move reaches P because all smaller tails have already been processed and their inverse tail moves propagated. There is no P first-row option: none lies below s, and all earlier p in this family were marked N. Therefore the first unmarked p is exactly F(T).

After discovering it, every greater p is N by a first-row bite back to the completion. If F(T)<s, absorption already covers all actual top lengths. Thus **all inverse first-row extensions may be omitted**, including extensions of a leading equal-row plateau: they are accounted for by family termination or clipping/absorption.

Clamping to W+1 is safe. A clamped value cannot spuriously trigger `c<s` since `s<=W`; for candidate `p<=W`, it is enough to know which smaller tails have completion equal to p.

The bitmap is deliberately incomplete under this processing order: first-row wins need not be marked. Post-run queries use FW, not the bitmap. Catalog entries are grouped by top length; within a group, tail rank is increasing, restoring the reference's complete rank order without sorting.

**Costs.** This implementation retains the full N bitmap and adds a byte per tail. Catalog export also buffers P keys in top-length buckets. Those extra allocations are real costs; the configured completion-table budget is separate from the bitmap budget. Current measured performance does not justify making this mode the default.

## 5. Rectangle boundary pruning

Every non-singleton rectangle is N. To see this, remove its non-poison maximal corner. If the result is P, this wins. Otherwise its winning reply removes the maximal corner too, so that reply could have been played directly from the original rectangle and reaches P.

For a rectangle with both dimensions greater than 1, a first-row bite leaves a non-singleton rectangle; a first-column bite does likewise. Neither can be a winning opening. Thus only strict interior bites need testing. One-dimensional bars are handled directly: remove everything after the poison.

## 6. Winning bites form an antichain

**Theorem.** If two distinct legal bites a and b satisfy `a<=b` coordinatewise, they cannot both be winning moves from the same position.

Suppose they were. Cutting at a absorbs everything cutting at b would remove. After the cut at b, a is still present and remains legal; cutting there produces exactly the cut-at-a position. That would be a legal move between two P positions, a contradiction.

Consequently there is at most one winning bite per row or column. As winning row indices increase, winning column indices strictly decrease. Both `solve` and `opening_moves` use this to stop a row after a winning bite and restrict subsequent rows to smaller columns. This removes certified N candidates, not heuristic candidates.

## 7. Verification

Tests separately establish computational agreement with an independent exhaustive row solver:

- every bounded position through 6x7, 7x8 and 3x42;
- every clipped completion family in those tail bounds, including absorption and W+1 saturation;
- the completion upper bound and area-bound corollary;
- exact equality of complete default/projected P catalogs on small bounds;
- pruned opening lists versus unpruned independent enumeration;
- one-row, one-column, zero-tail and memory-budget cases;
- AddressSanitizer and UndefinedBehaviorSanitizer runs.

These checks would catch implementation mistakes; the mathematical arguments above justify applying the rules beyond the tested bounds. Novelty beyond the cited literature remains unclaimed.

## 8. An exact arithmetic rule for an infinite family

Write `2^a 1^b` for a tail of a rows of length 2 followed by b rows of length 1. Put

```
C(a,b) = b + floor(3*(a+1)/2)                         if b is even,
         b + 1 + min(floor(a/2), floor((b-1)/2))     if b is odd.
```

**Theorem.** `F(2^a 1^b)=C(a,b)`. Consequently a valid actual position `(p,2^a,1^b)` is P exactly when `p=C(a,b)`. No game-tree search is required for this whole family.

**Proof of the reduction.** For a nonempty tail of width at most 2, the absorption branch never applies: clipping at width minus one gives either empty with completion 1 or a column of height a+b with completion a+b+1. Inductively, F is therefore positive mex of child F values throughout this hereditary class.

Let g be the **normal-play** Grundy function on tails, allowing every tail bite including the minimum. It has g(empty)=0 and nonnegative mex recurrence. Induction now gives `F(T)=g(T)+1` on this class. Transposing the tail gives two columns of heights `u=a+b`, `v=a`. The finite two-wide formula, equation (9-1) in Huddleston--Shurman, *Transfinite Chomp* (2002), Section 9 ([original paper](https://library.slmath.org/books/Book42/files/huddleston.pdf#page=14)), is

```
g(u,v) = (u-v) + floor((3*v+1)/2)                       if u-v is even,
         min((u-v)+floor(v/2), (3*(u-v)-1)/2)           if u-v is odd.
```

Substituting u and v and adding one gives C above. This is a reduction to a published result, not a claimed new formula. The normal-play tail convention is essential: g is not the P/N value of the original poisoned game.

`two_column_tail_completion` implements C; `early_judgment` applies it when the second row has length at most 2. Tests also independently recompute every two-column normal-play mex value through u=128 and compare the formula.

### A rejected stronger conjecture

The tentative bound `width <= 2*second_row + height - 2` survives all P positions through 7x8 but is false. The position

```
(9,2,2,2,2,2)
```

is P: a=5, b=0 gives C=9. Its proposed right side is 8. This counterexample is also checked by the independent exhaustive solver. The conjecture is not used for pruning. It illustrates why a larger finite check, much less a proof, cannot be replaced by a small-board pattern.
