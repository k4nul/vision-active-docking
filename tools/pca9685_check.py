"""HW-P0: read PCA9685 state or configure all channels OFF.

--read-only reads state without configuring the chip or changing outputs.
The default configures MODE/PRESCALE and full-OFF registers.
    python3 -m tools.pca9685_check --read-only
    python3 -m tools.pca9685_check            # real /dev/i2c-1
    python3 -m tools.pca9685_check --fake     # simulation
"""
import argparse

from core.pca9685 import MODE1_SLEEP, MODE2_INVRT, OSCILLATOR_HZ, PCA9685
from tools._hw import JsonlLog, add_common_args, load_config, open_bus


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    add_common_args(p)
    p.add_argument("--read-only", action="store_true",
                   help="Read all 16 channels and mode registers without changing outputs")
    args = p.parse_args(argv)
    cfg = load_config(args)
    a = cfg.actuator
    bus = open_bus(args, cfg)
    log = JsonlLog("pca9685-check", {"config": cfg.source, "fake": args.fake,
                                   "read_only": args.read_only},
                   enabled=not args.no_log)
    try:
        if not bus.probe(a.address):
            print(f"FAIL: no ACK from 0x{a.address:02X} on bus {a.bus}. "
                  "Check VCC=3.3 V, SDA/SCL pins 3/5, GND pin 6 and address jumpers.")
            log.write({"type": "result", "pass": False, "reason": "no ack"})
            return 1
        pca = PCA9685(bus, a.address)
        before = pca.snapshot()
        print(f"configured fan map: {a.channel_map}; OE GPIO: {a.oe_gpio}")
        if args.read_only:
            sleeping = bool(before["mode1"] & MODE1_SLEEP)
            inverted = bool(before["mode2"] & MODE2_INVRT)
            nominal_frequency = OSCILLATOR_HZ / (4096 * (before["prescale"] + 1))
            print(f"PCA9685 ACK at 0x{a.address:02X} on bus {a.bus}; "
                  f"MODE1=0x{before['mode1']:02X} MODE2=0x{before['mode2']:02X} "
                  f"PRE_SCALE={before['prescale']}")
            print(f"SLEEP={sleeping}; inverted={inverted}; "
                  f"nominal oscillator calculation={nominal_frequency:.2f} Hz")
            for channel, duty in enumerate(before["duty"]):
                print(f"CH{channel}: {duty:.2f}%")
            log.write({"type": "snapshot", "state": before,
                       "sleep": sleeping, "inverted": inverted,
                       "nominal_frequency_hz": nominal_frequency,
                       "oe_gpio": a.oe_gpio,
                       "channel_map": a.channel_map})
            print("READ-ONLY COMPLETE; physical OE level and PWM waveform need measurement")
            return 0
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
