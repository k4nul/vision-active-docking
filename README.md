# Vision-Based Active Docking System for Passive Objects

**Status: the Raspberry Pi 3 + PCA9685 hardware target is documented, but not powered or validated. The PCA9685 fan backend and Pi bring-up tools are implemented and tested in simulation only. Existing Arduino P0–P2 firmware and test utilities are legacy software prototypes. Full ROS 2 operation NOT yet verified.**

수동 낙하 물체를 카메라로 검출하고, ArUco/AprilTag 마커를 검증하여, 4개 DC 팬(N/S/E/W)의 횡풍으로 도킹 중심에 유도하거나 외곽으로 배출하는 시스템.

## Hardware / roles (target updated 2026-11-11)

- **Target:** Raspberry Pi 3 + **Camera Module 3 AF (CSI)** → **PCA9685 (I²C, 3.3 V logic)** → **four 3.3 V-input-compatible MOSFET drivers** → four inward-facing **5 V / 0.20 A, two-wire fans** (N/S/E/W).
- Frame: four wooden boards, approximately **50 × 5 × 2 cm** each, assembled into a square. Mount each fan near the middle of one side on an adjustable inward-facing bracket; **measure** actual inner opening and camera/FoV constraints.
- Separate regulated **5 V ≥3 A continuous** fan supply; Raspberry Pi uses its own suitable PSU. Fan supply ground and Pi/PCA9685/driver ground share a reference; **never power a fan from GPIO, PCA9685 PWM header, or MB102 breadboard rail module**.
- Raspberry Pi physical pins to PCA9685: **1→VCC (3.3 V), 3→SDA, 5→SCL, 6→GND**. Proposed fan channels: **CH0=N, CH1=S, CH2=E, CH3=W**. PCA9685 servo **V+ is not a PWM motor output**.
- **Not yet available/verified:** suitable MOSFET power channels, 5 V/3 A PSU, electrical fault cutoff/OE/watchdog solution, real fan force, frame/camera setup. Existing TD62783 source-driver example is not the selected power MOSFET solution.
- **Safety gap:** unlike the legacy Arduino 300 ms watchdog, the PCA9685 can keep its last output if the Pi stalls. A hardware power cutoff is mandatory for manual tests; independent watchdog/disable is needed before unattended operation.
- **Read [Hardware design](docs/HARDWARE_DESIGN.md)** for wiring, BOM, safety and HW-P0–HW-P6 experiments. `config/hardware-rpi-pca9685.yaml` holds the candidate values loaded by the Pi tools.

### Legacy Arduino implementation — not connected to new hardware

