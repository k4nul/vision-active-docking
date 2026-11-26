"""HW-P0 step 1: configure the PCA9685, force every channel OFF and read back.

Writes only MODE/PRESCALE and full-OFF registers; never a nonzero duty.
    python3 -m tools.pca9685_check            # real /dev/i2c-1
    python3 -m tools.pca9685_check --fake     # simulation
"""
import argparse

from core.pca9685 import PCA9685
from tools._hw import JsonlLog, add_common_args, load_config, open_bus


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    add_common_args(p)
    args = p.parse_args(argv)
    cfg = load_config(args)
    a = cfg.actuator
    bus = open_bus(args, cfg)
    log = JsonlLog("pca9685-check", {"config": cfg.source, "fake": args.fake},
                   enabled=not args.no_log)
    try:
        if not bus.probe(a.address):
            print(f"FAIL: no ACK from 0x{a.address:02X} on bus {a.bus}. "
                  "Check VCC=3.3 V, SDA/SCL pins 3/5, GND pin 6 and address jumpers.")
            log.write({"type": "result", "pass": False, "reason": "no ack"})
            return 1
        pca = PCA9685(bus, a.address)
        before = pca.snapshot()
        freq = pca.configure(a.pwm_frequency_hz)
        pca.all_off()
        after = pca.snapshot()
        fan_channels = {name: after["duty"][ch] for name, ch in a.channel_map.items()}
        ok = not any(after["duty"])
        print(f"PCA9685 0x{a.address:02X}: MODE1 0x{before['mode1']:02X}->0x{after['mode1']:02X} "
              f"MODE2 0x{after['mode2']:02X} PRESCALE {after['prescale']} (~{freq:.1f} Hz)")
        print(f"fan channels {fan_channels}; all 16 channels OFF: {ok}")
        log.write({"type": "result", "pass": ok, "before": before, "after": after,
                   "frequency_hz": freq})
        print("PASS" if ok else "FAIL")
        return 0 if ok else 1
    finally:
        log.close()
        bus.close()


if __name__ == "__main__":
    raise SystemExit(main())
