# Four-row opening: common-child reply confinement

Coordinates below are zero based. This is an elementary necessary condition, not a proof of four-row opening uniqueness and not a novelty claim.

## General lemma

Let P positions X and Y have a common child D, reached by bites α from X and β from Y. Every winning reply γ from D must be incomparable (coordinatewise) with both α and β.

Proof: A legal γ cannot be >=α, because those cells were removed. If γ<=α, then the composition of bites α,γ equals the single bite γ from X. A winning reply from D would therefore give a legal P-to-P move from X, impossible. Hence γ is incomparable with α. Repeat for Y and β. D is N because it is a child of P, so at least one such confined winning reply exists.

## Apply to four-row rectangle opening candidates

A=(n,a,a,a), B=(n,n,b,b), C=(n,n,n,c).
Any simultaneous candidates satisfy a>b>c when their respective letters are present, by the known winning-move antichain property.

### A and B both P

Common child D=(n,a,b,b). It is reached from A by α=(2,b), and from B by β=(1,a). The only cells incomparable with both are:

* row0, a<column<n;
* row3, 0<=column<b.

Thus no winning reply in either middle row is possible. Equivalently at least one of:

* the first-row completion F(a,b,b) lies strictly between a and n;
* the unique bottom-row P extension of prefix(n,a,b) is a q<b (allow q0, i.e. the three-row prefix itself is P).

### A and C both P

D=(n,a,a,c), reached by α=(3,c) from A and β=(1,a) from C. Every winning reply lies either:

* row0, a<column<n;
* row2, c<column<a.

### B and C both P

D=(n,n,b,c), reached by α=(3,c) from B and β=(2,b) from C. Every winning reply lies either:

* row0, b<column<n;
* row1, b<column<n.

Thus its bottom two rows are completely unavailable as winning replies. The row0 reply clips both leading n rows; it has form (p,p,b,c), b<p<n. Row1 replies have form(n,p,b,c), b<p<n.

## Limit

These are rigorous restrictions that reduce all six possible intermediate reply rows to two per pair. They do not exclude the remaining replies. In particular they do not turn the bottom-row unique-extension theorem into opening uniqueness. The four-row problem still needs an additional relation between these completion values or a descent invariant.

## Further research: obstruction to copying the 2026 three-row proof

Source inspected: E. Sheiner, Unique Winning Opening Move in Three-Row Chomp, arXiv2605.23837v2 (June2026), https://arxiv.org/html/2605.23837. Its Lemma4.1 says the three-row completion f(q,q) is maximum in the fixed-q row, using distinctness of f(q,r) as r varies and one-dimensional pigeonhole counting.

Let G(q,r,s)=F((q,r,s)), omitting zero suffixes. Two tempting four-row analogues are FALSE:

1. Diagonal maximality: G(q,q,q)>=G(q,r,s) for all s<=r<=q.
   Counterexamples from the independent completion recurrence:
   G(45,45,45)=100 < G(45,44,44)=103;
   G(53,53,53)=121 < G(53,52,52)=122.
2. Unique occurrence of the diagonal value in its fixed-q face.
   G(45,45,45)=G(45,42,41)=G(45,43,42)=G(45,44,43)=100;
   G(53,53,53)=G(53,52,51)=121.

Every q=1..60 face was tested, i.e. all39710 nonempty tails of height<=3,width<=60. The above q45 andq53 are the only diagonal-max failures in this range; the listed four off-diagonal repetitions are the complete list of unique-occurrence failures. This is a small independent recurrence experiment, not a large solver run.

These are NOT counterexamples to four-row opening uniqueness. For example (100,45,42,41) is not an opening child of the100x4 rectangle. They show precisely why the three-row proof's diagonal maximality and face distinctness cannot be assumed in a four-row proof.

Reproduction (uses the independent F in /tmp/chomp-saturation-probe.py):

    exec(open('/tmp/chomp-saturation-probe.py').read().split('sat=[]')[0])
    for T in [(45,45,45),(45,44,44),(45,42,41),(45,43,42),(45,44,43),
              (53,53,53),(53,52,52),(53,52,51)]:
        print(T,F(T))

A proof still needs an invariant specific to the opening boundary A/B/C. A statement about the full2D completion face is too strong. No valid infinite descent eliminating the remaining fork replies has been found.

## Quantitative common-child theorem

Let R have H positive rows. Suppose two distinct winning bites alpha,beta both have positive retained column, so the bites and their common child D preserve height. Their P targets force alpha,beta to be incomparable, hence on different rows. D is N, and every winning reply must be incomparable with both source bites as proved above. In particular it cannot be on either of their rows. Within any remaining row, two different retained lengths produce directly related child profiles, so at most one reply on that row can be winning. Therefore

    1 <= number_of_winning_replies(D) <= H-2.

For three rows this forces exactly one reply; for four rows it leaves one or two. This is an elementary proved consequence, not a proof of rectangular opening uniqueness and not a priority claim. The proof uses only legal moves, not numerical evidence.

The bound2 cannot be improved to1 for general four-row profiles, even with both original bites interior. Take R=(9,5,5,3), alpha=(1,4), beta=(3,2). The targets(9,4,4,3) and(9,5,5,2) are P. Their common child D=(9,4,4,2) has two winning replies (0,7) and(2,3), leading to P(7,4,4,2) and P(9,4,3,2). R is not a rectangle, so this is not a counterexample to the conjecture. It proves that a successful strengthening must exploit the rectangular starting shape.

`python3 experiments/check_four_reply_bound.py` checks3,829 qualifying winning-bite pairs over all profiles fitting4x20, and finds the tight examples. This finite check supplements, rather than substitutes for, the proof.