- `firmware/active_docking/active_docking.ino`, `tools.fan_sweep`, `tools.serial_smoke` and `config/docking.yaml` currently target **Arduino UNO R3 / classic Nano** using D3/D9/D10/D11 PWM and USB Serial.
- They remain for regression/prototype preservation; do **not** run their hardware commands expecting PCA9685 outputs. Use the [Pi/PCA9685 bring-up tools](docs/RPI_TESTING.md#pipca9685-bring-up-tools) for the new hardware.

## Implemented

| Phase | Scope | Status |
| --- | --- | --- |
| P0 | Single fan PWM sweep | Host tool + firmware; bench validation pending |
| P1 | Sequential four-fan PWM | Host tool + firmware; bench validation pending |
| P2 | Pi/PC↔Arduino Serial (XOR, ACK, ARM/STOP, watchdog) | Host tool + firmware; bench validation pending |
| P3 | Pi Camera capture | Standalone smoke script; Pi hardware validation pending |
| P4 | Static-background contour tracking | Image-pair smoke script; real-drop validation pending |
| P5 | ArUco ID detection | Still-image smoke script; motion validation pending |
| P6 | Target error → single-fan duty | Pure Python controller + unit tests |
| P7 | Physical closed-loop docking | NOT implemented |
| P8 | Live ACCEPT / REJECT | Decision-core simulation only; NOT ROS-integrated |
| P9 | SAFE_ACCEPT / fail-safe | Decision-core simulation + MCU watchdog; NOT full-system verified |

## Quick start: on PC, no hardware

Python 3.10+ recommended.

    python -m pip install "pytest>=8,<10" "pyyaml>=6" numpy "opencv-contrib-python-headless>=4.8,<5"
    python -m pytest -q
    python -m tools.control_demo
    python -m tools.integration_dry_run

The core/ directory is ROS-independent. None of these commands energizes fans.

With `numpy`, `opencv-contrib-python` and `pyyaml` installed, the Pi tools also run against a simulated PCA9685 and a synthetic camera:

    python -m tools.actuator_watchdog_check --fake --enable-output
    python -m tools.live_dock --source synthetic --actuator pca9685 --fake --enable-output

## Build the ROS 2 message interfaces

From the repository root, with ROS 2 Jazzy and colcon available:

    source /opt/ros/jazzy/setup.bash
    colcon build --base-paths interfaces --executor sequential
    source install/local_setup.bash
    ros2 interface show active_docking_interfaces/msg/FanCommand

The package generates the message types used by the planned docking nodes.

## P0/P1: Bench bring-up

1. Inspect MOSFET driver, diode/transient protection as appropriate to the fan, external supply, current and **mechanical containment**. Provide an accessible hardware power cutoff.
2. Initially test PWM GPIO without fan power (LED with proper resistor / scope / meter).
3. Upload firmware/active_docking/active_docking.ino to UNO R3 or classic Nano.
4. Install pyserial and inspect serial port (prefer /dev/serial/by-id/...).

    python -m pip install "pyserial>=3.5,<4"
    python -m tools.fan_sweep --channel N

The command above is PREVIEW-ONLY. Energize **only after bench checks**:

    python -m tools.fan_sweep --port /dev/ttyACM0 --channel N --enable-output
    python -m tools.fan_sweep --port /dev/ttyACM0 --channel ALL --enable-output

Default sweep: 0, 50, 65, 85, 0 percent, 1 second at each value. Record minimum starting duty and minimum steady-running duty for each actual fan.

## P2: Serial/watchdog

    python -m tools.serial_smoke --port /dev/ttyACM0
    python -m tools.serial_smoke --port /dev/ttyACM0 --enable-output

The live test sends W=60% at about 20 Hz, then stops sending and expects an Arduino @ERR,TIMEOUT response within the configured watchdog period. Confirm **physical fan shutdown separately**. Serial loss must never leave a fan running.

## P3–P5: Standalone smoke tests

Camera smoke uses Raspberry Pi OS with Picamera2; Ubuntu setups require a tested V4L2/libcamera adapter.

    python -m tools.camera_smoke
    python -m tools.tracking_smoke empty.png object.png
    python -m tools.aruco_smoke tag_photo.png

Vision scripts require OpenCV with ArUco functionality, except camera_smoke (Picamera2). These are diagnostics, **not** an integrated ROS 2 perception node.

## Design principles

- Object detection and marker verification are separate stages. No tag does NOT prove an object is invalid.
- A positively verified track retains ACCEPT status through momentary tag loss.
- When identity is ambiguous or a known-valid track overlaps, stop REJECT flow; safe default is fan OFF.
- Object disappearing from the frame is not proof of a successful docking.
- Controller computes PUSH direction, then maps it to an installed fan. Default mapping assumes inward-blowing fans and MUST be experimentally verified.
- Duty breakpoints and detection windows are provisional. Start with one-axis piecewise control, **not PID**.
- Host scripts require explicit --enable-output; MCU independently disarms on command timeout.

See the [handoff](handoff.md) for the next work, the [Pi test runbook](docs/RPI_TESTING.md) for SSH and verification, the [architecture](docs/ARCHITECTURE.md) for integration contracts, and the [prototype gates](docs/PROTOTYPES.md) for acceptance criteria.

## Course agent workflow

For new development and experiments, see [Course evidence harness](docs/workflow/HARNESS.md).

Read [AGENTS.md](AGENTS.md) and [handoff.md](handoff.md). See [workflow migration](docs/WORKFLOW_MIGRATION.md), [AI usage](docs/ai-usage.md), [meeting notes](docs/meeting-notes/), [experiment records](logs/experiments/) and [raw evidence](logs/raw/). Historical sessions and physical results are not yet reconstructed. The course workflow is adapted from Yongsoo Joo's [ESD 2026 starter](https://github.com/yongsoojoo/esd2026-starter).

## Contribution and commits

Follow AGENTS.md §7 for new commits; existing history is preserved. Do not mark a phase validated unless its acceptance test was run on the target hardware.

License: no license has been granted or selected; do not infer open-source licensing from repository visibility.
