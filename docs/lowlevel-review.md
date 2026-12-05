# Low-level review and screening

Two sub-agents reviewed native code generation and memory behavior without editing or timing the repository. The parent subsequently screened isolated prototypes against the pinned chomp-fast binary and complete catalog equality. These are candidate assessments, not promised speedups.

## Findings

- GCC recursively expanded `extend_completion` into a 3,439-byte function with a 520-byte stack frame and additional caller-side spills. A local `noinline` experiment was reasonable, but it regressed the measured 8x32 case.
- The four-row packed decoder used scalar extraction. An SSE4.1 widening/store path with fallback was tested, but did not improve the 8x32 screen.
- Absorption-mask loads can safely be cached once per p-block/word intersection: newly introduced flags within the current p block affect only the P bit already removed from `eligible`. The main N bitmap must still be reloaded. Both reviewers checked this stronger invariant. The hoisted prototype did not show a reliable additional speed gain.
- Auxiliary-mask calloc and huge-page advice were tested on 10x32. They did not improve the screening result, so the vector allocation remains.
- `popcnt`, `tzcnt`, BMI2 shifts and `andn` are already emitted; division/modulo by 64 already becomes shifts. Blindly adding intrinsics there is not useful.
- Changing `source_` to byte storage saves only tens of bytes and weakens alias information. Flat binomial tables have limited capacity benefit and may add stride arithmetic. Neither was adopted.

## Measurements

GCC 13.3, `-O3 -DNDEBUG -march=native` and LTO, one worker, full canonical P output, same host and reference source. Every screened catalog matched completely.

8x32, five-repeat median seconds:

|chomp-fast|Current absorption default|Hoisted mask|Recursive noinline|SSE4.1 decode|
|---:|---:|---:|---:|---:|
|0.3491|0.1577|0.1570|0.1640|0.1634|

The hoist difference is too small to establish a dependable improvement here. Combined variants also failed to improve the screen.

10x32, exploratory single-run seconds (not statistical estimates):

|chomp-fast|Current absorption default|Hoisted mask|calloc auxiliary|calloc + huge advice|Hoist + calloc + huge|
|---:|---:|---:|---:|---:|---:|
|8.3650|3.5185|3.5367|3.5839|3.5784|3.5368|

No screened low-level prototype was retained in the default. The default absorption optimization itself has separate five-repeat matched evidence in [the main comparison](../results/research/chomp-absorption-comparison.json). [Raw low-level screening](../results/research/lowlevel-screening.json).
