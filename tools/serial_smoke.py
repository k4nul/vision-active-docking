"""P2: serial/ACK/watchdog bench test. A live fan requires --enable-output."""
import argparse
import time

from core.protocol import FanDuty
from core.transport import SerialLink, open_arduino


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port", default="/dev/ttyACM0")
    p.add_argument("--seconds", type=float, default=0.75)
    p.add_argument("--enable-output", action="store_true")
    args = p.parse_args()
    if not 0 < args.seconds <= 5:
        p.error("--seconds must be within (0,5]")
    if not args.enable_output:
        print("Preview: ARM, send W=60% at 20Hz, stop commands, observe MCU TIMEOUT.")
        print("Use --enable-output only when fan assembly is electrically safe.")
        return
    with open_arduino(args.port) as port:
        link = SerialLink(port)
        try:
            link.arm()
            stop_at = time.monotonic() + args.seconds
            while time.monotonic() < stop_at:
                start = time.monotonic()
                link.set_fans(FanDuty(west=60))
                time.sleep(max(0.0, 0.05 - (time.monotonic() - start)))
            print("Commands stopped: MCU must force all channels OFF within 300ms.")
            time.sleep(0.65)
            lines = port.read_all().decode("ascii", "replace")
            if "@ERR,TIMEOUT" not in lines:
                raise RuntimeError(f"Watchdog TIMEOUT not confirmed by device: {lines!r}")
            print("PASS: firmware reported watchdog timeout")
        finally:
            try:
                link.stop()
            except Exception as exc:
                print(f"Stop acknowledgement failed; watchdog must stop fans: {exc}")


if __name__ == "__main__":
    main()
