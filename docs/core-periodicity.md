# Fixed-core arm completion: finite-state certificate

This is an implementation-oriented specialization of known poset-game periodicity, NOT a priority claim. A research-only certificate generator is now in `scripts/certify_core_period.py`; the default solver is unchanged and no runtime speedup is claimed.

## Primary reference and exact conditions

Steven Byrnes, *Poset Game Periodicity*, INTEGERS 3 (2003), G03. Received 2003-03-26, accepted 2003-11-20, published 2003-11-21.
https://math.colgate.edu/~integers/dg3/dg3.pdf

Two disjoint infinite chains C,D and a finite disjoint set A in a poset, with no c in C below a d in D. Positions A_(m,n) are obtained by truncating the two chains. For a fixed ordinary normal-play Grundy value k, either finitely many distinct positions have that value, or the solution curve n=f_(A,k)(m) has eventually periodic f(m)-m (main theorem, p12).

Lemma 4 characterizes finite values Q(A). Lemma 5 bounds |f(m)-m| by |A|+k in the nonfinite case. Lemmas 6-9 first impose the extra condition that each a in A is either below all C or incomparable to all C, and likewise D. Lemma 8 requires m >= |A|+k+max(|A|+k,W(A,k)). Its finite history is a set of earlier solution offsets in [-|A|-k,|A|+k-1]; smaller-core/Grundy input sequences supply a periodic forcing. Lemma 9 includes that forcing phase in the state. There are <= 4^(|A|+k)*p states when lower-input period is p. The general theorem moves finitely many initial chain elements into A to achieve the extra condition. Thus the crude state count is not a uniform practical onset bound in the original coordinates.

For Chomp remove the poison from the poset (ordinary normal play then represents poisoned Chomp). Fix a finite base and extend its top row rightwards and its left column downwards. The two arms are incomparable. No remaining base element lies below both entire arms: only the removed poison could do so. Hence Lemma 4 excludes 0 from Q(A). This applies to the P-curve, not by equating completion F with an ordinary normal-play Grundy value. The latter equality is false in general.

## Cleaner self-contained specialization in repository notation

Let A=(a_1,...,a_r), nonincreasing, every a_i>=2, be a finite core. Let B=sum a_i, d=B-r=sum(a_i-1), and s=a_1. Empty core is allowed separately. Let h>=r be total tail height, and define

    G_A(h)=F(A,1^(h-r)),   delta_A(h)=G_A(h)-h.

Here F is the clipped poisoned-Chomp first-row completion already proved in docs. Total height h, rather than number of ones c, is essential: all positive core bites preserve h, including those replacing some core rows by ones.

### Uniform band, even when completion clips A

The usual completion size bound gives G<=B+(h-r)+1=h+d+1.
The actual P profile is (p,min(p,a_1),...,min(p,a_r),1^(h-r)), with positive p=G. It has height h+1 and area p+(h-r)+sum min(p,a_i). The transposed area bound gives

    p+(h-r)+sum min(p,a_i) >= 2h+1,
    p >= h+r+1-B = h+1-d.

Thus for EVERY h>=r,

    1-d <= delta_A(h) <= 1+d.

For the empty core d=r=0, G_empty(h)=h+1, delta_empty=1.

### Complete core transition set

A bite in core row i (zero based) to retained length k<a_i has:
* k=0: tail is the fixed prefix A[:i], with no appended ones. Its completion is a constant z_i=F(A[:i]); include i=0 and F(empty)=1.
* k>=1: tail has the SAME total height h. Replace a_j for j>=i by min(a_j,k), then remove rows that became 1 from the core description, retaining them as ones. The resulting core A' is proper and has d'<d. Include all distinct A' in D_A.
* A bite in the ones suffix leaves the same core A with some total height j in [r,h-1].

This list includes every legal tail bite, with harmless duplicates removed.

### Onset where the simple recurrence is exact

Let Z_A={F(A[:i]):0<=i<r}. For nonempty A define

    H_A=max(r, s+d-1, d+max Z_A).

For h>=H_A, the minimum band candidate h+1-d is >=s and strictly exceeds all constants in Z_A. The maximum-truncated tail Tminus also has height h and core excess d_minus<=d. Its completion is >=h+1-d_minus>=s, so the absorption branch does not apply. Therefore F is positive mex of exactly the listed tail completions. Constants Z_A can be omitted inside the candidate band, and the true mex is guaranteed by the uniform band to lie inside it.

Define the finite history state

    S_A(h) = {G_A(j)-h : r<=j<h} intersect [1-d,d].

