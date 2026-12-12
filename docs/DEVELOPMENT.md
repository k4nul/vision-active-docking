# Development runbook

AGENTS.md is the sole normative rule source. This file is a technical runbook, not a second rule file.

- Pi target: `ssh rpi-docking`; see [Pi runbook](RPI_TESTING.md) and [hardware design](HARDWARE_DESIGN.md).
- Active gates: HW-P0–HW-P6; legacy Arduino P0–P9 remains for regression only.
- Non-actuating baseline from repository root:

```bash
python -m pytest -q
python -m tools.integration_dry_run
```

## ROS 2 Jazzy simulation

From the repository root, run the build and test in a subshell with local ROS discovery. The simulation uses synthetic camera frames and drives fake PCA9685 registers and publishes applied-output status.

```bash
(
    source /opt/ros/jazzy/setup.bash
    unset ROS_DISCOVERY_SERVER ROS_SUPER_CLIENT
    export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
    colcon build --base-paths interfaces ros --executor sequential
    colcon test --base-paths interfaces ros --packages-select active_docking_sim
    colcon test-result --verbose
)
```

To inspect the command changes, source `install/local_setup.bash` after the build and run `ros2 launch active_docking_sim synthetic.launch.py` in the same local-discovery environment. The launch accepts `marker_id:=-1` to generate frames without a marker.

The launch test suite also exercises hardware.launch.py with synthetic host camera frames and a fake host actuator. See [three-fan migration](THREE_FAN_MIGRATION.md) for IPC startup and physical gate restrictions.

See [handoff](../handoff.md) for current state. Preserve verified raw evidence under `logs/raw/`; local bulky captures remain ignored.
