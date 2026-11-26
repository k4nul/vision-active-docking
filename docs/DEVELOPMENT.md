# Development rules

## Hardware and test boundaries

- Use `ssh rpi-docking` for Raspberry Pi tests. Follow the [Pi test runbook](RPI_TESTING.md) and record evidence against the tested revision.
- Use the [HW-P0–HW-P6 gates](HARDWARE_DESIGN.md) in order for the Pi/PCA9685 target. Use the [P0–P9 prototype gates](PROTOTYPES.md) for the legacy workflow. Claim hardware validation only for gates measured on the target hardware.
- Require explicit operator enable for live actuation. Startup, STOP, invalid commands, watchdog expiry and faults must leave all fan outputs off. A reset or reconnect requires a fresh operator enable.
- The legacy Arduino firmware implements STOP and an MCU watchdog. The PCA9685 target requires a manual fan power cutoff and an independent watchdog/output-disable design before unattended use. See the [hardware design](HARDWARE_DESIGN.md).
- Protect positively verified objects first. Suppress REJECT airflow when tracking or association is uncertain.

## Commits

Use Conventional Commits in the form `type(scope): imperative summary`. From the repository root, run both checks before committing:

```bash
python -m pytest -q
python -m tools.integration_dry_run
```

Keep `.venv/`, `build/`, `install/`, `log/`, `.pytest_cache/`, `__pycache__/` and `captures/` local to the workstation or Pi.
