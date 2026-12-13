# Hardware design — Raspberry Pi 3 + PCA9685

## Four-fan target — 2026-12-13

The student selected four DC fans on the Pi 3 → PCA9685 → MOSFET path, with CH0=N, CH1=S, CH2=E, and CH3=W. Load `config/hardware-rpi-pca9685-4fan.yaml` for this layout. Its vector allocator uses candidate PUSH directions in camera coordinates (+x right, +y down). The directions, force response, and start and hold duties require physical measurement. The virtual verification and its limits are recorded in [the experiment log](../logs/experiments/four-fan-closed-loop-virtual.md).

## Previous three-fan target — 2026-12-12 (historical record)

**The following target supersedes the four-fan wiring and count in the historical design below. Do not use the historical four-fan/low-side wiring to connect DFR0457 modules.** The existing runtime/configuration still implements the four-fan reference and is not approved for live closed-loop operation on the new geometry.

- Student reports one fan failed and directs use of three fans and three MOSFET modules. Fourth driver remains a spare; failed fan is excluded. Failure cause is unknown. Source: student messages “팬이 하나 고장나서 3개로 해야해”, “그럼 MOSFET도 3개 구성으로 가야지?”, “업데이트해놔”. Exact original timestamps not fully available.
- DFR0457 is the selected driver per prior conversation; confirm actual board labels and polarity before energizing. 5 V / 0.20 A per fan, nominal combined load 0.60 A / 3 W, excluding driver consumption and startup current. Retain regulated external 5 V / 3 A supply, separate Pi supply, four WAGO 221-415 connectors, 24 AWG individual fan wiring where appropriate.
- Candidate geometry: three inward-pointing fans with 120-degree angular separation around the dock; adjustable brackets. This is an agent proposal, not a measured or separately approved geometry. Square frame retained. Calibrate actual directions, airflow and lever geometry; do not assume equal force per duty.

### Three-fan electrical target (unpowered wiring reference)

| Fan | PCA9685 signal | Driver | Load positive | Load negative |
|---|---|---|---|---|
| F1 | CH0 | DFR0457 #1 | VOUT 1 | common load GND |
| F2 | CH1 | DFR0457 #2 | VOUT 2 | common load GND |
| F3 | CH2 | DFR0457 #3 | VOUT 3 | common load GND |
| Spare | CH3 unused | disconnected | none | none |

Each DFR0457 VIN receives external +5 V; power GND goes to external supply negative. Manufacturer specifies the load between VOUT and GND, not between VIN and a generic low-side drain. Connect the Gravity control-side S/V/G to the corresponding PWM signal, suitable regulated 3.3 V logic supply, and logic GND respectively; verify actual cable pinout and module revision. PCA9685 V+ is not a logic supply and remains unused for fan power. Pi/PCA logic ground and external supply ground share a reference in this target. Verify default OFF, actual control voltage, current, switching protection, and absence of backfeed before live testing.

| WAGO port | A (+5 V) | B (GND) | C (GND) | D (GND) |
|---|---|---|---|---|
| 1 | PSU + | PSU - | link to B | link to B |
| 2 | VIN 1 | power GND 1 | power GND 3 | FAN 3 - |
| 3 | VIN 2 | power GND 2 | FAN 1 - | logic GND reference |
| 4 | VIN 3 | link to C | FAN 2 - | spare |
| 5 | spare | link to D | spare | spare |

