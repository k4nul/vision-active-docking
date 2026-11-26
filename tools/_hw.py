"""Shared helpers for the Pi/PCA9685 hardware tools."""
import json
import signal
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from core import hw_config
from core.actuator import FanActuator, GpioOutputEnable
from core.pca9685 import PCA9685, FakePCA9685Bus, LinuxI2CBus

ROOT = Path(__file__).resolve().parent.parent
CAPTURES = ROOT / "captures" / "hw"

CHECKLIST = """\
LIVE OUTPUT CHECKLIST (operator at the bench):
  [ ] Fan supply wiring, MOSFET module and common ground inspected
  [ ] Manual fan power cutoff is within reach and tested
  [ ] Fans guarded, test volume clear, lines away from intakes
  [ ] For logic-only checks, the fan supply is physically OFF
"""


def add_common_args(parser):
    parser.add_argument("--config", help="Target YAML (default config/hardware-rpi-pca9685.yaml)")
    parser.add_argument("--fake", action="store_true",
                        help="Use the simulated PCA9685 (no hardware access)")
    parser.add_argument("--bus", type=int, help="I2C bus number override")
    parser.add_argument("--address", type=lambda s: int(s, 0), help="PCA9685 address override")
    parser.add_argument("--freq", type=float, help="PWM frequency override, Hz (24..1526)")
    parser.add_argument("--no-log", action="store_true", help="Do not write captures/hw logs")


def load_config(args):
    cfg = hw_config.load(args.config)
    overrides = {key: getattr(args, arg, None)
                 for key, arg in (("bus", "bus"), ("address", "address"),
                                  ("pwm_frequency_hz", "freq"))}
    overrides = {k: v for k, v in overrides.items() if v is not None}
    if overrides:
        from dataclasses import replace
        cfg = replace(cfg, actuator=replace(cfg.actuator, **overrides))
    return cfg


def open_bus(args, cfg):
    if args.fake:
        return FakePCA9685Bus(cfg.actuator.address)
    return LinuxI2CBus(cfg.actuator.bus)


def build_actuator(args, cfg, bus=None):
    bus = bus or open_bus(args, cfg)
    oe = None
    if cfg.actuator.oe_gpio is not None and not args.fake:
        oe = GpioOutputEnable(int(cfg.actuator.oe_gpio))
    return FanActuator(PCA9685(bus, cfg.actuator.address), cfg.actuator, oe), bus


def confirm_live(args, what):
    """Return True only for --enable-output plus a typed operator confirmation."""
    if not getattr(args, "enable_output", False):
        print("PREVIEW ONLY: no nonzero PWM will be written. "
              "Add --enable-output after the bench checks.")
        return False
    if args.fake:
        print("FAKE PCA9685: live path exercised in simulation only.")
        return True
    print(CHECKLIST)
    print(f"About to: {what}")
    if not sys.stdin.isatty():
        raise SystemExit("Live output needs an operator at an interactive terminal "
                         "(use ssh -t).")
    if input("Type ENABLE to continue: ").strip() != "ENABLE":
        raise SystemExit("Not confirmed; outputs stay OFF.")
    return True


def raise_on_sigterm():
    def handler(signum, frame):
        raise KeyboardInterrupt(f"signal {signum}")
    signal.signal(signal.SIGTERM, handler)
    if hasattr(signal, "SIGHUP"):
        signal.signal(signal.SIGHUP, handler)


def git_revision():
    try:
        rev = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"],
                             capture_output=True, text=True, timeout=5).stdout.strip()
        dirty = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain"],
                               capture_output=True, text=True, timeout=5).stdout.strip()
        return rev + ("+dirty" if dirty else "") if rev else "unknown"
    except (OSError, subprocess.SubprocessError):
        return "unknown"


class JsonlLog:
    """captures/hw/<stamp>-<name>.jsonl, one JSON record per line."""

    def __init__(self, name, header, enabled=True):
        self.path = None
        self.handle = None
        if enabled:
            CAPTURES.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            self.path = CAPTURES / f"{stamp}-{name}.jsonl"
            self.handle = open(self.path, "w", encoding="utf-8")
        self.write({"type": "header", "tool": name, "revision": git_revision(),
                    "wall_time": datetime.now().isoformat(timespec="seconds"),
                    "argv": sys.argv[1:], **header})

    def write(self, record):
        if self.handle:
            record.setdefault("t_mono", round(time.monotonic(), 4))
            self.handle.write(json.dumps(record, default=str) + "\n")
            self.handle.flush()

    def close(self):
        if self.handle:
            self.handle.close()
            print(f"log: {self.path}")
