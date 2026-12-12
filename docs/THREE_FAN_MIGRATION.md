# Three-fan software migration

## Active interface

F1=CH0, F2=CH1, F3=CH2; CH3 is disconnected and OFF. All other unused PCA9685 channels are checked OFF. The previous four-field FanDuty/FanCommand and Arduino serial firmware are retained as legacy, not an active hardware control interface. The Pi active configuration is config/hardware-rpi-pca9685.yaml.

## Allocation

Let e=(target_x-current_x,target_y-current_y) in camera pixels. Outside the dead zone the existing near/mid/far policy determines requested strength. For each pair of effective PUSH unit vectors v_i=(cos θ_i,sin θ_i) and v_j, solve a_i v_i+a_j v_j=u by a 2x2 inverse; discard negative coefficients. The largest angular gap must be less than 180 degrees to cover every direction. Scale both coefficients by the same factor when force caps are exceeded; this preserves the continuous model direction. Inverse force interpolation converts each coefficient to duty, then integer quantization and a directional error check are applied. A physically unrealizable candidate (including below-minimum duty or excessive quantization error) returns OFF with a diagnostic note, rather than pretending to deliver the requested vector.

The default 0/120/240-degree geometry, unit gains and linear force curves are synthetic assumptions. Calibrate effective camera-space directions, not mechanical mounting azimuths. Each fan can specify a nondecreasing piecewise-linear curve covering the configured duty cap, including a zero-force plateau. Until rotor state is measured, the controller conservatively uses the larger of start/hold thresholds. Nonzero duties below this threshold inhibit the whole command; continuous full-circle coverage is not proof of physical coverage after calibration. The 85% max, 200 ms observation freshness and 300 ms command watchdog remain in effect.

## ROS2

- Synthetic: synthetic.launch.py uses synthetic_vision, decision_control and fake command_sink. Topics /dock/sim/observation, /dock/sim/state, /dock/sim/fan_command, /dock/sim/actuator_status.
- Hardware IPC: hardware.launch.py uses vision_bridge, decision_control and command_sink in IPC mode; corresponding /dock/* topics. ThreeFanCommand carries f1/f2/f3, sequence, timestamp and force_off. ThreeFanStatus reports applied duty, link, arm, timeout, fault and unused-channel state. An unavailable host status is unknown, not verified OFF.
- Two host processes perform camera capture/vision and actuator access separately; local Unix datagrams use monotonic time on the same kernel and a private shared directory. No hardware access occurs in the ROS launch itself. Do not use this IPC across different machines or kernels.

## Non-actuating commands

With Jazzy sourced and both ROS packages built, use:
```bash
ros2 launch active_docking_sim synthetic.launch.py
ros2 topic echo /dock/sim/fan_command
```

For host IPC integration on a single Linux machine, use a new private directory, shared with the container if applicable. The path and UID must agree, and the socket directory must be mode 0700. Run each in a separate terminal, from the repository root on the host or sourced ROS workspace in the container:
```bash
# Host: fake PCA9685 only
python3 -m tools.ros_host_bridge actuator --socket-dir /tmp/active-docking-ipc --enable-output --no-log
# ROS: no device passthrough needed
ros2 launch active_docking_sim hardware.launch.py socket_dir:=/tmp/active-docking-ipc
# Host: synthetic input (start after observation.sock exists)
python3 -m tools.ros_host_bridge vision --socket-dir /tmp/active-docking-ipc --source synthetic
```
The fake enable flag cannot open a real board unless --real-board is separately specified. Use a fresh directory if a dead process left a socket, or confirm ownership and process termination before removing stale sockets. Keep DDS in a controlled local domain; the shared directory is not an authentication system. Ensure a rootless container has the same effective host UID and sees the same directory path. A Pi deployment must verify these assumptions.

## Physical work still required

Do not energize the fans or attempt closed-loop operation before the student approves the HW-P0 plan, wiring, emergency cutoff, driver polarity and default-OFF behavior. First test with fan supply isolated; test individual channel output and CH3 OFF, then supervised low-duty single-fan operation. Measure actual start/hold duty, power/current/temperature, direction/force and camera mapping, then update candidate configuration and rerun allocation tests. For actual capture use --source picamera only on the Pi host. Real actuator access requires --real-board and explicit operator authorization for nonzero output; no remote or unattended operation is authorized by this document. A PCA9685 may retain PWM on host failure; software timeout is not an independent hardware cutoff. Stop at the first electrical or mechanical anomaly.

## Verification

Run pytest, fake PWM tools, synthetic launch and IPC launch tests before physical work; the registered deterministic direction sweep uses a virtual tick, not elapsed time. Record real run evidence and results through the course Harness; numerical test results belong to the session and experiment records, not this design contract.
