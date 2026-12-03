# Bounded-deletion lemma for near-extremal completion

## Definitions and existing inputs

For a finite nonincreasing positive tail T, let S(p,T)=(p,min(p,t1),min(p,t2),...). F(T) is the unique positive p for which S(p,T) is P (previous player wins). This is a clipped completion, not a Sprague--Grundy value. Write |T| for its cell count, and mex+ for the smallest missing positive integer.

We use the completion recurrence and Size Lemma F(T)<=|T|+1 from [Huddleston–Shurman (2002), Theorem 5.1 and Corollary 5.2](https://library.slmath.org/books/Book42/files/huddleston.pdf). If s=max(T), first compute c=F(clip(T,s-1)); if c<s then F(T)=c (absorption), otherwise take mex+ of all tail-bite child completions.

The published two-column formula used here is C(a,b)=F(2^a,1^b): for even b it is b+floor(3(a+1)/2); for odd b it is b+1+min(floor(a/2),floor((b-1)/2)). See that paper's Eq. (9-1) and this repository's [derivation](completion-theorem.md). Related explicit families appear in [Sun (2002)](https://ftp.gwdg.de/pub/misc/EMIS/journals/INTEGERS/papers/cg1/cg1.pdf). These are existing inputs; priority for our concrete refinements is unconfirmed.


Let n=|T| and d=n+1-F(T)>=0. For every nonempty tail T there is a legal tail child U obtained by deleting r cells, such that:

* in the positive-mex branch, 1<=r<=d+1 and δ(U)=d+1-r;
* in the absorption branch, 1<=r<=d and δ(U)=d-r.

Proof: Every nonempty tail has F(T)>=2, since S(1,T) is a nontrivial column and hence N. In the mex branch, F(T)-1 is therefore a positive integer below the mex, so some child U has F(U)=F(T)-1=n-d. The size bound gives 0<=δ(U)=n-r+1-(n-d)=d+1-r, proving the assertion. In the absorption branch choose U=clip(T,s-1), s=max(T). This is the legal bite at the first tail row and column s-1. It removes r>=1 cells and has F(U)=F(T). Thus 0<=δ(U)=d-r, proving r<=d.

In particular δ=0 necessarily has a one-cell δ=0 child (the equality-classification induction). For δ=1 absorption is impossible because F(T)=n>=s. Thus every δ=1 tail has either a one-cell-deletion δ=1 child or a two-cell-deletion δ=0 child.

More generally if n+1-d>=s, then δ=d is in the mex branch. A hypothetical completion p=n+1-d can be excluded by checking only tail bites removing at most d+1 cells: if none of their child completions equals p-1, then F(T)!=p. This is a necessary-condition filter, not a sufficient P certificate. All candidate child diagrams are smaller and can be checked against previously certified completion information. For δ1 the two-cell-deletion subcase reduces to the exact δ0 classification; one-cell deletions still need δ1 information, preventing an immediate closed-form classification.

## δ1 finite exploratory data (not a theorem)

All48620 tails through9x9 (including empty) were evaluated using the positive-mex/absorption recurrence. There are36 tails with δ1. The data suggest the following families, plus ten isolated shapes:

(m,2), m>=2;
(m,1^3), m>=3;
(3,1^{2k+1}), k>=1;
(4,1^{2k+1}), k>=1;
(2,2,1^{2k}), k>=0;
(2,2,2,1^{2k}), k>=0.

Isolated observed shapes:
(3,3),(4,3),(4,4),(5,4),(6,4),(5,5),
(3,2,2),(4,2,2),(4,3,2),(4,3,3).

The family list is conjectural and not checked outside these bounds. Widths up to30 were separately checked for the first two families. The presence of arbitrary-width and arbitrary-height families and several exceptions makes a classification substantially longer than the δ0 equality result. No pruning should rely on this speculative list.