Terms j<h-2d cannot contribute: G_A(j)<=j+d+1<h+1-d. Hence this state depends on only the most recent 2d heights (but a SET is enough, no sequence or multiplicities). The interval has 2d integer positions and can be encoded by a bit mask.

The exact recurrence is

    delta_A(h) = min( [1-d,1+d]
                      minus (S_A(h) union {delta_Q(h):Q in D_A}) ).

Its exact transition is

    S_A(h+1) = ((S_A(h) union {delta_A(h)}) - 1) intersect [1-d,d].

Values previously outside the lower boundary can never reenter because offsets only decrease. Values of earlier heights cannot exceed d. Thus the update loses no relevant information.

### General finite-state theorem and certificate

Let K be the finite closure of a target core under D, including empty. Choose H>=max_{A in K} H_A. Compute exact finite prefixes through H and initialize every S_A(H). At each step calculate delta_A(h) in increasing d order, so every needed proper subcore output is already available at the SAME h. Then update all S states.

The JOINT state Sigma(h)=(S_A(h):A in K, A nonempty) evolves deterministically, without an external phase. It has at most

    2^(2*sum_{A in K} d_A)

possible values. Consequently it eventually repeats. If an exact comparison finds Sigma(h0)=Sigma(h1), h1>h0>=H, the recurrence proves equality of every subsequent joint state and offset vector by induction. For P=h1-h0:

    G_A(h+P)=G_A(h)+P  for every h>=h0, A in K.

Equivalently, F(A,1^(c+P))=F(A,1^c)+P beyond c=h0-r. This is an eventual ADDITIVE periodicity theorem, with a finite mechanically checkable certificate, for ANY fixed core A.

Do not compare only a target core's S: its smaller-core inputs may be in different phases. Either compare the full joint state as above, or compare target S plus a PROVED joint period phase of all subcore input sequences, exactly as in Byrnes' proof. Hash collisions are not certificates: compare full states.

A verifier can independently enumerate D_A, prove/check the finite prefix by ordinary game recursion, reconstruct S at h0/h1, and verify the exact state equality and threshold assumptions. There is no need to trust a guessed short period or a finite run of matching outputs.

## Relation to default forward sieve

This does not instantly remove most work. For a HxW bounded board, tails with few long arms and nearly full cores may never reach H_A; the theoretical joint-state bound is enormous. A safe first prototype should choose a small reachable-core closure, obtain an exact certificate, and expose a classifier with an explicit certified domain and fallback.

A certified core can supply P/N queries for all arm lengths in its certified range. To save whole bitmap scans, a new compressed core-family processing layout is needed. Merely checking the theorem after decoding every current P may only replace work with extra branches. P-family injection must propagate EVERY omitted P to still-unsolved families; skipped N positions may be omitted only if no later API/catalog representation requires their explicit bits. Full-catalog comparisons and all query modes must be maintained.

The natural structural quotient fixes the interior after removing the first row and column, then represents its two arm lengths by a certified curve instead of a 2-D P/N grid. This is broader than any one small periodic family but is a research engine change; no runtime or memory speedup has been measured.

## Reproducible prototype

Run `python3 scripts/certify_core_period.py --core 4,4 --ones 1000000000000`. The implementation uses all componentwise Ferrers subcores (a safe superset of the required closure), a conservative threshold H=R+2D+2, and exact tuple comparisons of their history sets. Initialization and the finite trajectory are checked against an independent all-child clipped-completion recursion. Two more periods plus ten heights are also checked after the repeated state. The proof above, rather than the extra finite checks, justifies the infinite extension.

For core `(4,4)`, ten subcores repeat jointly at heights16 and28, certifying period12 and F(4,4,1^10^12)=1000000000006. Its root output happens to have a smaller period6 in this certified range; period12 is a valid joint period, not a claimed minimal root period. JSON output records the state and root offsets. For `(3,3,3)`, the separate checked-in JSON records another certificate. Neither is a benchmark.

This is a fixed-core result, not a polynomial-time algorithm for arbitrary Chomp. The core closure and theoretical state count can be very large. At bounded board dimensions many cores may not reach the certified onset. Integration into the default engine requires avoiding work at the family level, not adding another test to every decoded profile.

Additional screen: all 69 nonempty cores with rows2..5 and height<=4 were processed through height200 or their first joint-state repetition. 57 were certified (largest joint period72); 12 did not repeat within that cap. All computed transitions passed independent recurrence checks. In particular `(5,5,5)` and `(4,4,4,4)` did not certify by height200. Lack of a short certificate is not a counterexample to the theorem.
