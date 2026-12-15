"""HW-P0/HW-P2: PCA9685 fan sweep, one channel at a time or a chosen combination.

Preview by default. Live output needs --enable-output and a typed confirmation.
Commands are refreshed at ~20 Hz; the software watchdog turns fans OFF if the
loop stalls. Ctrl+C, errors and exit write all channels OFF.

    python3 -m tools.pca_fan_sweep --channel F1                         # preview
    python3 -m tools.pca_fan_sweep --channel F1 --enable-output --ask   # HW-P0
    python3 -m tools.pca_fan_sweep --channel ALL --levels 0 60 0 --enable-output
    python3 -m tools.pca_fan_sweep --combo F1=60,F2=60 --seconds 2 --enable-output
    python3 -m tools.pca_fan_sweep --config config/hardware-rpi-pca9685-4fan.yaml --channel N
"""
import argparse
import json
from math import isfinite
import select
import subprocess
import sys
import time

from core.actuator import ActuatorFault
from core.three_fan import FAN_FIELDS as THREE_FIELDS
from core.protocol import ThreeFanDuty, THREE_OFF, FanDuty as FourFanDuty, OFF as FOUR_OFF

FOUR_FIELDS = {"N": "north", "S": "south", "E": "east", "W": "west"}
# Selected from the loaded config in main(): three-fan (F1..F3) or four-fan bench (N/S/E/W).
FAN_FIELDS, FanDuty, OFF = THREE_FIELDS, ThreeFanDuty, THREE_OFF


def select_contract(four):
    global FAN_FIELDS, FanDuty, OFF
    FAN_FIELDS, FanDuty, OFF = ((FOUR_FIELDS, FourFanDuty, FOUR_OFF) if four
                                else (THREE_FIELDS, ThreeFanDuty, THREE_OFF))
from tools._hw import (JsonlLog, add_common_args, build_actuator, confirm_live,
                       load_config, raise_on_sigterm)


def parse_combo(text):
    duty = {}
    for item in text.split(","):
        name, _, value = item.partition("=")
        name = name.strip().upper()
        if name not in FAN_FIELDS or not value.strip().isdigit():
            raise ValueError(f"Bad combo item {item!r}; use names {'/'.join(FAN_FIELDS)}, e.g. "
                             f"{list(FAN_FIELDS)[0]}=60")
        duty[FAN_FIELDS[name]] = int(value)
    return FanDuty(**duty)


def build_plan(args):
    if args.combo:
        combo = parse_combo(args.combo)
        return [("combo", combo), ("combo", OFF)]
    if args.channel != "ALL" and args.channel not in FAN_FIELDS:
        raise ValueError(f"--channel must be one of {', '.join(FAN_FIELDS)} or ALL for this config")
    names = list(FAN_FIELDS) if args.channel == "ALL" else [args.channel]
    return [(n, FanDuty(**{FAN_FIELDS[n]: level})) for n in names for level in args.levels]


def start_camera_capture(args):
    source = "synthetic:none" if args.fake else "picamera"
    command = [sys.executable, "-m", "tools.camera_check", "--source", source,
               "--seconds", "25", "--save", "500", "--startup-window", "1",
               "--defer-save", "--announce-ready"]
    if args.camera_exposure_us is not None:
        command.extend(["--exposure-us", str(args.camera_exposure_us)])
    if args.camera_gain is not None:
        command.extend(["--gain", str(args.camera_gain)])
    if args.config:
        command.extend(["--config", args.config])
    return subprocess.Popen(command, stdout=subprocess.PIPE, text=True,
                            stdin=subprocess.DEVNULL, start_new_session=True)


def wait_for_camera(camera):
    readable, _, _ = select.select([camera.stdout], [], [], 15.0)
    if not readable:
        raise ActuatorFault("Camera did not send its first frame within 15 seconds")
    ready = camera.stdout.readline()
    if not ready.startswith("CAMERA_READY "):
        raise ActuatorFault("Camera exited before sending its first valid frame")
    return json.loads(ready.removeprefix("CAMERA_READY "))


