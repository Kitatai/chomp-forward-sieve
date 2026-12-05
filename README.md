[日本語](README.ja.md)

# Chomp: preliminary computational results

This personal project studies winning first moves in rectangular Chomp. It derives from [Kitatai/chomp-memoized-search](https://github.com/Kitatai/chomp-memoized-search). The forward-sieve algorithm and several concrete designs are based on George Yancey's [chomp-fast](https://github.com/georgeyanceyjr-hash/chomp-fast), whose documentation and source code were directly consulted. [Detailed attribution](docs/attribution.md).

The code, mathematical arguments and reported results may contain errors despite verification. Accuracy is not guaranteed; corrections are welcome.

<!-- BEGIN CHOMP RESULTS -->

## Preliminary findings

Completed-result snapshot: **2026-12-05 00:22:17 UTC**. **1,390 of 3,600 board sizes** are recorded in the 60×60 view, including transposes. Gray cells remain unresolved.

**The 21×22 run completed with measured peak RSS of 34.47 GB.**

![Number of winning first moves by Chomp board size](results/preliminary-20261205/porcelain-60x60-full.png)

### Completed large-board runs

|Board (height × width)|Winning first moves `(row,column)`|Wall time h:mm:ss|Measured peak memory|
|---|---|---:|---:|
|20×21 (20x21)|`(8,8)`|00:24:39|17.23 GB|
|19×22 (19x22)|`(6,13), (7,9)`|00:57:08*|8.40 GB|
|20×22 (20x22)|`(4,4)`|01:25:23|17.23 GB|
|21×22 (21x22)|`(2,2)`|02:32:39|34.47 GB|

One run per board, one worker, all subrectangle opening lists output. Memory is measured peak RSS (GB = 10⁹ B). *The 19×22 wall time includes a pause for separate measurements.

[Conditions and validation scope](docs/preliminary-results-20261205.md) · [Source records](results/preliminary-20261205/results.json).

All coordinates below are **zero-based `(row,column)`**; `(0,0)` is poison. Dimensions are height × width. Transposed moves exchange row and column. These are currently recorded examples, not an exhaustive classification of all board sizes.

### Chomp boards with 2 winning first moves: 32 sizes up to transposition

|Board|All winning first moves|Transposed board|All transposed winning first moves|
|---|---|---|---|
|6×13 (6x13)|`(3,11), (4,8)`|13×6 (13x6)|`(8,4), (11,3)`|
|7×29 (7x29)|`(5,24), (6,19)`|29×7 (29x7)|`(19,6), (24,5)`|
|7×30 (7x30)|`(3,20), (4,19)`|30×7 (30x7)|`(19,4), (20,3)`|
|8×10 (8x10)|`(3,8), (4,5)`|10×8 (10x8)|`(5,4), (8,3)`|
|8×22 (8x22)|`(1,8), (2,6)`|22×8 (22x8)|`(6,2), (8,1)`|
|8×23 (8x23)|`(6,17), (7,15)`|23×8 (23x8)|`(15,7), (17,6)`|
|9×10 (9x10)|`(6,7), (8,4)`|10×9 (10x9)|`(4,8), (7,6)`|
|9×26 (9x26)|`(1,10), (3,9)`|26×9 (26x9)|`(9,3), (10,1)`|
|10×14 (10x14)|`(4,12), (6,8)`|14×10 (14x10)|`(8,6), (12,4)`|
|10×29 (10x29)|`(5,15), (7,11)`|29×10 (29x10)|`(11,7), (15,5)`|
|10×33 (10x33)|`(6,22), (8,17)`|33×10 (33x10)|`(17,8), (22,6)`|
|10×35 (10x35)|`(6,23), (7,20)`|35×10 (35x10)|`(20,7), (23,6)`|
|11×18 (11x18)|`(8,16), (9,15)`|18×11 (18x11)|`(15,9), (16,8)`|
|11×20 (11x20)|`(2,4), (4,2)`|20×11 (20x11)|`(2,4), (4,2)`|
|11×25 (11x25)|`(3,18), (5,6)`|25×11 (25x11)|`(6,5), (18,3)`|
|11×33 (11x33)|`(3,17), (4,14)`|33×11 (33x11)|`(14,4), (17,3)`|
|11×37 (11x37)|`(1,20), (2,8)`|37×11 (37x11)|`(8,2), (20,1)`|
|12×13 (12x13)|`(9,10), (10,8)`|13×12 (13x12)|`(8,10), (10,9)`|
|12×20 (12x20)|`(5,10), (10,3)`|20×12 (20x12)|`(3,10), (10,5)`|
|12×24 (12x24)|`(7,19), (8,16)`|24×12 (24x12)|`(16,8), (19,7)`|
|13×16 (13x16)|`(4,5), (10,4)`|16×13 (16x13)|`(4,10), (5,4)`|
|13×20 (13x20)|`(9,18), (10,15)`|20×13 (20x13)|`(15,10), (18,9)`|
|13×22 (13x22)|`(6,11), (7,8)`|22×13 (22x13)|`(8,7), (11,6)`|
|13×26 (13x26)|`(9,22), (10,18)`|26×13 (26x13)|`(18,10), (22,9)`|
|13×31 (13x31)|`(1,13), (3,8)`|31×13 (31x13)|`(8,3), (13,1)`|
|13×36 (13x36)|`(7,23), (11,22)`|36×13 (36x13)|`(22,11), (23,7)`|
|14×16 (14x16)|`(2,11), (8,9)`|16×14 (16x14)|`(9,8), (11,2)`|
|14×23 (14x23)|`(5,13), (6,11)`|23×14 (23x14)|`(11,6), (13,5)`|
|15×29 (15x29)|`(9,24), (13,16)`|29×15 (29x15)|`(16,13), (24,9)`|
|15×30 (15x30)|`(4,9), (5,8)`|30×15 (30x15)|`(8,5), (9,4)`|
|17×23 (17x23)|`(9,20), (10,13)`|23×17 (23x17)|`(13,10), (20,9)`|
|19×22 (19x22)|`(6,13), (7,9)`|22×19 (22x19)|`(9,7), (13,6)`|

### Chomp boards with 3 winning first moves: 1 sizes up to transposition

|Board|All winning first moves|Transposed board|All transposed winning first moves|
|---|---|---|---|
|10×42 (10x42)|`(4,35), (6,29), (7,25)`|42×10 (42x10)|`(25,7), (29,6), (35,4)`|

[Full-resolution PNG](results/preliminary-20261205/porcelain-60x60-full.png) · [SVG](results/preliminary-20261205/porcelain-60x60-full.svg) · [JSON](results/preliminary-20261205/results.json).

<!-- END CHOMP RESULTS -->

## Code, methods and sources

[Build and usage](docs/usage.md) · [Design, proofs and research notes](docs/README.md) · [Algorithm attribution](docs/attribution.md) · [Survey operations](docs/operations.ja.md) · [License](LICENSE).
