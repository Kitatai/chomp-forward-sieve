# A proved mod-4 completion family (priority not claimed)

## Definitions and existing inputs

For a finite nonincreasing positive tail T, let S(p,T)=(p,min(p,t1),min(p,t2),...). F(T) is the unique positive p for which S(p,T) is P (previous player wins). This is a clipped completion, not a Sprague--Grundy value. Write |T| for its cell count, and mex+ for the smallest missing positive integer.

We use the completion recurrence and Size Lemma F(T)<=|T|+1 from [Huddleston–Shurman (2002), Theorem 5.1 and Corollary 5.2](https://library.slmath.org/books/Book42/files/huddleston.pdf). If s=max(T), first compute c=F(clip(T,s-1)); if c<s then F(T)=c (absorption), otherwise take mex+ of all tail-bite child completions.

The published two-column formula used here is C(a,b)=F(2^a,1^b): for even b it is b+floor(3(a+1)/2); for odd b it is b+1+min(floor(a/2),floor((b-1)/2)). See that paper's Eq. (9-1) and this repository's [derivation](completion-theorem.md). Related explicit families appear in [Sun (2002)](https://ftp.gwdg.de/pub/misc/EMIS/journals/INTEGERS/papers/cg1/cg1.pdf). These are existing inputs; priority for our concrete refinements is unconfirmed.


Let C(a,b)=F(2^a,1^b), the existing two-column formula. Define
G(c)=F(3,1^c), H(c)=F(3,2,1^c), E(c)=F(3,3,1^c).
All F values use clipped completion, not normal-play Grundy values.

## Absorption and exact option sets

Clipping any of these tails at 2 gives respectively 2^a 1^c with a=1,2,2.
For these a, C(a,c)<3 holds exactly when c=1, when it equals 2.
Thus G(1)=H(1)=E(1)=2 by absorption. In all other cases the
positive-mex branch applies. Direct enumeration of the row containing
the bite gives the following exact sets (duplicates harmless):

G(c) = mex+({1,c+2,C(1,c)} union {G(d):0<=d<c}),
H(c) = mex+({1,c+3,C(2,c),4,G(c+1)} union {H(d):0<=d<c}),
E(c) = mex+({1,c+3,C(2,c),4,G(c+1),H(c)} union {E(d):0<=d<c}).

Each formula applies for c != 1. For example the three cuts in E's
second row of length 3 leave (3), (3,1^(c+1)), and (3,2,1^c),
whose completions are 4, G(c+1), H(c).

## First auxiliary family

G(0)=4 and G(1)=2. For c>=2,
G(c)=c+1 for even c, and c+3 for odd c.

Proof: before c=2k (k>=1), the earlier G values form
[2,2k+2] minus {2k+1}. The additional forbidden values are
{1,2k+2,2k+3}, so mex is 2k+1. At c=2k+1 the earlier values
now cover [2,2k+2] and the external set is {1,2k+2,2k+3};
therefore mex is 2k+4. This restores the next induction invariant.

## Second auxiliary family

H(0..3)=(5,2,3,7). For c>=4,
H(c)=c+2 for even c, and c+4 for odd c.

Proof: before c=2k (k>=2), earlier H values are
[2,2k+3] minus {4,2k+2}. The external set, after substituting C
and G, is {1,4,2k+3,2k+4}; its mex with that prefix is 2k+2.
At c=2k+1 the prefix is [2,2k+3] minus {4} and the external
set is {1,4,2k+3,2k+4}, giving mex 2k+5. The next invariant follows.

## Mod-4 family

E(0..3)=(6,2,7,3). For every c>=3 the exact option set simplifies to

E(c)=mex+({1,4,c+2,c+3,c+4} union {E(d):d<c}).

(The special H(3)=7 also gives the same set at c=3.) For c>=4,

E(c)=c+1+4*[c mod 4 is 1 or 2].

Proof: immediately before c=4k, k>=1, earlier E values are
[2,4k+3] minus {4,4k+1}. Substitute the common external set
above at the next four indices. The mex values are successively
4k+1, 4k+6, 4k+7, 4k+4. After adjoining these, the earlier-value
set for c=4(k+1) is [2,4k+7] minus {4,4k+5}, precisely the
next invariant. The base is E(0..3).

Therefore an actual position (p,3,3,1^c), p>=3, is P iff p=E(c).
When c=1, E=2 is clipped: there is no actual P completion with p>=3.

## Computational checks (not the proof)

- Independent all-child clipped-completion DP: c=0..200.
- Existing complete chomp-fast 8x32 P catalog: all 180 actual positions
  p=3..32, c=0..5 matched the formula.
- Scripts: /tmp/chomp-width3-review.py, /tmp/chomp-a2-period-validate.py.

This family was suggested by review_memory; recurrence simplification and
inductive proof by review_codegen. General eventual periodicity is known.
No claim of priority for this concrete formula is made pending source review.

Reproducible independent recurrence checks: `python3 scripts/verify_research.py`. Earlier `/tmp` paths above record the exploratory provenance, not required dependencies.