Each WAGO is a single common electrical node. Never mix +5 V and GND in one connector. Use verified wire sizes, correctly stripped conductors and secure termination; no loose jumper pins in WAGO or screw terminals. Do not energize until continuity, polarity, insulation, fan guards and accessible cutoff are checked. For DFR0457 consult the [manufacturer wiki](https://wiki.dfrobot.com/dfr0457/) and [connection example](https://wiki.dfrobot.com/dfr0457/docs/18202).

### Migration and acceptance gates

- HW-P0: check one channel, default-OFF behavior, startup/hold duty and voltage/current; identify failed fan separately without reusing it.
- HW-P1: matched fan-OFF/ON canopy drops; HW-P2: verify each of three channels and measured direction vectors; CH3 physically disconnected and commanded OFF in migrated software.
- HW-P3: camera tests unchanged; HW-P4–P6: only after three-fan allocation, safety and physical acceptance are verified. Independent cutoff/watchdog requirement and existing duty/timeout limits unchanged.
- Software pending: migrate configuration, control allocation, actuator mapping, tools, ROS contracts/adapters and tests together. Existing N/S/E/W four-field contract may remain a legacy interface, but must not issue nonzero CH3 on three-fan hardware. Verify zero/invalid/stale/fault behavior and vector coverage with synthetic tests before guarded hardware tests.
- No physical test, performance claim, or software migration PASS is recorded here. Local laptop/Pi working trees and harness approvals could not be inspected from the web session; do not treat this design proposal as a completed harness session. Existing configuration and safety code are intentionally not edited.

---

## Historical four-fan reference (superseded target; retained for traceability)


**Status:** hardware target documented; **not electrically assembled, powered, or physically validated**.  
**Revision:** 2026-11-11 (supersedes the Arduino-based *hardware target*; does not replace existing legacy firmware).  
**Repository software:** Arduino serial firmware and bench tools remain for historical/testing compatibility. They **do not control the new PCA9685 wiring**. No production Pi I²C fan backend, hardware watchdog or closed-loop ROS integration is claimed.

## 1. Design decisions and what is actually available

The system guides a *passive* parachute/canopy and payload by directing airflow from four independently controlled 5 V axial fans mounted around a wooden docking frame. Object presence is separate from tag verification. A positively validated object is protected; uncertain or overlapping identities use `SAFE_ACCEPT` (no active REJECT), and faults require outputs OFF.

| Item | Quantity | Status / constraint |
| --- | ---: | --- |
| Raspberry Pi 3 Model B | 1 | Available; target application/vision controller |
| Raspberry Pi Camera Module 3 AF | 1 | Available with 15-pin ribbon; CSI port (not DISPLAY/GPIO/breadboard); OS/camera testing pending |
| PCA9685 16-channel/12-bit PWM breakout | 1 | Available; PWM **logic**, not a four-fan power driver |
| DC brushless axial fans, 5 V, ≈0.20 A, two-wire | 4 | Available; actual startup current, dimensions, speed/force unknown |
| Wooden boards, approx. 50 × 5 × 2 cm each | 4 | Square frame assembled; measure actual inner/outer dimensions after joints |
| Breadboard + MB102 rail supply | 1 | Available for low-current logic experiments; **not** 5 V / 3 A fan supply |
| TD62783APG (if DIP markings match pictured pin map) | 1 | Unconfirmed actual chip identity; high-side source array, **not selected** for four fan power channels due to voltage drop/dissipation |
| Four low-side MOSFET power channels | 4 | **Not yet confirmed/obtained**; each must be 3.3 V control compatible |
| Regulated external fan supply, 5 V ≥3 A continuous | 1 | **Needed**; do not substitute or parallel two MB102 boards |
| Separate appropriate Pi 3 power supply and CSI cable | 1 each | Confirm actual possession/connection |
| Long power wiring, 2-pin mating connectors, terminal blocks | As measured | Needed for fan wiring; avoid daisy-chained jumper leads for fan power |

**Important:** the source-driver IC may accept a 3.3 V logic input and switch an external supply, but it does not generate a regulated 5 V from a 3.3 V rail. The 5 V fan current would suffer output-device voltage drop. The board PCA9685's green screw terminal **V+ is a servo power rail**, not a switchable fan-output terminal.

## 2. Electrical block diagram — target only

```text
Camera Module 3 (15-pin CSI) ──> Raspberry Pi 3
                                    │ I²C (3.3V SDA/SCL)
                                    ▼
                                PCA9685 (VCC=3.3V)
                              PWM CH0 CH1 CH2 CH3
                                   │    │    │    │
                              3.3V-control-compatible
                                  MOSFET drivers x4
                                   │    │    │    │
                          switched fan-negative leads
                                   │    │    │    │
                           FAN N, FAN S, FAN E, FAN W
                                   ▲    ▲    ▲    ▲
                   externally regulated +5 V power bus
                 (fused/isolatable, >=3 A continuous)

Fan PSU GND ───────────────────── Pi GND / PCA GND / MOSFET Source GND
Separate Pi PSU ───────────────── Raspberry Pi power input
```

**Never:** connect fans to Raspberry Pi GPIO; connect fan 5 V power to Pi 3.3 V, PCA9685 PWM pin, or Pi 5 V input; connect MB102 outputs in parallel to achieve 3 A; connect a fan directly across a PCA9685 servo header expecting PWM power.

## 3. Pi to PCA9685 pin map (physical pin numbering)

| Raspberry Pi 3 (40-pin) | PCA9685 breakout | Purpose |
| --- | --- | --- |
| Pin 1, 3.3 V | VCC | PCA9685 logic power at 3.3 V |
| Pin 3, GPIO2/SDA1 | SDA | I²C data |
| Pin 5, GPIO3/SCL1 | SCL | I²C clock |
| Pin 6, GND | GND | Common reference |
| *Not connected for fan power* | V+ / green terminal | Servo supply rail; do not supply fans through PCA9685 |

The board address is **typically 0x40** with address jumpers open; scan and confirm on the actual Pi (`i2cdetect -y 1` after I²C enable). Verify pin labels on the supplied board and GPIO ribbon adapter; do not trust wire colors as pin numbers. **PCA9685 output logic is referenced to VCC=3.3 V**; select an active-high MOSFET module that reliably turns ON at 3.3 V logic and remains OFF at power-up. An opto-isolated/active-low module requires a different interface/safety analysis.

| PCA9685 channel | Fan | Nominal inward direction (top view) |
| --- | --- | --- |
| CH0 | N | toward south (−Y) |
| CH1 | S | toward north (+Y) |
| CH2 | E | toward west (−X) |
| CH3 | W | toward east (+X) |

The existing control-core command order `N,S,E,W` is preserved for software design, **not yet wired to PCA9685**. Actual fan orientation and camera-coordinate signs require a physical smoke test.

## 4. One fan power path (repeat four times)

```text
External +5 V (after switch/fuse) ── RED wire ── [5 V FAN] ── BLACK wire ── DRAIN (MOSFET)
External FAN GND ─────────────────────────────────────────────────────── SOURCE (MOSFET)
PCA9685 CHx PWM ── [~100 Ω gate resistor, if not on module] ─────────── GATE (MOSFET)
GATE ── [~10 kΩ pull-down, if not on module] ────────────────────────── FAN GND
FAN GND ──────────────────────────────── PCA9685 GND and Pi GND (common ground)
```

Use a verified **3.3 V logic compatible** N-channel low-side MOSFET (e.g. gate-drive specifications at VGS ≤2.5–3.3 V, adequate RDS(on), voltage/current/thermal margins); *VGS(th) alone is not enough*. Final pinout is determined by the purchased module/datasheet, **not** the generic diagram. The Pi must not provide the fan motor's current.

A **2-wire brushless fan includes an internal driver**. Do not blindly fit a flyback diode or assume that supply-side PWM is compatible with every fan. Characterize voltage spikes, start/hold duty, acoustics, power draw and heat on one fan first; add clamp/TVS or other protection based on the fan/module datasheet and measured switching behavior. Keep a rated, accessible main fan power switch, suitable input fuse and protected cable routing.

Supply budget: four nominal 0.20 A fans = **0.80 A nominal at 5 V (~4 W)**; starting/locked-rotor current unknown. **Initial fan PSU choice: regulated 5 V ≥3 A continuous** with separate appropriately rated Pi supply. This is power capacity, not a performance or safety certification. Fuse and wire gauge must be chosen for actual current, supply characteristics and wiring. Use the existing white fan 2-pin plug with a *matching* mating connector (pitch/polarity not yet measured) or correctly terminated screw terminals; do not force it onto the PCA board's 3-pin headers. Route approx. 22–24 AWG flexible stranded wiring along the wood, length by measurement, secure it and provide strain relief. For a full four-fan build use a fixed terminal/perfboard, not a loose breadboard power path.

## 5. Camera connection and placement

Camera Module 3 AF connects by its **15-pin CSI FFC** to Pi 3's connector labeled `CAMERA` beside HDMI/3.5 mm A/V, **not** the separate `DISPLAY` DSI socket. With Pi power physically disconnected, pull the camera connector latch *slightly* to open (do not remove), insert the ribbon fully in the correct contact orientation for the actual connector, then close. Ribbon length and camera support height are measured before final installation. Prefer positioning the Pi near the elevated camera and running longer low-voltage **fan power wires**, not excessively extending CSI/I²C.

Provide a rigid overhead bracket so the entire release area, fan-influence zone and central dock are visible **at the object's actual height**. Camera Module 3 standard/wide variant, effective FoV, exposure blur, focusing performance and timestamp accuracy require measurement. Top-facing flat ArUco/AprilTag on the canopy avoids occlusion by a suspended payload; tag dimensions/detection rates are experimental. A ground-plane pixel→mm transform does **not** automatically apply to a moving object at different heights.

Bench check (Pi OS with compatible camera stack): `rpicam-hello --list-cameras`, then a controlled still test; some older images use `libcamera-hello`. Expect IMX708 for Camera Module 3 if detected. Hardware confirmation is pending.

## 6. Wooden frame, fans and canopy

- **Known stock:** four boards each approximately **500 mm long × 50 mm wide × 20 mm thick**, already assembled as a square `ㅁ` frame. A claimed inner square of 400 mm is only valid if the **assembled outer side is 500 mm** and both walls each occupy 50 mm. Because corner joints can alter outer dimensions, **measure both actual inner clear opening and outer dimensions**; do not assume from board stock alone.
- **Initial placement:** one fan centered on each of the north, south, east and west boards, blowing **inward at the canopy**, using an L-bracket/adjustable slot and fasteners matching the fan's measured hole pitch. Fan outlet direction must be horizontal toward the center, not vertical. Install guards (both faces where accessible) and keep suspension lines out of intakes.
- **Critical:** board-top height is **not automatically the right aerodynamic height**. Mount fans on adjustable upright brackets or test spacers so the airflow intersects the canopy while it is still airborne. Compare fan heights against measured descent times before drilling permanent holes.
- **Initial canopy trials:** ≈100 mm and 120 mm diameter, with a 150 mm comparison if helpful; these are **prototypes, not a final sizing decision**. Downsizing reduces drag area as well as fan interception area; independently weigh canopy and payload and measure the actual horizontal displacement. Keep payload compact and avoid asserting an unmeasured mass.
- Central docking mark is a **ground target/calibration landmark**, distinct from the **authorization tag on the falling object**. A landing anywhere inside the square is **not success**; use a smaller documented dock footprint. Fan OFF baseline vs Fan ON landing distributions at matched off-center release positions must be recorded.
- Funnel/guide and optional magnet are installed after displacement/radius measurements. Avoid declaring a small mouth diameter without checking payload diagonal and collision clearance.
- Release height, Pi camera bracket height, fan center height, canopy mass/diameter and the docking radius remain **measurement-based variables**.

## 7. Safety / fault behavior: important architecture change

The **legacy Arduino firmware** implements ARM/STOP, checksum/ACK and a 300 ms microcontroller watchdog. **That protection does not exist automatically on a Pi + PCA9685 design.** PCA9685 can continue producing the last commanded PWM after the Pi application crashes or I²C stops, leaving a fan running. Software-only exit handling is **not** an independent hardware fail-safe.

Before energizing fans:
1. Keep the external fan supply **physically OFF**, confirm 3.3 V control wiring and measure static voltages/currents.
2. Require MOSFET input pull-downs and verify all channels are OFF at Raspberry Pi boot, PCA reset and application startup.
3. Include a physically accessible power cutoff; test disconnects and faults one channel at a time in a guarded test volume.
4. Evaluate PCA9685 **OE (active-high output disable)** with a defined default-disabled state and a separately validated enable circuit. Do **not** assume a Pi GPIO held active provides crash protection; an independent watchdog/enable cutoff is needed before any unattended or automatic run.
5. Tracking/identity ambiguity → `SAFE_ACCEPT`, avoid REJECT command; loss of frame/timing or process fault → fan OFF **when control is still functioning**. Independent fan power removal remains the hardware safety boundary.
6. Never energize unknown fan-driver ICs or plug 5 V motor power into the PCA9685 signal or Raspberry Pi 3.3 V rails.

## 8. Physical build and verification gates (separate from existing software P0–P9)

| Gate | Required bench work | Exit evidence |
| --- | --- | --- |
| HW-P0 | Pi I²C↔PCA9685 visible, logic outputs checked with scope/LED; one MOSFET + 5 V fan, shielded test | CH0 response; fan starts/stops; input/default-OFF/thermal/voltage measurements |
| HW-P1 | One fan + 100/120 mm canopy, repeated matched off-center drops with fan OFF and ON | Δx/Δy and descent time distributions; min start vs hold duty |
| HW-P2 | Four mounted fans, one channel at a time then selected combinations | N/S/E/W map, no cross-drive, stable 5 V BUS and direction signs |
| HW-P3 | Camera Module 3 CSI, calibrated field of view across actual drop heights | IMX708 recognition, recorded FPS/latency and marker/foreground recall |
| HW-P4 | New Pi I²C actuator backend with explicit enable and guarded closed loop | Baseline vs controlled landing errors, watchdog/fault safety verified |
| HW-P5 | ACCEPT/REJECT/SAFE_ACCEPT test | Ground-truth confusion matrix, validated-object protection events |
| HW-P6 | Funnel / mechanical dock | Capture radius, bounce rate, physical docking success |

**Current gate status:** every HW-P0..HW-P6 is **NOT VERIFIED**. Existing software `P0–P9` in `docs/PROTOTYPES.md` describes an Arduino-based implementation/test progression and may **not** be used as proof of PCA9685 hardware tests.

Collect per-drop logs: `run_id, timestamp, fan_channel, pwm_frequency_hz, duty, fan_voltage_v, fan_current_a, canopy_diameter_mm, total_mass_g, release_height_mm, fan_height_mm, marker_id, camera_fps, vision_latency_ms, landing_x_mm, landing_y_mm, radial_error_mm, state, fault`. Compare repeated fan-OFF and fan-ON trials and report n/mean/median/P95; no unmeasured performance claims.

## 9. Minimal run-ready BOM (mechanical fastening excluded)

| Role | Quantity | Status |
| --- | ---: | --- |
| Raspberry Pi 3 + appropriate dedicated PSU | 1 each | Pi available; PSU confirm |
| Camera Module 3 AF + suitable CSI cable | 1 each | Camera/cable pictured; end-to-end test pending |
| PCA9685 module | 1 | Available |
| DC 5 V / 0.20 A fans | 4 | Available |
| Verified 3.3 V-compatible active-high MOSFET channels | 4 | **Acquire/test** |
| External regulated 5 V ≥3 A fan power supply | 1 | **Acquire or verify suitable school supply** |
| Fused input, manual switch, common ground distribution | 1 set | **Acquire/check** |
| Gate resistors/pull-downs and protection as required by driver | 4 sets | Inspect purchased module first |
| Long 22–24 AWG stranded fan cable, mating 2-pin plugs or terminals | By measurement | **Acquire/check** |
| I²C/GPIO jumper wiring (short), fixed terminal board | 1 set | **Acquire/check** |
| Additional independent actuator watchdog/enable circuit | 1 | **Required for unattended operation**, not P0 manual test |

**Next engineering action:** identify the exact MOSFET module and fan 2-pin connector, verify external 5 V supply ratings, then perform isolated HW-P0. Do not repurpose the TD62783APG source-driver or MB102 as a high-current MOSFET driver / 3 A supply.

## 10. Software migration tracking

1. **Implemented, not hardware-verified (2026-11-26):** `core/pca9685.py` (dependency-free `/dev/i2c` driver and a register-level simulator) and `core/actuator.py` (`FanActuator`: explicit `enable()`, max-duty fault latch, register read-back, 300 ms command timeout with a watchdog thread, all-OFF on open/close/fault, optional active-low OE GPIO).
2. **Implemented:** N,S,E,W map to CH0..CH3 through `pwm.channel_map`. The Arduino `fan_sweep`/`serial_smoke` tools are not used on this path; `tools/pca_fan_sweep.py` replaces them.
3. **Partly implemented:** startup all-OFF, stale-frame FAIL_SAFE (`core/runtime.py`) and command timeout are covered by simulation tests and `tools/actuator_watchdog_check.py`. The OE circuit, PCA reset behavior and power-cut tests still need hardware.
4. **Done:** `config/hardware-rpi-pca9685.yaml` is loaded by `core/hw_config.py` for the Pi tools. `config/docking.yaml` remains the legacy Arduino candidate.
5. Retire Arduino firmware and serial bridge only after the Pi adapter is hardware-verified; do not falsely mark it removed.

The bring-up command for each gate is in the [Pi test runbook](RPI_TESTING.md#pipca9685-bring-up-tools). The software watchdog runs in the same process as the controller and does not cover a crash or Pi stall.

**Reference manuals:** Raspberry Pi camera and GPIO docs (raspberrypi.com/documentation), PCA9685 datasheet/breakout documentation, exact MOSFET module datasheet, actual DC fan label/datasheet. Parts must be verified against the installed boards.