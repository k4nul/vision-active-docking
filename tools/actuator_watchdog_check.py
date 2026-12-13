"""HW-P4 safety check of the PCA9685 actuator path (run with fan supply OFF first).

Checks, reading back PCA9685 registers each time:
  1. open() leaves all fan channels OFF
  2. a nonzero command before enable() is held OFF
  3. after enable() the commanded duty reaches the mapped channel
  4. when commands stop, the software watchdog turns outputs OFF in time
     and later commands stay OFF until a fresh enable()
  5. a duty above max_duty latches a fault, forces OFF and blocks enable()
  6. close() leaves all channels OFF
Confirm with a scope/LED on the gate signal, then repeat with fan power on.
    python3 -m tools.actuator_watchdog_check --fake
    python3 -m tools.actuator_watchdog_check --enable-output
"""
import argparse
import time

from core.actuator import ActuatorFault
from core.control import FAN_FIELDS as FOUR_FIELDS
from core.three_fan import FAN_FIELDS as THREE_FIELDS
from tools._hw import (JsonlLog, add_common_args, build_actuator, confirm_live,
                       load_config, raise_on_sigterm)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    add_common_args(p)
    p.add_argument("--channel", choices=(*THREE_FIELDS, *FOUR_FIELDS))
    p.add_argument("--duty", type=int, default=50)
    p.add_argument("--enable-output", action="store_true")
    args = p.parse_args(argv)
    cfg = load_config(args)
    if cfg.bench_only:
        p.error("four-fan bench config is for pca9685_check/pca_fan_sweep only")
    fields = FOUR_FIELDS if cfg.actuator.four_fan_bench else THREE_FIELDS
    channel = args.channel or next(iter(fields))
    if channel not in fields:
        p.error(f"--channel must be one of {', '.join(fields)} for this config")
    off = cfg.control.off
    duty_type = type(off)
    a = cfg.actuator
    if not 1 <= args.duty <= a.max_duty:
        p.error(f"--duty must be within 1..{a.max_duty}")
    timeout = a.command_timeout_s
    print(f"Channel {channel} (CH{a.channel_map[channel]}) at {args.duty}%, "
          f"watchdog timeout {timeout * 1000:.0f} ms")
    if not confirm_live(args, f"pulse {channel} at {args.duty}% and test the watchdog"):
        return 0

    raise_on_sigterm()
    actuator, bus = build_actuator(args, cfg)
    log = JsonlLog("actuator-watchdog-check", {"config": cfg.source, "fake": args.fake},
                   enabled=not args.no_log)
    duty = duty_type(**{fields[channel]: args.duty})
    results = []

    def record(name, ok, **detail):
        results.append(ok)
        print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail if detail else ''}")
        log.write({"type": "check", "name": name, "pass": ok, **detail})
        if not ok:
            raise ActuatorFault(f"Check failed: {name}")

    def all_off():
        return not any(actuator.read_outputs().values())

    try:
        actuator.open()
        record("open leaves outputs OFF", all_off(), outputs=actuator.read_outputs())

        actuator.command(duty)
        record("command before enable held OFF", all_off(), outputs=actuator.read_outputs())

        actuator.enable()
        actuator.start_watchdog_thread(period_s=0.01)
        for _ in range(10):
            actuator.command(duty)
            time.sleep(0.05)
        out = actuator.read_outputs()
        record("enabled command reaches channel",
               abs(out[channel] - args.duty) < 0.05
               and all(v == 0 for k, v in out.items() if k != channel), outputs=out)

        stopped = time.monotonic()
        while not all_off() and time.monotonic() - stopped < timeout + 1.0:
            time.sleep(0.002)
        latency = time.monotonic() - stopped
        record("watchdog turns outputs OFF", all_off() and latency <= timeout + 0.1,
               latency_ms=round(latency * 1000, 1), limit_ms=round((timeout + 0.1) * 1000))
        actuator.command(duty)
        record("no output after expiry without enable", all_off(),
               status=actuator.status()["last_error"])

        actuator.enable()
        try:
            actuator.command(duty_type(**{fields[channel]: a.max_duty + 1}))
            record("over-limit command faults", False)
        except (ActuatorFault, ValueError) as exc:
            record("over-limit command faults", all_off(), error=str(exc))
        try:
            actuator.enable()
            record("enable refused while fault latched", False)
        except ActuatorFault:
            record("enable refused while fault latched", all_off())
        actuator.clear_fault()
        actuator.command(off)
    except ActuatorFault as exc:
        results.append(False)
        print(f"CHECK STOPPED: {exc}")
        log.write({"type": "fault", "error": str(exc)})
    except KeyboardInterrupt:
        record("interrupted", False)
    finally:
        try:
            actuator.close()
            record("close leaves outputs OFF", all_off())
        except Exception as exc:
            print(f"ALL-OFF FAILED ({exc}); USE THE MANUAL FAN CUTOFF")
            results.append(False)
        log.close()
        bus.close()
    ok = all(results)
    print("WATCHDOG CHECK", "PASS" if ok else "FAIL",
          "(simulation)" if args.fake else "(confirm physical OFF separately)")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
