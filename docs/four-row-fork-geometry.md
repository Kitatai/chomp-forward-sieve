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