def finish_camera(camera, interrupted):
    if interrupted and camera.poll() is None:
        camera.terminate()
    try:
        output, _ = camera.communicate(timeout=3 if interrupted else 45)
    except (subprocess.TimeoutExpired, KeyboardInterrupt):
        camera.kill()
        camera.communicate()
        raise ActuatorFault("Camera capture did not finish")
    print(output, end="")
    if camera.returncode and not interrupted:
        raise ActuatorFault(f"Camera capture exited with code {camera.returncode}")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    add_common_args(p)
    p.add_argument("--channel", type=str.upper, choices=[*THREE_FIELDS, *FOUR_FIELDS, "ALL"],
                   help="F1..F3 (three-fan config) or N/S/E/W (four-fan bench config); "
                        "default: first fan")
    p.add_argument("--levels", type=int, nargs="+", default=[0, 50, 65, 85, 0])
    p.add_argument("--combo", help="Simultaneous duties, e.g. F1=60,F2=60")
    p.add_argument("--seconds", type=float, default=2.0, help="Hold time per step")
    p.add_argument("--rate", type=float, default=20.0, help="Command refresh rate, Hz")
    p.add_argument("--ask", action="store_true",
                   help="After each step, turn OFF and record an operator observation")
    p.add_argument("--continuous", action="store_true",
                   help="Keep outputs enabled between steps to measure hold duty")
    p.add_argument("--capture-camera", action="store_true",
                   help="Start the camera after operator approval, then run a single 0/duty/0 sweep")
    p.add_argument("--camera-exposure-us", type=int,
                   help="With --capture-camera: fixed camera exposure in microseconds")
    p.add_argument("--camera-gain", type=float,
                   help="With --capture-camera: fixed camera analogue gain")
    p.add_argument("--allow-full-duty", action="store_true",
                   help="Bench only: allow one single-fan step above 85%% (up to 100%%), each step <= 5 s")
    p.add_argument("--enable-output", action="store_true",
                   help="Write nonzero PWM (otherwise preview only)")
    args = p.parse_args(argv)
    if (args.camera_exposure_us is not None or args.camera_gain is not None) and not args.capture_camera:
        p.error("--camera-exposure-us/--camera-gain require --capture-camera")
    if args.continuous and args.ask:
        p.error("--continuous cannot be combined with --ask, which stops each step")
    cfg = load_config(args)
    select_contract(cfg.actuator.four_fan_bench)
    if args.channel is None:
        args.channel = list(FAN_FIELDS)[0]
    try:
        plan = build_plan(args)
    except ValueError as exc:
        p.error(str(exc))
    top = max(max(d.values()) for _, d in plan)
    if args.allow_full_duty:
        over = [d for _, d in plan if max(d.values()) > 85]
        if (not cfg.actuator.four_fan_bench or args.combo or args.channel == "ALL"
                or args.continuous or args.seconds > 5 or len(over) > 1):
            p.error("--allow-full-duty needs the four-fan bench config, one fan, at most one step "
                    "above 85% and steps of 5 s or less")
        from dataclasses import replace
        cfg = replace(cfg, actuator=replace(cfg.actuator, max_duty=100, bench_full_duty=True))
    if not isfinite(args.seconds) or args.seconds <= 0 or not 1 <= args.rate <= 100:
        p.error("seconds must be positive and rate within 1..100 Hz")
    # Without --allow-full-duty the bench sweep stays at 85% even when the
    # closed loop may reach 100% (session 2026-12-14-1947).
    cap = cfg.actuator.max_duty if args.allow_full_duty else min(cfg.actuator.max_duty, 85)
    if any(not 0 <= lv <= 100 for lv in args.levels) or top > cap:
        p.error(f"Duties must be within 0..{cap} (max_duty_percent)")

    if args.capture_camera and (args.ask or args.continuous or args.combo or args.channel == "ALL"
                                or len(args.levels) != 3 or args.levels[0] != 0
                                or not top or args.levels[-1] != 0 or args.seconds * 3 >= 25):
        p.error("--capture-camera requires one fan, a 0/duty/0 sweep shorter than 25 seconds, "
                "and automatic step transitions")

    a = cfg.actuator
    print(f"PCA9685 0x{a.address:02X} bus {a.bus}, {a.pwm_frequency_hz:g} Hz, "
          f"channels {a.channel_map}, timeout {a.command_timeout_s * 1000:.0f} ms")
    for label, duty in plan:
        print(f"  {label:>5}: {','.join(FAN_FIELDS)}={duty.values()} for {args.seconds:g}s")
    live = confirm_live(args, f"drive {len(plan)} sweep steps up to {top}% duty")
    if not live:
        return 0

    raise_on_sigterm()
    actuator, bus = build_actuator(args, cfg)
    log = JsonlLog("pca-fan-sweep", {"config": cfg.source, "fake": args.fake,
                                     "actuator": a.__dict__, "rate_hz": args.rate,
                                     "steps": len(plan), "capture_camera": args.capture_camera,
                                     "allow_full_duty": args.allow_full_duty},
                   enabled=not args.no_log)
    period = 1.0 / args.rate
    camera = None
    exit_code = 0
    try:
        actuator.open()
        actuator.start_watchdog_thread()
        log.write({"type": "open", "frequency_hz": actuator.actual_frequency_hz,
                   "outputs": actuator.read_outputs()})
        if args.capture_camera:
            print("Waiting for the camera; all fan outputs are OFF.", flush=True)
            camera = start_camera_capture(args)
            log.write({"type": "camera_ready", **wait_for_camera(camera)})
        for index, (label, duty) in enumerate(plan):
            if not args.continuous or index == 0:
                actuator.enable()
            print(f"step {index} starting: {label} {duty.values()}", flush=True)
            samples = []
            start = time.monotonic()
            while time.monotonic() - start < args.seconds:
                tick = time.monotonic()
                if camera is not None and camera.poll() is not None:
                    raise ActuatorFault("Camera stopped during the sweep")
                applied = actuator.command(duty)
                if camera is not None and applied != duty:
                    raise ActuatorFault("Synchronized fan command was not applied")
                if camera is not None and not samples and any(duty.values()):
                    print(f"{label} fan command applied. Release the object now.", flush=True)
                    log.write({"type": "release_cue", "label": label,
                               "applied_at": actuator.last_command_at})
                samples.append({"tick": len(samples), "t": tick})
                time.sleep(max(0.0, period - (time.monotonic() - tick)))
            outputs = actuator.read_outputs()
            record = {"type": "step", "index": index, "label": label,
                      "duty": dict(zip(FAN_FIELDS, duty.values())), "readback": outputs,
                      "seconds": args.seconds, "status": actuator.status(), "samples": samples}
            print(f"step {index}: {label} {duty.values()} readback {outputs}")
            if args.ask:
                actuator.disable("step complete")
                record["operator"] = input(
                    "  observation (e.g. 'started', 'no spin', 'hum'): ").strip()
            log.write(record)
    except (ActuatorFault, OSError) as exc:
        print(f"FAULT: {exc}")
        log.write({"type": "fault", "error": str(exc)})
        exit_code = 2
    except KeyboardInterrupt:
        print("Interrupted; outputs OFF")
        log.write({"type": "interrupted"})
        exit_code = 130
    finally:
        outputs = None
        try:
            actuator.close()
            outputs = actuator.read_outputs()
        except Exception as exc:
            print(f"ALL-OFF FAILED ({exc}); USE THE MANUAL FAN CUTOFF")
            exit_code = exit_code or 2
        try:
            if camera is not None:
                finish_camera(camera, interrupted=bool(exit_code))
        except ActuatorFault as exc:
            print(f"FAULT: {exc}")
            log.write({"type": "fault", "error": str(exc)})
            exit_code = exit_code or 2
        finally:
            if outputs is not None:
                log.write({"type": "close", "outputs": outputs})
            log.close()
            bus.close()
    if not exit_code:
        print("SWEEP COMPLETE")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
