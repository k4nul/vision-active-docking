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
from dataclasses import replace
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
    p.add_argument("--expiry-only", action="store_true",
                   help="Run the expiry and OFF checks without the over-limit fault test")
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
    if cfg.actuator.max_duty >= 100:
        # A 100% cap leaves no valid duty above it, so the over-limit fault
        # path is checked with a 99% cap; the latch logic is the same.
        # Session 2026-12-14-1947.
        cfg = replace(cfg, actuator=replace(cfg.actuator, max_duty=99))
        print("Over-limit check uses a 99% cap (config max_duty is 100%).")
    a = cfg.actuator
    if not 1 <= args.duty <= a.max_duty:
        p.error(f"--duty must be within 1..{a.max_duty}")
    timeout = a.command_timeout_s
    limit = timeout + 0.1
    rate = 20
    print(f"Channel {channel} (CH{a.channel_map[channel]}) at {args.duty}%, "
          f"watchdog timeout {timeout * 1000:.0f} ms")
    if not confirm_live(args, f"pulse {channel} at {args.duty}% and test the watchdog"):
        return 0

    raise_on_sigterm()
    actuator, bus = build_actuator(args, cfg)
    log = JsonlLog("actuator-watchdog-check", {"config": cfg.source, "fake": args.fake,
                                                          "channel": channel, "duty": args.duty,
                                                          "timeout_s": timeout, "rate_hz": rate,
                                                          "actuator": a.__dict__},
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
        record("open leaves outputs OFF", all_off(), outputs=actuator.read_outputs(),
               frequency_hz=actuator.actual_frequency_hz)

        actuator.command(duty)
        record("command before enable held OFF", all_off(), outputs=actuator.read_outputs())

        actuator.enable()
        actuator.start_watchdog_thread(period_s=0.01)
        refresh_start = time.monotonic()
        for tick in range(10):
            delay = refresh_start + tick / rate - time.monotonic()
            if delay > 0:
                time.sleep(delay)
            if actuator.command(duty) != duty:
                raise ActuatorFault("Refresh command was not applied")
            log.write({"type": "refresh", "tick": tick, "t": actuator.last_command_at})
        last_command = actuator.last_command_at
        out = actuator.read_outputs()
        record("enabled command reaches channel",
               abs(out[channel] - args.duty) < 0.05
               and all(v == 0 for k, v in out.items() if k != channel), outputs=out)

        while True:
            outputs = actuator.read_outputs()
            read_at = time.monotonic()
            latency = read_at - last_command
            if not any(outputs.values()) or latency >= limit:
                break
            time.sleep(min(0.002, limit - latency))
        expired = actuator.status()["watchdog_expired"]
        record("watchdog turns outputs OFF",
               not any(outputs.values()) and expired and timeout <= latency <= limit,
               last_command_at=last_command, read_at=read_at, outputs=outputs,
               watchdog_expired=expired, latency_ms=round(latency * 1000, 1),
               limit_ms=round(limit * 1000, 1))
        actuator.command(duty)
        record("no output after expiry without enable", all_off(),
               status=actuator.status()["last_error"])

        if not args.expiry_only:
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
        final_outputs = None
        try:
            actuator.close()
            final_outputs = actuator.read_outputs()
            record("close leaves outputs OFF", not any(final_outputs.values()))
        except Exception as exc:
            print(f"ALL-OFF FAILED ({exc}); USE THE MANUAL FAN CUTOFF")
            results.append(False)
        exit_code = 0 if results and all(results) else 1
        log.write({"type": "summary", "exit_code": exit_code,
                   "outputs": final_outputs})
        log.close()
        bus.close()
    ok = exit_code == 0
    print("WATCHDOG CHECK", "PASS" if ok else "FAIL",
          "(simulation)" if args.fake else "(confirm physical OFF separately)")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
