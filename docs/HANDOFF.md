# Project handoff

Start a Raspberry Pi test with `ssh rpi-docking` and follow the [Pi test runbook](RPI_TESTING.md). Read the [development rules](DEVELOPMENT.md) before changing code or running hardware checks.

## Current state

| Area | Evidence |
| --- | --- |
| Python core | Protocol, transport, decision and control are implemented. On 2026-11-26 the 72 unit tests passed on Windows with OpenCV 4 and PyYAML, and the synthetic observation-to-packet dry run passed. |
| ROS 2 on the Pi | The four `active_docking_interfaces` messages built on Pi 3. A local Jazzy publisher and subscriber exchanged a `FanCommand` with all duties at zero and `force_off=true`. |
| Vision | `core/vision.py` adds static-background tracking, track IDs, ArUco association and ambiguity flags. `core/camera.py` provides Picamera2, saved-frame and synthetic sources. Both passed on synthetic frames only. The Pi captured a 1280×720 image from its IMX708 camera on 2026-11-11. |
| Actuation | `core/pca9685.py` and `core/actuator.py` implement the PCA9685 backend with explicit enable, read-back, max-duty fault and a 300 ms command timeout. They are tested against a simulated PCA9685 only. Physical HW-P0–HW-P6 acceptance is pending. The Arduino firmware and Serial tools remain for the legacy prototype. |
| Runtime | `tools/live_dock.py` runs camera → vision → decision → control → PCA9685 on the Pi host. It defaults to a non-actuating sink. The ROS nodes and launch files are still pending. |
| Pi tools | `hw_preflight`, `pca9685_check`, `pca_fan_sweep`, `actuator_watchdog_check`, `camera_check` and `live_dock` are ready. They have not run on the Pi: SSH to `rpi-docking` timed out on 2026-11-26. |

## Work in this order

1. **Reproduce the Pi baseline first.** Connect over the pinned SSH alias, transfer the current revision, then run `./lab build` and `./lab verify` from the lab directory. On the host, install `python3-yaml` and `python3-opencv` if they are missing, then run `python3 -m tools.hw_preflight`.
2. **Start physical acceptance at HW-P0.** Identify the MOSFET module and fan connector, verify the external supply rating and physical cutoff, then follow steps 2–5 of the [bring-up tools](RPI_TESTING.md#pipca9685-bring-up-tools) with the fan supply OFF before powering one fan. Record the PWM frequency and start and hold duty in the configuration.
3. **Qualify real camera input.** Run `tools.camera_check` and `tools.live_dock --source picamera`, then review the tracking and marker logs against real drops. Record frame size, timestamps, rate and latency.
4. **Connect the actuator with outputs held OFF.** Run `tools.live_dock --actuator pca9685` without `--enable-output`. Port the same path into the planned ROS nodes. See the [architecture](ARCHITECTURE.md).
5. **Establish a closed-loop baseline before tuning.** Follow the [hardware gates](HARDWARE_DESIGN.md) in order. Use `--force-target ACCEPT` only for the supervised baseline. Tune detection, coordinates, dead zones and duty values against measured landing error after establishing a repeatable baseline.

After a Pi test, record the source revision, local edits, prototype gate, commands, result, and any hardware measurements or blockers here or in a linked test record. Update this handoff when the next action changes.
