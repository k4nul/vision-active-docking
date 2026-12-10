# Development runbook

AGENTS.md is the sole normative rule source. This file is a technical runbook, not a second rule file.

- Pi target: `ssh rpi-docking`; see [Pi runbook](RPI_TESTING.md) and [hardware design](HARDWARE_DESIGN.md).
- Active gates: HW-P0–HW-P6; legacy Arduino P0–P9 remains for regression only.
- Non-actuating baseline from repository root:

```bash
python -m pytest -q
python -m tools.integration_dry_run
```

See [handoff](../handoff.md) for current state. Preserve verified raw evidence under `logs/raw/`; local bulky captures remain ignored.
