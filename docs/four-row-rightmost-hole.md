# Four-row audit of the three-row rightmost-hole method

Read-only, small exact counterexample checks only. No claim that four-row rectangle uniqueness is disproved.

Primary source: Erez Sheiner, Unique Winning Opening Move in Three-Row Chomp, arXiv:2605.23837v2, 2026-06-09, https://arxiv.org/html/2605.23837v2 . Its Lemmas 3.1/3.2 use a one-dimensional family of lower-row witnesses: each witness is distinct, its value at fixed q is distinct, and every further lower-row bite is again in the blocked set. Lemma 4.2 then propagates row starts and Proposition 4.3 separates the two opening types. None of these facts automatically extends from one lower coordinate to a two-row lower tail.

## Proven elementary reduction of the 4×n opening problem

The three possible non-boundary opening types leave

 A(n,a)=(n,a,a,a),
 B(n,b)=(n,n,b,b),
 C(n,c)=(n,n,n,c),   0<=a,b,c<n.

Each type contains at most one P target (two of the same type are directly related by a bite). At least one target exists for a nontrivial rectangle by strategy stealing. Direct P-to-P exclusions show:

- A and B can coexist only if b<a: if b>=a, B -> A by cutting its second row to a.
- A and C can coexist only if c<a: if c>=a, C -> A by cutting its second row to a.
- B and C can coexist only if c<b: if c>=b, C -> B by cutting its third row to b.

These are necessary ordering conditions, not complete cross-type exclusions. Their remaining descending-threshold cases are the genuine missing proof.

## Naive interval-blocking generalization is FALSE

Use repository clipped completion F. Fix the two-row lower tail R=(4,3), and let

 C_R(t)={F(t,U): U is obtained from R by ONE legal bite}.

The distinct U are (0,0),(1,1),(2,2),(3,3),(4,0),(4,1),(4,2). Zero trailing rows are omitted from F. The exact values in this order are

 t=7: 8,3,5,7,7,2,11
 t=8: 9,3,5,7,7,2,10
 t=9: 10,3,5,7,7,2,13.

Thus 10 is absent at q=7 and present for every intermediate t=8,9 below p=10. But 9 is absent at q=7. This violates the direct analogue of interval blocking, with max(R)=4<q=7<p=10.

The first broken proof step is closure: the set of one-bite children of a two-row lower tail need not be closed under further bites. For example (10,8,4,2) is P. Cutting row 2 to 7 leaves the N position (10,7,4,2), whose winning reply cuts row 3 to 3 and leaves P (10,7,3,2). But (3,2) is not a one-bite child of R=(4,3). Therefore absence of 10 from C_R(7) does not exclude that reply.

All 21 completion values above and nearby candidate widths were checked against independent ordinary P/N game recursion (410 cached game states).

## Enlarging to a hereditary blocked set also fails

Try the repair

 C*_R(t)={F(t,a,b):0<=a<=r, 0<=b<=min(a,s), (a,b)!=(r,s)}

for R=(r,s), i.e. ALL proper Ferrers subshapes, so further lower bites stay in the set.

Take R=(4,2), q=5, p=10. Exact sets:

 C*(5)={2,3,5,6,7,9}
 C*(6)={2,3,5,7,8,10}
 C*(7)={2,3,5,7,8,9,10}
 C*(8)={2,3,5,7,9,10,11}
 C*(9)={2,3,5,7,10,11,12}.

10 is absent at 5 and present at every t=6,7,8,9. Yet 8 is missing at 5, and F(5,4,2)=8>5 but <10. Hence even the full rightmost-hole conclusion fails, not only its interval-blocking intermediate lemma.

Witnesses for the value 10 at t=6,7,8,9 are respectively U=(4,0),(3,2),(2,0),(0,0). Their values back at q=5 are 9,7,7,6. The repeated 7 destroys the injection/bijection used in the three-row proof. The distinct P positions (7,5,3,2) and (7,5,2,0) do not have a legal direct bite between them, so elementary P-to-P exclusion cannot restore injectivity.

These 60 completion values (including original R) were checked at all candidate widths through each completion+1 by a separate P/N game recursion (392 cached states). These finite counterexamples refute the stated generalizations exactly; no asymptotic argument is involved.

## What remains hypothetical

A valid four-row proof would need a stronger condition specific to the A/B/C boundary surfaces, or a new multiplicity/capacity invariant accounting for witness collisions. Replacing the 1-D injection by an unproved Hall matching is not enough: the explicit collision above shows naive capacity 1 is false. Nor can an A/B/C exclusion be concluded from these counterexamples: the positions used here are not simultaneous opening targets of one rectangle.

Suggested next strict subgoals: prove A/B exclusion for b<a, A/C exclusion for c<a, and B/C exclusion for c<b, keeping them separate. Any proposed generalized hole lemma should be tested against both counterexamples before it is used. Failure of the general lemma is useful evidence to restrict the proof target, not a proof that 4×n has multiple winning openings.
