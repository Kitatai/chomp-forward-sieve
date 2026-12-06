[日本語](README.ja.md)

# Chomp: preliminary computational results

This personal project studies winning first moves in rectangular Chomp. It derives from [Kitatai/chomp-memoized-search](https://github.com/Kitatai/chomp-memoized-search). The forward-sieve algorithm and several concrete designs are based on George Yancey's [chomp-fast](https://github.com/georgeyanceyjr-hash/chomp-fast), whose documentation and source code were directly consulted. [Detailed attribution](docs/attribution.md).

The code, mathematical arguments and reported results may contain errors despite verification. Accuracy is not guaranteed; corrections are welcome.

<!-- BEGIN CHOMP RESULTS -->

## Preliminary findings

**1,496 of 3,600 board sizes** are recorded in the 60×60 view, including transposes. Square boards n×n with n≥2 are shown with one winning first move by the known theorem (1×1 is losing). Other unresolved cells remain gray.

**The 21×22 run completed with measured peak RSS of 34.47 GB.**

![Number of winning first moves by Chomp board size](results/atlas/winning-openings.png)

The dashed line marks an estimated ≤24 hours per board within a 40 GiB memory budget (45 GB OS limit). This conservative extrapolation from measured runs and segment counts is not a completion guarantee. Runtime estimates are especially uncertain for wide boards.

Our winning-opening counts agree with [Padhi (2026), arXiv:2608.11290v2](https://arxiv.org/abs/2608.11290v2) on 842 jointly covered boards. All opening coordinates also agree for the 19 shared tabulated cases, including 10×42. [Scope and reproduction](docs/padhi-comparison.md).

### Completed large-board runs

|Board (height × width)|Winning first moves `(row,column)`|Wall time h:mm:ss|Measured peak memory|
|---|---|---:|---:|
|20×21|`(8,8)`|00:24:39|17.23 GB|
|19×22|`(6,13), (7,9)`|00:57:08*|8.40 GB|
|20×22|`(4,4)`|01:25:23|17.23 GB|
|21×22|`(2,2)`|02:32:39|34.47 GB|

One run per board, one worker, all subrectangle opening lists output. Memory is measured peak RSS (GB = 10⁹ B). *The 19×22 wall time includes a pause for separate measurements.

[Conditions and validation scope](docs/results.md) · [Source records](results/atlas/results.json).

All coordinates below are **zero-based `(row,column)`**; `(0,0)` is poison. Dimensions are height × width. Transposed moves exchange row and column. The lists include all recorded sizes, including widths beyond the 60×60 figure; they are not an exhaustive classification of all board sizes.

### Chomp boards with 2 winning first moves: 42 sizes up to transposition

|Board|All winning first moves|Transposed board|All transposed winning first moves|
|---|---|---|---|
|6×13|`(3,11), (4,8)`|13×6|`(8,4), (11,3)`|
|6×93|`(1,51), (2,38)`|93×6|`(38,2), (51,1)`|
|7×29|`(5,24), (6,19)`|29×7|`(19,6), (24,5)`|
|7×30|`(3,20), (4,19)`|30×7|`(19,4), (20,3)`|
|7×57|`(2,41), (3,25)`|57×7|`(25,3), (41,2)`|
|7×143|`(4,110), (5,109)`|143×7|`(109,5), (110,4)`|
|8×10|`(3,8), (4,5)`|10×8|`(5,4), (8,3)`|
|8×22|`(1,8), (2,6)`|22×8|`(6,2), (8,1)`|
|8×23|`(6,17), (7,15)`|23×8|`(15,7), (17,6)`|
|8×73|`(5,65), (6,56)`|73×8|`(56,6), (65,5)`|
|8×83|`(5,54), (6,47)`|83×8|`(47,6), (54,5)`|
|8×89|`(3,39), (4,34)`|89×8|`(34,4), (39,3)`|
|8×101|`(3,55), (4,53)`|101×8|`(53,4), (55,3)`|
|9×10|`(6,7), (8,4)`|10×9|`(4,8), (7,6)`|
|9×26|`(1,10), (3,9)`|26×9|`(9,3), (10,1)`|
|10×14|`(4,12), (6,8)`|14×10|`(8,6), (12,4)`|
|10×29|`(5,15), (7,11)`|29×10|`(11,7), (15,5)`|
|10×33|`(6,22), (8,17)`|33×10|`(17,8), (22,6)`|
|10×35|`(6,23), (7,20)`|35×10|`(20,7), (23,6)`|
|11×18|`(8,16), (9,15)`|18×11|`(15,9), (16,8)`|
|11×20|`(2,4), (4,2)`|20×11|`(2,4), (4,2)`|
|11×25|`(3,18), (5,6)`|25×11|`(6,5), (18,3)`|
|11×33|`(3,17), (4,14)`|33×11|`(14,4), (17,3)`|
|11×37|`(1,20), (2,8)`|37×11|`(8,2), (20,1)`|
|11×54|`(5,35), (9,30)`|54×11|`(30,9), (35,5)`|
|12×13|`(9,10), (10,8)`|13×12|`(8,10), (10,9)`|
|12×20|`(5,10), (10,3)`|20×12|`(3,10), (10,5)`|
|12×24|`(7,19), (8,16)`|24×12|`(16,8), (19,7)`|
|12×45|`(5,22), (7,17)`|45×12|`(17,7), (22,5)`|
|13×16|`(4,5), (10,4)`|16×13|`(4,10), (5,4)`|
|13×20|`(9,18), (10,15)`|20×13|`(15,10), (18,9)`|
|13×22|`(6,11), (7,8)`|22×13|`(8,7), (11,6)`|
|13×26|`(9,22), (10,18)`|26×13|`(18,10), (22,9)`|
|13×31|`(1,13), (3,8)`|31×13|`(8,3), (13,1)`|
|13×36|`(7,23), (11,22)`|36×13|`(22,11), (23,7)`|
|14×16|`(2,11), (8,9)`|16×14|`(9,8), (11,2)`|
|14×23|`(5,13), (6,11)`|23×14|`(11,6), (13,5)`|
|15×29|`(9,24), (13,16)`|29×15|`(16,13), (24,9)`|
|15×30|`(4,9), (5,8)`|30×15|`(8,5), (9,4)`|
|17×23|`(9,20), (10,13)`|23×17|`(13,10), (20,9)`|
|19×22|`(6,13), (7,9)`|22×19|`(9,7), (13,6)`|
|19×24|`(14,20), (16,13)`|24×19|`(13,16), (20,14)`|

### Chomp boards with 3 winning first moves: 1 sizes up to transposition

|Board|All winning first moves|Transposed board|All transposed winning first moves|
|---|---|---|---|
|10×42|`(4,35), (6,29), (7,25)`|42×10|`(25,7), (29,6), (35,4)`|

[Full-resolution PNG](results/atlas/winning-openings.png) · [SVG](results/atlas/winning-openings.svg) · [JSON](results/atlas/results.json).

<!-- END CHOMP RESULTS -->

## Code, methods and sources

[Build and usage](docs/usage.md) · [Implementation, proofs and research notes](docs/README.md) · [Algorithm attribution](docs/attribution.md) · [Survey operations](docs/operations.ja.md) · [License](LICENSE).
