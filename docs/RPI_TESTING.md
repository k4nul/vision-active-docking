# Raspberry Pi test runbook

Run Raspberry Pi tests over SSH from the laptop. Since the 2026-12-12 reinstall the Pi is reached over the laptop's shared wired link; keep the address and keys in the local SSH configuration, not in the repository. The `rpi-docking` alias and the old `~/vision-active-docking-lab` layout no longer exist.

| Item | Value |
| --- | --- |
| Expected host name | `k4nul` |
| Board | Raspberry Pi 3 Model B Rev 1.2 (RAM 905 MB, swap 512 MB) |
| Host | Raspberry Pi OS Bookworm 64-bit (aarch64) |
| ROS runtime | ROS 2 Jazzy in rootless Podman 4.3.1 (`tools/ros_container.sh`) |
| Pi checkout | `~/vision-active-docking-hwp0` (updated from laptop git bundles) |

## Four-fan configuration

Pass `--config config/hardware-rpi-pca9685-4fan.yaml` to the Pi hardware tools to select CH0=N, CH1=S, CH2=E, and CH3=W. To exercise the closed loop with synthetic frames and a fake PCA9685:

```bash
python3 -m tools.live_dock --config config/hardware-rpi-pca9685-4fan.yaml --source synthetic --actuator pca9685 --fake --enable-output
python3 -m tools.actuator_watchdog_check --config config/hardware-rpi-pca9685-4fan.yaml --channel W --fake --enable-output
```

Physical testing follows the approved and preregistered hardware steps. The student runs output-enabled tests at the bench with the manual cutoff in reach.

## Establish the software baseline

On the Pi, in the checkout:

```bash
hostname
git rev-parse --short HEAD
git status --short
python3 -m pytest -q
```

Check that the checkout contains the revision under test and preserve any Pi-side work. Record the revision and output in the [handoff](../handoff.md) or a linked test record.

## ROS 2 container (four-fan demo path)

`tools/ros_container.sh` runs ROS 2 Jazzy in rootless Podman with no camera, I2C, GPIO or serial device and no network (`--network none`, discovery on loopback). The repository is mounted read-only and build output stays in the `vad-ros-ws` volume. Installing Podman needs `sudo apt install -y podman`, which the student runs.

```bash
tools/ros_container.sh image    # once; pulls docker.io/library/ros:jazzy-ros-base (needs internet)
tools/ros_container.sh build    # colcon build of interfaces and ros, one job at a time
tools/ros_container.sh test     # launch tests
tools/ros_container.sh replay .workflow-local/live-geometry-YYYYmmdd-HHMMSS.jsonl /tmp/cmd.jsonl
python3 -m tools.demo_replay_compare .workflow-local/live-geometry-YYYYmmdd-HHMMSS.jsonl /tmp/cmd.jsonl
```

`replay` sends a recorded geometry log through `demo_control`; `demo_replay_compare` checks the recorded commands field by field against the Python demo. Measured on 2026-12-15 (session `2026-12-15-1157-ros-pi-container-stage2`): build 4 min 33 s, launch tests 11/11, five live logs replayed with no mismatch, drop or FAULT, per-frame delay under 10 ms, `demo_control` at most 155 MB. Podman uses the `vfs` storage driver here, so each container start takes about 4 minutes and the images use about 2.5 GB.

## Check connected hardware on the Pi host

```bash
rpicam-hello --list-cameras
ls -l /dev/i2c-1
```

When a camera is listed, run the P3 capture diagnostic on the Raspberry Pi OS host:

```bash
cd ~/vision-active-docking-hwp0
python3 -m tools.camera_smoke
```

Follow the [HW-P0–HW-P6 gates](HARDWARE_DESIGN.md) for PCA9685. Start I²C and PWM checks with the fan supply isolated. An operator at the bench must verify wiring, containment and the physical cutoff before authorizing live output. Use `ls -l /dev/serial/by-id/` and the [legacy prototype gates](PROTOTYPES.md) when testing Arduino.

## Pi/PCA9685 bring-up tools

Run these on the Raspberry Pi OS host, not in the ROS container, from the Pi checkout. They read [the target configuration](../config/hardware-rpi-pca9685.yaml) and need `python3-yaml`, `python3-numpy`, `python3-opencv` and `python3-picamera2` (`sudo apt install python3-yaml python3-opencv`). Every tool also runs with `--fake` (simulated PCA9685) or `--source synthetic` (no camera). Each run writes a JSON Lines record with the source revision to `captures/hw/`.

Live PWM needs `--enable-output` and the operator typing `ENABLE` at an interactive terminal (`ssh -t rpi-docking`). Without it, the tools only preview or hold every channel OFF. Ctrl+C, errors, a stalled loop (300 ms software watchdog) and exit write all channels OFF. The PCA9685 keeps its last output if the process or the Pi dies, so keep the manual fan cutoff in reach.

| Order | Gate | Command | Fan supply |
| --- | --- | --- | --- |
| 1 | Preflight | `python3 -m tools.hw_preflight` (read-only: modules, `/dev/i2c-1`, PCA9685 ACK, IMX708) | OFF |
| 2 | HW-P0 | `python3 -m tools.pca9685_check` (configure and force all channels OFF, read back) | OFF |
| 3 | HW-P0 | `python3 -m tools.pca_fan_sweep --channel N --levels 0 30 60 0 --enable-output` with a scope or LED on CH0 | OFF |
| 4 | HW-P0/P4 | `python3 -m tools.actuator_watchdog_check --enable-output` (enable gate, timeout, over-limit fault, close) | OFF, then ON |
| 5 | HW-P0 | `python3 -m tools.pca_fan_sweep --channel N --levels 0 20 30 40 50 60 0 --ask --enable-output` to record start and hold duty | ON, one fan |
| 6 | HW-P2 | `python3 -m tools.pca_fan_sweep --channel ALL --levels 0 60 0 --ask --enable-output`, then `--combo N=60,E=60` | ON |
| 7 | HW-P3 | `python3 -m tools.camera_check --seconds 10 --save 40` (size, FPS, interval jitter, sample frames) | OFF |
| 8 | HW-P3/P5 | `python3 -m tools.live_dock --source picamera --seconds 30` (vision and decisions, no actuator) | OFF |
| 9 | HW-P4 | `python3 -m tools.live_dock --actuator pca9685 --seconds 30` (real board, outputs held OFF) | OFF |
| 10 | HW-P4 | `python3 -m tools.live_dock --actuator pca9685 --enable-output [--force-target ACCEPT]` | ON, guarded |

Use `--freq` to compare PWM frequencies in HW-P0 and `--address` when the jumpers change the address. Record the chosen frequency, start and hold duty and the measured `N/S/E/W` push mapping in the configuration file. Replay saved frames with `python3 -m tools.live_dock --source folder:captures/hw/<run>-frames`. Keep the drop area empty for the first 15 frames of each `live_dock` run, because it learns the background from them.

## External downloads

On 2026-12-15 the Pi reached Debian and Docker Hub directly through the laptop's shared link, so the Windows reverse-proxy tunnel of the old lab is not needed. Once the image is built, build, test and replay run offline.
