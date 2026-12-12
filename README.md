# Vision-Based Active Docking System for Passive Objects

**Status: three-fan PCA9685 software and ROS2 IPC implemented on the migration branch; physical installation, calibration and acceptance remain unverified. Arduino four-fan reference is legacy.**

수동 낙하 물체를 카메라로 검출하고, ArUco/AprilTag 마커를 검증하여, 3개 DC 팬(F1/F2/F3)의 횡풍으로 도킹 중심에 유도하거나 외곽으로 배출하는 시스템.

## Hardware / roles (three-fan target)

- **Target:** Raspberry Pi 3 + **Camera Module 3 AF (CSI)** → **PCA9685 (I²C, 3.3 V logic)** → **three DFR0457 modules** → three inward-facing **5 V / 0.20 A, two-wire fans** (F1/F2/F3).
- Frame: four wooden boards, approximately **50 × 5 × 2 cm** each, assembled into a square. Mount three fans with adjustable inward-facing brackets near the candidate 120-degree spacing; **measure** actual inner opening and camera/FoV constraints.
- Separate regulated **5 V ≥3 A continuous** fan supply; Raspberry Pi uses its own suitable PSU. Fan supply ground and Pi/PCA9685/driver ground share a reference; **never power a fan from GPIO, PCA9685 PWM header, or MB102 breadboard rail module**.
- Raspberry Pi physical pins to PCA9685: **1→VCC (3.3 V), 3→SDA, 5→SCL, 6→GND**. Proposed fan channels: **CH0=F1, CH1=F2, CH2=F3, CH3=unused/OFF**. PCA9685 servo **V+ is not a PWM motor output**.
- **Not yet physically verified:** DFR0457 electrical behavior, power integrity, electrical fault cutoff/OE/watchdog solution, actual fan response, frame/camera setup. Existing TD62783 source-driver example is not the selected power MOSFET solution.
- **Safety gap:** unlike the legacy Arduino 300 ms watchdog, the PCA9685 can keep its last output if the Pi stalls. A hardware power cutoff is mandatory for manual tests; independent watchdog/disable is needed before unattended operation.
- **Read [Hardware design](docs/HARDWARE_DESIGN.md)** for wiring, BOM, safety and HW-P0–HW-P6 experiments. `config/hardware-rpi-pca9685.yaml` holds the candidate values loaded by the Pi tools.

### Legacy Arduino implementation — not connected to new hardware

- `firmware/active_docking/active_docking.ino`, `tools.fan_sweep`, `tools.serial_smoke` and `config/docking.yaml` currently target **Arduino UNO R3 / classic Nano** using D3/D9/D10/D11 PWM and USB Serial.
- They remain for regression/prototype preservation; do **not** run their hardware commands expecting PCA9685 outputs. Use the [Pi/PCA9685 bring-up tools](docs/RPI_TESTING.md#pipca9685-bring-up-tools) for the new hardware.

## Historical Arduino P0–P9 reference (not the active three-fan acceptance plan)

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
    colcon build --base-paths interfaces ros --executor sequential
    source install/local_setup.bash
    ros2 interface show active_docking_interfaces/msg/ThreeFanCommand
    ros2 launch active_docking_sim synthetic.launch.py

The active runtime uses ThreeFanCommand and ThreeFanStatus; FanCommand remains the legacy four-channel contract. See [three-fan allocation and ROS IPC](docs/THREE_FAN_MIGRATION.md).

## Legacy Arduino P0/P1: Bench bring-up (not for current hardware)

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

## Legacy Arduino P2: Serial/watchdog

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
- Controller resolves a target vector into a nonnegative combination of up to two of the three effective PUSH vectors. Geometry and force curves MUST be measured.
- Duty breakpoints and detection windows are provisional. Retain the piecewise strength controller with three-fan allocation, **not PID**.
- Host scripts require explicit --enable-output and physical supervision; the PCA9685 software watchdog is not an independent cutoff.

See the [handoff](handoff.md) for the next work, the [Pi test runbook](docs/RPI_TESTING.md) for SSH and verification, the [architecture](docs/ARCHITECTURE.md) for integration contracts, and the [prototype gates](docs/PROTOTYPES.md) for acceptance criteria.

## Course agent workflow

For new development and experiments, see [Course evidence harness](docs/workflow/HARNESS.md).

Read [AGENTS.md](AGENTS.md) and [handoff.md](handoff.md). See [workflow migration](docs/WORKFLOW_MIGRATION.md), [AI usage](docs/ai-usage.md), [meeting notes](docs/meeting-notes/), [experiment records](logs/experiments/) and [raw evidence](logs/raw/). Historical sessions and physical results are not yet reconstructed. The course workflow is adapted from Yongsoo Joo's [ESD 2026 starter](https://github.com/yongsoojoo/esd2026-starter).

## Contribution and commits

Follow AGENTS.md §7 for new commits; existing history is preserved. Do not mark a phase validated unless its acceptance test was run on the target hardware.

License: no license has been granted or selected; do not infer open-source licensing from repository visibility.
