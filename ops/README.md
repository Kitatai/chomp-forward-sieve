# Service configurations

Current operational instructions are in [docs/operations.ja.md](../docs/operations.ja.md).

`chomp-survey-autopilot.service` is the **legacy** survey unit template. The active time-unlimited sequence uses the transient user service `chomp-unlimited-sequence.service`, which is separate. Do not install or enable the legacy template as a substitute for starting the current queue.

Runtime state and frozen binaries live under ignored `runs/`; published atlas artifacts live in `results/rectangles-20261203/`. Repository cleanup does not install services, restart experiments or change their limits.
