# Survey service

Use `python3 scripts/manage_survey.py start|stop|status` from the repository root. It creates the transient user unit `chomp-survey.service` with paths derived from the checkout, so it does not assume a username or installation directory.

The survey runs one job at a time with `Nice=19`, `CPUQuota=100%`, `MemoryMax=45000000000`, `OOMPolicy=stop` and `KillMode=control-group`. The planner budgets 40 GiB; each attempt is limited to 24 hours. No automatic restart loop retries a failed mathematical check.

`runs/bin/` holds frozen executables, `runs/sequence/` the queue and per-attempt records, and `runs/survey/` exact completed records and solver logs. Public files live only in `results/atlas/`. See [operations](../docs/operations.ja.md).
