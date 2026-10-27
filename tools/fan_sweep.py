"""P0/P1: drive one channel at a time; requires explicit --enable-output."""
import argparse
import time

from core.protocol import FanDuty
from core.transport import SerialLink, open_arduino


CHANNELS = {"N": "north", "S": "south", "E": "east", "W": "west"}


def channel_duty(channel, level):
    return FanDuty(**{CHANNELS[channel]: level})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port", default="/dev/ttyACM0")
    p.add_argument("--channel", choices=[*CHANNELS, "ALL"], default="N")
    p.add_argument("--levels", type=int, nargs="+", default=[0, 50, 65, 85, 0])
    p.add_argument("--seconds", type=float, default=1.0)
    p.add_argument("--enable-output", action="store_true",
                   help="Required to energize physical fans (otherwise preview only)")
    args = p.parse_args()
    if args.seconds <= 0 or any(not 0 <= level <= 100 for level in args.levels):
        p.error("Each duty must be 0..100 and seconds must be positive")
    plan = [(ch, level) for ch in (CHANNELS if args.channel == "ALL" else [args.channel])
            for level in args.levels]
    for ch, level in plan:
        print(f"{ch}: {level}% for {args.seconds}s")
    if not args.enable_output:
        print("PREVIEW ONLY. Add --enable-output after electrical safety checks.")
        return
    with open_arduino(args.port) as port:
        link = SerialLink(port)
        link.arm()
        try:
            for ch, level in plan:
                end = time.monotonic() + args.seconds
                while time.monotonic() < end:
                    start = time.monotonic()
                    link.set_fans(channel_duty(ch, level))
                    time.sleep(max(0.0, 0.05 - (time.monotonic() - start)))
        finally:
            # Best effort; MCU will independently disarm after 300ms on link failure.
            try:
                link.stop()
            except Exception as exc:
                print(f"STOP ACK unavailable; verify hardware is OFF: {exc}")


if __name__ == "__main__":
    main()
