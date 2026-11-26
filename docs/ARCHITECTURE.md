# Architecture contract (existing Arduino software + new Pi hardware target)

## Defined physical system (revised target, not wired)

**Current hardware target:** Raspberry Pi 3 + Camera Module 3 AF via CSI → PCA9685 via I²C (3.3 V logic) → four independent **3.3 V-input-compatible MOSFET power channels** → inward-facing DC 5 V fans. Fan power is external regulated 5 V ≥3 A, Pi power is separate, all grounds share a reference. Wooden square frame uses four approx. 50 × 5 × 2 cm boards, with side-center adjustable fan mounts and a separate elevated camera bracket.

The older Raspberry Pi → USB Serial → Arduino → MOSFET implementation remains **software-only legacy** in this repository. Arduino watchdog guarantees are **not** inherited by PCA9685. See [HARDWARE_DESIGN.md](HARDWARE_DESIGN.md) for actual pin map, wiring, faults and mechanical prototype measurements.

## Layer boundaries

1. Camera/foreground: capture actual frame timestamps; static background ROI; contour/blob centroid irrespective of marker visibility.
2. Marker verification: ArUco / AprilTag detected separately; marker-to-object ROI association, recent N-of-M positive evidence.
3. Decision: single-track identity, ACCEPT latch, negative verification window, SAFE_ACCEPT and fault latch.
4. Control: candidate target coordinate, normalized x/y error, single dominant axis, piecewise 50/65/85% duty, dead zone.
5. **Current legacy bridge only:** fresh Arduino Serial command, explicit ARM/STOP, ACK, ~20 Hz transmission and stale-frame suppression. **Target bridge:** `core/actuator.py` drives the PCA9685 over Pi I²C with explicit enable, read-back, a max-duty fault latch and a 300 ms stale-command timeout. It is tested in simulation only.
6. **Legacy MCU only:** independently enforces 300 ms watchdog. **New target:** requires separately designed independent disable/watchdog (not present in PCA9685 alone).

Do not treat the bare P0–P2 pyserial bench client as a ROS node or production bridge.

## Candidate ROS 2 nodes (NOT implemented yet)

- vision_node: Camera + object tracking + marker association → /dock/observation
- decision_control_node: observation → /dock/state and /dock/fan_command
- actuator_bridge_node: validated /dock/fan_command → Pi I²C/PCA9685 + external enable/watchdog; /dock/actuator_status (**not implemented**)
- serial_bridge_node: **legacy alternative** for existing Arduino firmware, not a component of revised hardware target

The `active_docking_interfaces` package in `interfaces/` builds the four message contracts with `ament_cmake` and `rosidl_generate_interfaces`.

Before the ROS nodes exist, `tools/live_dock.py` runs the same chain in one host process: `core.camera` → `core.vision` → `core.runtime` (decision and control, stale frame → FAIL_SAFE) → `core.actuator`. The ROS nodes should wrap these modules rather than reimplement them.

The current dry run feeds synthetic observations into `core.decision` and `core.control` and encodes the output through the legacy `core.protocol`. The vision diagnostics run separately. For integration, the observation source must provide frame timestamps, stable track IDs and marker-to-object association. The target actuator bridge needs validated runtime configuration and must route stale observations, invalid commands and link faults to fan-off behavior. The [target hardware configuration](../config/hardware-rpi-pca9685.yaml) records proposed values.

On the Pi, Picamera2 runs on the Raspberry Pi OS host and the Jazzy build runs in an isolated ARM64 container. Connecting host camera and I²C access to the future ROS runtime is part of integration. See the [Pi test runbook](RPI_TESTING.md) for the verified environment.

## State transitions (future integration)

    IDLE → OBJECT_DETECTED → VERIFY_MARK
                          ├─ positive 3-of-5 → ACCEPT_GUIDE → FINE_ALIGN
                          ├─ evaluable 8, >=350ms, no positive evidence → REJECT_GUIDE
                          └─ uncertainty → SAFE_ACCEPT
    Any active state + fault → FAIL_SAFE
    Track exit → TERMINAL_UNCONFIRMED (not DOCKED/REJECTED)

Priority is FAIL_SAFE > accepted object protection > REJECT. Tracking loss or ambiguity means no active REJECT flow. If tag is occluded throughout a drop, reliable positive vs negative classification is impossible with only this sensor; measure the false-reject rate.

## Coordinate contract

Frame 320x240; x grows right, y grows down. Error = (Tx-Px, Ty-Py). Select PUSH axis based on normalized error outside its dead zone. Proposed inward-facing fan map:

| Movement | Installed fan |
| --- | --- |
| PUSH_RIGHT | W |
| PUSH_LEFT | E |
| PUSH_DOWN | N |
| PUSH_UP | S |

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

Unit tests and CI cover the Python decision and controller and the legacy Arduino protocol and transport. The Pi smoke test covers message generation and local ROS 2 delivery. Use the [hardware gates](HARDWARE_DESIGN.md) for physical PWM, MOSFET electrical safety, fan startup and camera placement. Closed-loop success requires logged physical landing errors under matched conditions.
