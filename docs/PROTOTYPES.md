# Prototype test plan and exit gates (legacy Arduino SW + revised HW target)

**Important (2026-11-11):** the P0–P9 entries below describe the existing software/Arduino prototype workflow. New Raspberry Pi 3 + Camera Module 3 + PCA9685 + MOSFET hardware is **not implemented or tested**. The separate **HW-P0–HW-P6** gates in [HARDWARE_DESIGN.md](HARDWARE_DESIGN.md) are the active physical build plan. Do not interpret an Arduino bench test or a Python CI pass as validation of PCA9685 fans. Avoid energizing any fan before the new driver and manual power cutoff are verified.


## General stop conditions

Run Raspberry Pi checks using the [Pi test runbook](RPI_TESTING.md). See the [handoff](../handoff.md) for the current baseline and next gate.

Stop bench testing if a fan heats abnormally, the MOSFET/driver current rating is exceeded, a channel moves when another is commanded, power droops or mechanical parts become unsecured. Always provide physical emergency power isolation. MCU watchdog is *not* a substitute for physical cutoff.

## P0 / Single fan (legacy Arduino hardware path)
- Wiring: one fan on north channel D3, external rated PSU and driver.
- First run fan_sweep without --enable-output to preview.
- With electrically verified wiring and a guarded physical test area, run the live sweep and record measured minimum *starting* and *steady* Duty for each fan.
- Exit: repeatable PWM effect, zero duty stops fan, MCU reset yields all OFF.

## P1 / Four independent fans (legacy Arduino hardware path)
- Use fan_sweep --channel ALL (default one fan active at a time).
- Exit: N/S/E/W pin map physically confirmed; all nonselected outputs are OFF; no unintended cross-drive.
- Requires actual fan board/pin verification: UNO R3 or classic Nano only in current firmware.

## P2 / USB Serial (legacy Arduino hardware path)
- Open port at 115200. Send ARM, send F at ~20Hz, read ACK per command, then stop sending. Expect @ERR,TIMEOUT near 300ms and independent physical shutdown.
- Test invalid checksum, invalid field bounds, USB unplug and reconnect with fan power isolated or properly guarded.
- Exit: malformed packet disarms, timeout disarms, no automatic restart on reconnect.

## P3 / Camera (smoke only in current repository)
- On actual Raspberry Pi OS: Picamera2 acquisition. Record five seconds FPS and frame size.
- Exit: reliable capture with timestamps and suitable view of both canopy and marker.
- Ubuntu ROS 2 backend still needs its own adapter.

## P4 / Object Tracking (smoke only)
- Two identical-size images, one static empty background and one with canopy/payload.
- Evaluate contour threshold, centroid error and ROI; later implement persistent track ID through consecutive frames.
- Exit: known object positions are recovered across drops.

## P5 / Marker (smoke only)
- Detect ArUco IDs from a still image. Evaluate blur, tilt, occlusion and rotation on real drop frames.
- Exit: record true/false detection rates, choose ID dictionary and positive window.

## P6 / Control dry-run (implemented)
- Run python -m tools.control_demo and python -m tools.integration_dry_run.
- Exit: direction signs, dead zone and single-fan output confirmed without fan power.

## P7 / Physical closed loop (future)
- Temporarily guide a single track to ACCEPT center with classification bypassed only in supervised testing.
- Compare at least 30 baseline OFF trials vs 30 controller ON trials with controlled drop height and starting positions.
- Exit: measured distribution of landing error improves, rather than only visual appearance.

## P8 / ACCEPT / REJECT (future ROS integration)
- Implement stable positive marker association, late-positive suppression of REJECT, negative-evidence policy.
- Exit: measured false reject / false accept rates with ground-truth tags.

## P9 / SAFE_ACCEPT (future ROS integration)
- Reproduce valid+invalid overlap, identity swap, stale frame, MCU reset, serial timeout and tracking loss.
- Exit: known-valid track never triggers REJECT airflow under ambiguity; link faults force fans OFF.

The source-level logic is not a physical acceptance test. Record measurements, failures and actual board/firmware version for each gate.
