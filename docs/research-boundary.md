# Completion size-bound equality classification (proved candidate; priority unclaimed)

## Definitions and existing inputs

For a finite nonincreasing positive tail T, let S(p,T)=(p,min(p,t1),min(p,t2),...). F(T) is the unique positive p for which S(p,T) is P (previous player wins). This is a clipped completion, not a Sprague--Grundy value. Write |T| for its cell count, and mex+ for the smallest missing positive integer.

We use the completion recurrence and Size Lemma F(T)<=|T|+1 from [Huddleston–Shurman (2002), Theorem 5.1 and Corollary 5.2](https://library.slmath.org/books/Book42/files/huddleston.pdf). If s=max(T), first compute c=F(clip(T,s-1)); if c<s then F(T)=c (absorption), otherwise take mex+ of all tail-bite child completions.

The published two-column formula used here is C(a,b)=F(2^a,1^b): for even b it is b+floor(3(a+1)/2); for odd b it is b+1+min(floor(a/2),floor((b-1)/2)). See that paper's Eq. (9-1) and this repository's [derivation](completion-theorem.md). Related explicit families appear in [Sun (2002)](https://ftp.gwdg.de/pub/misc/EMIS/journals/INTEGERS/papers/cg1/cg1.pdf). These are existing inputs; priority for our concrete refinements is unconfirmed.


Let T be a finite nonincreasing tail, n=|T|, and F its unique clipped P completion. The known bound F(T)<=n+1 has equality exactly for:

* empty T;
* a single row (m), m>=1;
* a single column 1^b, b>=1;
* (2,1^{2k}), k>=0.

Repeated families overlap deliberately. This is a structural refinement derived from the existing completion theorem and the published two-column formula; a focused literature review found no explicit match, which does not establish priority.

## Key hereditary step

If F(T)=n+1 and n>0, absorption cannot apply: its value is <max(T)<=n. Hence F is the positive mex of the completion values of all tail-bite children. In particular some child U has F(U)=n. Every nonempty bite removes at least one cell; the known bound gives n=F(U)<=|U|+1<=n. Thus |U|=n-1 and F(U)=|U|+1. The move removed exactly one maximal corner, so T is obtained from a smaller equality tail by adding one Ferrers corner.

## A small hook lemma

Write H_b=(3,1^b). Then

F(H_0)=4, F(H_1)=2,
F(H_b)=b+1 for even b>=2,
F(H_b)=b+3 for odd b>=3.

For b=1, clipping to width2 gives F(2,1)=2 and absorption proves the value. For b>=2, clipping to width2 has completion b+3 (b even) or b+1 (b odd), both >=3, so absorption does not apply. The complete list of child completion values is

{1,b+2,C(1,b)} union {F(H_j):0<=j<b},

where C is the known two-column completion formula. The first three entries are bites in the first tail row at columns 0,1,2; the last set is a bite at column0 of a later row. (Other legal bites in those later length1 rows do not exist.) Here C(1,b)=b+3 for even b and b+1 for odd b. Positive mex, with the two base cases, proves the displayed formula by parity induction. In particular H_{2k}, k>=1, is never an equality tail: F=2k+1<2k+4=|H|+1.

## Induction classification

The displayed families attain equality directly from F((m))=m+1, F(1^b)=b+1 and C(1,2k)=2k+3.

By the hereditary step it suffices to inspect all one-corner extensions of these families:

1. Extending a row gives a longer row, or (m,1). For m>=3, the latter absorbs F(2,1)=2<m and is not equality; m=1 gives a column and m=2 is excluded by C(1,1).
2. Extending a column gives a longer column, or (2,1^b). The known C(1,b) attains |T|+1 exactly when b is even.
3. Extending (2,1^{2k}), k>=1, gives one of:
   * (2,1^{2k+1}), excluded by C;
   * (3,1^{2k}), excluded by the hook lemma;
   * (2,2,1^{2k-1}), excluded by C(2,2k-1)<=2k+1 < |T|+1=2k+4.

No other Ferrers corner can be added. This exhausts the induction.

## Original-board consequence

For a P profile a of width w and area A, if A=2w-1, then a must be one of:

* (1);
* (m+1,m), m>=1;
* (b+1,1^b), b>=1;
* (2k+3,2,1^{2k}), k>=0.

Conversely every displayed profile is P. Any other profile with A=2w-1 is N. Transposition supplies the analogous height-boundary statement. Therefore, outside these explicit families, the weak width bound improves by one unit to A>=2w (and likewise for height after checking the transposed families).

## Finite verification, not proof

* Independent Python completion recurrence evaluated all 6435 tails fitting 7x8 (including empty). Exactly the displayed families attained F=|T|+1 (17 nonempty tails; row widths limited to8, heights7).
* All 812330 P profiles in /tmp/chomp-reference-8x32.bin were scanned. Exactly41 attained A=2w-1; all41 match the classified families.
* In all6434 nonempty profiles fitting7x8,29 nonfamily boundary profiles are certified N;13 are not decided by the current early_judgment rules, using the unnormalized row orientation. Examples (6,3,2),(7,4,2),(8,5,2),(7,3,3),(8,4,3),(6,3,1,1).

Scripts: /tmp/chomp-saturation-probe.py, /tmp/chomp-equality-scan.py, /tmp/chomp-equality-count.py.

Reproducible independent recurrence checks: `python3 scripts/verify_research.py`. Earlier `/tmp` paths above record the exploratory provenance, not required dependencies.
