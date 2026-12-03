# Interior-deficit upper bound candidate — NOT PROVED

For a nonempty tail T define n=|T|, s=max(T), h=height(T), I=n-s-h+1 (cells outside its first row and first column), and δ=n+1-F(T).

Conjecture: I<=4δ, equivalently

F(T)<=n+1-ceil(I/4).

This would be a genuinely broad improvement over the known n+1 upper bound: it applies to every tail and grows stronger with interior area. It is not justified by the finite evidence and MUST NOT be used for pruning yet.

Checks, all without counterexample:

* All48620 tails in9x9, independent positive-mex/absorption recurrence.
* All39710 nonempty tails of height<=3,width<=60 (count sum_{h=1}^3 C(59+h,h)=39710), same independent recurrence; no completion-width cap.
* All135750 nonempty tails of height<=4,width<=40, same independent recurrence.
* All812330 P positions from the existing8x32 reference catalog, taking their actual tail and completion width.

The minimum observed ratio δ/I is1/4, at tails (5,5) and (4,3,3). For instance F(5,5)=10, n10, δ1,I4. Hence a coefficient strictly below4 would fail.

The stronger I<=2δ is rejected by those exact examples. Other examples include P (11,4,4,4): tail n12, F11, δ2,I6.

The bounded-deletion lemma nearly suggests an induction but does NOT prove the conjecture: if the witness deletes r>=2 cells then I increases by at most r while δ increases by r-1, which preserves a4δ bound. However r=1 permits I to increase with δ unchanged; unbounded runs of such single-corner transitions are the unresolved case. No general exclusion of long runs has been found.

In terms of a P board with area A,width w,height h,second row s, the conjectural inequality is 7w<=3A+s+h+2. This translation is also conjectural.
