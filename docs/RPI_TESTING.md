# Raspberry Pi test runbook

Run Raspberry Pi tests over the configured SSH target. From the Windows development machine, the canonical command is `ssh rpi-docking`. The alias uses public-key authentication for `the locally configured Pi account/address` with host-key checking enabled. Keep private keys and credentials in the workstation's SSH configuration and key store.

| Item | Value |
| --- | --- |
| SSH alias | `rpi-docking` |
| Expected host name | `k4nul` |
| Board | Raspberry Pi 3 Model B Rev 1.2 |
| Host | Raspberry Pi OS Trixie armhf userland, ARM64 kernel |
| ROS runtime | ROS 2 Jazzy ARM64 in rootless Podman |
| Lab root | `/home/pi/vision-active-docking-lab` |
| Pi checkout | `/home/pi/vision-active-docking-lab/src/vision-active-docking` |

## Four-fan configuration

Pass `--config config/hardware-rpi-pca9685-4fan.yaml` to the Pi hardware tools to select CH0=N, CH1=S, CH2=E, and CH3=W. To exercise the closed loop with synthetic frames and a fake PCA9685:

```bash
python3 -m tools.live_dock --config config/hardware-rpi-pca9685-4fan.yaml --source synthetic --actuator pca9685 --fake --enable-output
python3 -m tools.actuator_watchdog_check --config config/hardware-rpi-pca9685-4fan.yaml --channel W --fake --enable-output
```

Physical testing follows the approved and preregistered hardware steps. The student runs output-enabled tests at the bench with the manual cutoff in reach.

## Establish the software baseline

From Windows:

```powershell
ssh rpi-docking
```

On the Pi:

```bash
id -un
hostname
cd ~/vision-active-docking-lab
git -C src/vision-active-docking rev-parse --short HEAD
git -C src/vision-active-docking status --short
./lab build
./lab verify
```

Check that the Pi checkout contains the revision and local edits under test. The lab build uses the Pi checkout, so transfer the relevant changes before testing and preserve any Pi-side work. Record the revision, local edits and output in the [handoff](../handoff.md) or a linked test record.

`./lab verify` runs the Python tests and integration dry run, then checks local ROS 2 delivery of a zero-duty `FanCommand`. The lab container has an isolated network namespace and uses no camera, GPIO or Serial devices. Local PC tests and isolated ROS smoke tests provide software evidence. Use the hardware gates for device acceptance.

## Check connected hardware on the Pi host

```bash
rpicam-hello --list-cameras
ls -l /dev/i2c-1
```

When a camera is listed, run the P3 capture diagnostic on the Raspberry Pi OS host:

```bash
cd ~/vision-active-docking-lab/src/vision-active-docking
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

When package downloads need Windows internet access, keep the following command running in a separate Windows terminal:

```powershell
ssh -NT -o ExitOnForwardFailure=yes -o ServerAliveInterval=15 -R 127.0.0.1:10880 rpi-docking
```

In the Pi shell, run `source ~/vision-active-docking-lab/proxy-env.sh` for that session. For APT use the proxy flags in the lab's `README.md`. The cached ROS image, build and verification commands can run offline. Close the Windows tunnel after downloads finish.
