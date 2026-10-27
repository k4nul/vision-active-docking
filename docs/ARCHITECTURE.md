# Architecture contract (prototype draft)

## Defined physical system
Raspberry Pi 3 + camera → USB Serial → Arduino → four independent PWM MOSFET drivers → four inward-facing 5V fans. Fans act on the canopy, NOT directly on the payload. Delay, pendulum motion and airflow turbulence must be measured.

## Layer boundaries

1. Camera/foreground: capture actual frame timestamps; static background ROI; contour/blob centroid irrespective of marker visibility.
2. Marker verification: ArUco / AprilTag detected separately; marker-to-object ROI association, recent N-of-M positive evidence.
3. Decision: single-track identity, ACCEPT latch, negative verification window, SAFE_ACCEPT and fault latch.
4. Control: candidate target coordinate, normalized x/y error, single dominant axis, piecewise 50/65/85% duty, dead zone.
5. Bridge: fresh command only, explicit ARM/STOP, ACK, periodic 20Hz transmission and stale-frame suppression.
6. MCU: independently enforce 300ms command watchdog, no automatic re-arm on timeout.

Do not treat the bare P0–P2 pyserial bench client as a ROS node or production bridge.

## Candidate ROS 2 nodes (NOT implemented yet)

- vision_node: Camera + object tracking + marker association → /dock/observation
- decision_control_node: observation → /dock/state and /dock/fan_command
- serial_bridge_node: validated /dock/fan_command → MCU; /dock/actuator_status

Message definitions in interfaces/msg are planned contracts, not a compiled ROS package. Their eventual location will be active_docking_interfaces/msg (ament_cmake, rosidl_generate_interfaces).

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

## Serial v1 specification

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

Unit tests and CI check pure Python protocol, decision and controller only. They cannot prove physical PWM frequency, MOSFET electrical safety, fan startup behavior, camera acquisition, or docking results. P7 success requires logged physical landing errors under matched conditions.
