# 4×n Chomp literature check (2026-12-03)

## Answer boundary

I found no primary-source theorem giving a general winning-first-move formula or proving unique winning first moves for EVERY 4×n rectangle, and no verified 4×n rectangular counterexample to uniqueness. This is a bounded literature search, NOT proof that no such result exists. Appropriate wording: "調べた一次資料では4×n全体の初手公式・一意性の証明は確認できない。Garg2026はその解決を与えていない。"

Distinguish:
- all rectangles are N by strategy stealing;
- at most one last-row length for a FIXED prefix;
- uniqueness of the winning opening move of a RECTANGLE.
These are different statements. The second cannot establish the third.

## Primary sources

- Brouwer, Horváth, Molnár-Sáska, Szabó, On three-rowed Chomp, INTEGERS 5 (2005), G07, §7.1:
  https://www2.math.ethz.ch/EMIS/journals/INTEGERS/papers/fg7/fg7.pdf
  Records unique openings for 4×5 and 4×6, and general rectangular nonuniqueness at 8×10. It does not prove the general 4×n case.
- Sheiner, Unique Winning Opening Move in Three-Row Chomp, arXiv v2 2026-06-09:
  https://arxiv.org/abs/2605.23837
  Claims uniqueness for all 3×n rectangles; it is not a 4×n result. Journal publication was not established from the arXiv entry.
- Sun, Improvements on Chomp, INTEGERS 2 (2002), G01:
  https://ftp.gwdg.de/pub/misc/EMIS/journals/INTEGERS/papers/cg1/cg1.pdf
  Explicit special shape formulas, not all four-row shapes or all 4×n openings.
- Byrnes, Poset Game Periodicity, INTEGERS 3 (2003), G03:
  https://math.colgate.edu/~integers/dg3/dg3.pdf
  Fixed finite core and two growing chains; eventual periodicity does not by itself supply a uniform formula when every rectangular dimension/core also grows.

## Garg v2: usable and unusable content

https://arxiv.org/html/2604.25952v2

The manuscript gives a valid elementary prefix-injectivity lemma, but its suffix-projection Remark 1 contradicts the same P-to-P argument. Its period-112 discussion is a statistical conjecture (79% classifier accuracy), not an exact periodic classifier. The fitted quadratic with freely estimated sum/product coefficients provides no algebraic constraint: ANY two numbers x,y are roots of z²-(x+y)z+xy. Reported statistics and computed P catalogs require independent verification before pruning. There is no general 4×n opening theorem here.

## Self-contained mathematical objections (our deductions)

1. If a1<a2 and both (a1,b,c,d),(a2,b,c,d) are valid row profiles, a first-row bite to retained width a1 preserves b,c,d since b<=a1. Hence a legal P-to-P move would exist. So the suffix projection (b,c,d) is ALSO injective on P positions. Remark 1's contrary claim is false under the paper's own row notation.

2. Literal universal extension for sufficiently large first row is impossible. Fix b,c. There are only c+1 possible d values, and for each fixed (b,c,d) at most one valid first-row completion a. Therefore only finitely many a can extend that b,c. Concrete positive example: b=c=1 gives only a=3,d=0 (the known three-row P (3,1,1)), or a=4,d=1 (balanced hook (4,1,1,1)). For every a>=5, no d exists. Thus the "large a" existence question needs different quantifiers/domain before it can be an open conjecture.

3. Prefix injection does not recursively solve k-row Chomp from (k-1)-row outcomes: it supplies no efficient method to determine which prefixes admit a completion or to locate it. Even existence plus uniqueness alone is a relation specification, not a constructive algorithm.

4. Two correct source P-position lists can have equal counts without equal contents. The manuscript reports matching per-a counts for its two solvers; that is weaker than bytewise/canonical full-catalog equality.

No new large computation, benchmark, or repository edit was performed for this review.
