# Architecture contract (existing Arduino software + new Pi hardware target)

## Defined physical system (revised target, not wired)

**Current hardware target:** Raspberry Pi 3 + Camera Module 3 AF via CSI → PCA9685 via I²C (3.3 V logic) → three **DFR0457** power modules → three inward-facing DC 5 V fans (F1/F2/F3). Fan power is external regulated 5 V ≥3 A, Pi power is separate, all grounds share a reference. Wooden square frame uses four approx. 50 × 5 × 2 cm boards, with three adjustable fan mounts and a separate elevated camera bracket.

The older Raspberry Pi → USB Serial → Arduino → MOSFET implementation remains **software-only legacy** in this repository. Arduino watchdog guarantees are **not** inherited by PCA9685. See [HARDWARE_DESIGN.md](HARDWARE_DESIGN.md) for actual pin map, wiring, faults and mechanical prototype measurements.

## Layer boundaries

1. Camera/foreground: capture actual frame timestamps; static background ROI; contour/blob centroid irrespective of marker visibility.
2. Marker verification: ArUco / AprilTag detected separately; marker-to-object ROI association, recent N-of-M positive evidence.
3. Decision: single-track identity, ACCEPT latch, negative verification window, SAFE_ACCEPT and fault latch.
4. Control: candidate target coordinate, normalized x/y error, dead zone and piecewise requested strength, then nonnegative two-vector allocation with calibration and saturation.
5. **Current legacy bridge only:** fresh Arduino Serial command, explicit ARM/STOP, ACK, ~20 Hz transmission and stale-frame suppression. **Target bridge:** `core/actuator.py` drives the PCA9685 over Pi I²C with explicit enable, read-back, a max-duty fault latch and a 300 ms stale-command timeout. It is tested in simulation only.
6. **Legacy MCU only:** independently enforces 300 ms watchdog. **New target:** requires separately designed independent disable/watchdog (not present in PCA9685 alone).

Do not treat the bare P0–P2 pyserial bench client as a ROS node or production bridge.

## ROS 2 simulation and hardware interfaces

The `active_docking_interfaces` package in `interfaces/` builds the legacy messages plus active ThreeFanCommand and ThreeFanStatus contracts with `ament_cmake` and `rosidl_generate_interfaces`.

The `active_docking_sim` package in `ros/` uses the existing camera, vision and control modules. The launch connects three nodes:

- `synthetic_vision` publishes `DockObservation` on `dock/sim/observation`.
- `decision_control` publishes `DockDecision` on `dock/sim/state` and `ThreeFanCommand` on `dock/sim/fan_command`. Ambiguous observations produce OFF commands. Invalid, stale or missing observations latch FAIL_SAFE.
- `command_sink` drives fake PCA9685 registers and publishes ThreeFanStatus on `dock/sim/actuator_status`.

`tools/live_dock.py` runs the bench chain in one host process. The hardware.launch.py path adds vision_bridge and command_sink IPC mode, with host-side camera and actuator processes in tools.ros_host_bridge. The ROS process does not directly open I2C or CSI. The bridge requires validated runtime configuration, verified fan-off behavior and an external output disable/watchdog. The Arduino Serial bridge remains a legacy option.

Picamera2 runs on the Raspberry Pi OS host. The Pi Jazzy simulation runs in an isolated ARM64 container. See the [Pi test runbook](RPI_TESTING.md) for the environment and the [development runbook](DEVELOPMENT.md) for the simulation commands.

## State transitions

    IDLE → OBJECT_DETECTED → VERIFY_MARK
                          ├─ positive 3-of-5 → ACCEPT_GUIDE → FINE_ALIGN
                          ├─ evaluable 8, >=350ms, no positive evidence → REJECT_GUIDE
                          └─ uncertainty → SAFE_ACCEPT
    Any active state + fault → FAIL_SAFE
    Track exit → TERMINAL_UNCONFIRMED (not DOCKED/REJECTED)

Priority is FAIL_SAFE > accepted object protection > REJECT. Tracking loss or ambiguity means no active REJECT flow. If tag is occluded throughout a drop, reliable positive vs negative classification is impossible with only this sensor; measure the false-reject rate.

## Coordinate contract

Frame 320x240; x grows right, y grows down. Error = (Tx-Px, Ty-Py). F1/F2/F3 nominal effective PUSH directions are 0/120/240 degrees in the camera coordinate frame, not verified mounting angles. CH0/1/2 active; CH3 and other unused channels OFF. See [vector allocation](THREE_FAN_MIGRATION.md) for the positive-cone and saturation contract.

Mapping is experimental; do not assume canopy displacement follows the fan's nominal airflow vector. A camera at an oblique angle introduces height-dependent parallax. Do not infer final landing solely from the visible canopy centroid.

## Serial v1 specification — legacy Arduino firmware ONLY

ASCII line: $BODY*XX followed by LF, XX = two uppercase hexadecimal digits of XOR-8 across BODY bytes.

    $ARM,0*XX
    $F,1,0,0,0,60*XX
    $STOP,2*XX

XX above is a placeholder: always generate the actual value with core.protocol.

- FAN body field order: sequence (0..65535), north, south, east, west (all 0..100 integer).
- MCU responses: @READY,1 on boot; @ACK,<sequence> after complete accepted command; @ERR,<REASON> on failure.
- MCU initialization DISARMED + all output zero.
- Valid ARM arms with fans still off, but does not authorize long-running fans without repeated valid F frames.
- Protocol parse/checksum/duty error: fans zero and DISARMED.
- No F for >300ms while armed: fans zero and DISARMED.
- Reconnect requires explicit fresh ARM; never automatically replay a stale nonzero command.
- Host ACK timeout nominally 200ms. Errors and timeouts are hard failures for bench clients.

## Verification boundary

Unit tests and CI cover the Python decision and controller and the legacy Arduino protocol and transport. The Jazzy launch tests cover the synthetic vision-to-command path, fake PCA9685 and same-host IPC. These tests do not validate actual CSI, I2C, airflow or a physical Pi deployment. Use the [hardware gates](HARDWARE_DESIGN.md) for physical PWM, MOSFET electrical safety, fan startup and camera placement. Closed-loop success requires logged physical landing errors under matched conditions.
