"""Four-fan PCA9685 actuator with explicit enable, command timeout and fault latch.

Safety contract (software side only):
- open(), close(), disable(), a fault and a watchdog expiry write all fans OFF.
- Nonzero output requires an explicit enable(); a watchdog expiry or a fault
  requires a fresh enable() (and clear_fault() after a fault).
- A duty above max_duty, an I2C error or a read-back mismatch latches a fault.
The PCA9685 holds its last output if this process dies. Keep the manual fan
power cutoff within reach; it is the real safety boundary.
"""
from math import isfinite
import threading
import time
from dataclasses import dataclass, field

from core.pca9685 import PCA9685
from core.protocol import FanDuty, OFF, ThreeFanDuty, THREE_OFF
from core.pca9685 import LinuxI2CBus

FAN_NAMES = ("N", "S", "E", "W")
FOUR_BENCH_MAP = {"N": 0, "S": 1, "E": 2, "W": 3}


@dataclass(frozen=True)
class ActuatorConfig:
    bus: int = 1
    address: int = 0x40
    pwm_frequency_hz: float = 200.0
    channel_map: dict = field(default_factory=lambda: {"N": 0, "S": 1, "E": 2, "W": 3})
    max_duty: int = 85
    command_timeout_s: float = 0.3
    verify_readback: bool = True
    oe_gpio: object = None
    four_fan_bench: bool = False  # Strict N/S/E/W PCA9685 layout
    bench_full_duty: bool = False  # Bench-only single-fan sweeps may reach 100% (student decision)
    closed_loop_full_duty: bool = False  # Four-fan closed loop may reach 100% (student decision, session 2026-12-14-1947)

    def __post_init__(self):
        if set(self.channel_map) not in (set(FAN_NAMES), {"F1", "F2", "F3"}):
            raise ValueError("Invalid channel map")
        if "F1" in self.channel_map and (self.channel_map != {"F1":0,"F2":1,"F3":2} or self.max_duty > 85 or self.command_timeout_s > 0.3 or not self.verify_readback or not 0 < self.pwm_frequency_hz <= 1000):
            raise ValueError("Invalid active three-fan safety configuration")
        if (self.bench_full_duty or self.closed_loop_full_duty) and not self.four_fan_bench:
            raise ValueError("full duty requires the four-fan bench layout")
        if self.four_fan_bench and (self.channel_map != FOUR_BENCH_MAP
                                    or self.max_duty > (100 if self.bench_full_duty or self.closed_loop_full_duty else 85) or self.command_timeout_s > 0.3 or not self.verify_readback or not 0 < self.pwm_frequency_hz <= 1000):
            raise ValueError("Invalid four-fan safety configuration")
        channels = list(self.channel_map.values())
        if len(set(channels)) != len(self.channel_map) or not all(type(c) is int and 0 <= c < 16 for c in channels):
            raise ValueError("channel_map needs four distinct PCA9685 channels 0..15")
        if type(self.max_duty) is not int or not 0 <= self.max_duty <= 100:
            raise ValueError("max_duty must be within 0..100")
        if not isfinite(self.command_timeout_s) or self.command_timeout_s <= 0:
            raise ValueError("command_timeout_s must be positive")


class ActuatorFault(RuntimeError):
    pass


class GpioOutputEnable:
    """PCA9685 OE (active low) on a BCM GPIO. Needs a pull-up so a released
    pin keeps outputs disabled; this is not an independent watchdog."""

    def __init__(self, pin):
        from gpiozero import DigitalOutputDevice
        self.device = DigitalOutputDevice(pin, active_high=False, initial_value=False)

    def enable(self):
        self.device.on()

    def disable(self):
        self.device.off()

    def close(self):
        self.device.off()
        self.device.close()


def _as_map(duty: FanDuty):
    return dict(zip(FAN_NAMES, duty.values()))


class FanActuator:
    def __init__(self, pca: PCA9685, cfg: ActuatorConfig = None,
                 output_enable=None, clock=time.monotonic):
        self.pca = pca
        self.cfg = cfg or ActuatorConfig()
        self.output_enable = output_enable
        self.names = ("F1", "F2", "F3") if "F1" in self.cfg.channel_map else FAN_NAMES
        self.three = self.names[0] == "F1"
        # strict: all-off writes every channel and unused channels are verified OFF
        self.strict = self.three or self.cfg.four_fan_bench
        if not self.strict and isinstance(self.pca.bus, LinuxI2CBus):
            raise ValueError("Legacy four-fan actuator cannot access real PCA9685")
        self.off = THREE_OFF if self.three else OFF
        self.unused = tuple(c for c in range(16) if c not in self.cfg.channel_map.values())
        self.clock = clock
        self.lock = threading.RLock()
        self.opened = False
        self.enabled = False
        self.faulted = False
        self.watchdog_expired = False
        self.last_error = ""
        self.last_command_at = None
        self.applied = self.off
        self.actual_frequency_hz = None
        self.sequence = 0
        self._thread = None
        self._stop = threading.Event()

    # -- lifecycle ---------------------------------------------------------
    def open(self):
        with self.lock:
            if self.output_enable is not None:
                self.output_enable.disable()
            self.actual_frequency_hz = self.pca.configure(self.cfg.pwm_frequency_hz)
            self._write_off()
            self.opened = True
            self.enabled = False
            return self

    def close(self):
        self.stop_watchdog_thread()
        with self.lock:
            try:
                self._write_off()
            finally:
                self.enabled = False
                self.opened = False
                if self.output_enable is not None:
                    self.output_enable.close()

    def __enter__(self):
        return self.open()

    def __exit__(self, *exc):
        self.close()

    # -- operator control --------------------------------------------------
    def enable(self):
        with self.lock:
            if not self.opened:
                raise ActuatorFault("Actuator not opened")
            if self.faulted:
                raise ActuatorFault(f"Fault latched ({self.last_error}); clear_fault() first")
            self._write_off()
            self.enabled = True
            self.watchdog_expired = False
            self.last_command_at = self.clock()
            if self.output_enable is not None:
                self.output_enable.enable()

    def disable(self, reason="operator disable"):
        with self.lock:
            self.enabled = False
            self.last_error = reason
            if self.output_enable is not None:
                self.output_enable.disable()
            self._write_off()

    def clear_fault(self):
        with self.lock:
            self.faulted = False
            self.last_error = ""

    # -- commands ----------------------------------------------------------
    def command(self, duty: FanDuty) -> FanDuty:
        """Apply a fresh four-fan command and return what was written."""
        with self.lock:
            if not self.opened:
                raise ActuatorFault("Actuator not opened")
            if type(duty) is not type(self.off):
                self._fault("Wrong command contract")
            self.sequence = (self.sequence + 1) % 65536
            if any(v > self.cfg.max_duty for v in duty.values()):
                self._fault(f"Duty {duty.values()} exceeds max {self.cfg.max_duty}")
            if not self.enabled or self.faulted:
                if any(duty.values()):
                    self.last_error = "Nonzero command while not enabled; held OFF"
                if self.applied != self.off or self.strict:
                    self._write_off()
                return self.off
            try:
                if self.three:
                    self.pca.set_duty(3, 0)
                for name, value in dict(zip(self.names, duty.values())).items():
                    self.pca.set_duty(self.cfg.channel_map[name], value)
                if self.cfg.verify_readback:
                    self._verify(duty)
            except ActuatorFault:
                raise
            except Exception as exc:
                self._fault(f"I2C error: {exc}")
            self.applied = duty
            self.last_command_at = self.clock()
            return duty

    def service(self):
        """Turn fans OFF if no fresh command arrived within the timeout."""
        with self.lock:
            if (self.enabled and self.last_command_at is not None
                    and self.clock() - self.last_command_at > self.cfg.command_timeout_s):
                self.watchdog_expired = True
                self.enabled = False
                self.last_error = "Command timeout; fresh enable required"
                if self.output_enable is not None:
                    self.output_enable.disable()
                self._write_off()
                return True
            return False

    def start_watchdog_thread(self, period_s=0.02):
        if self._thread is not None:
            return
        self._stop.clear()

        def run():
            while not self._stop.wait(period_s):
                try:
                    self.service()
                except Exception as exc:  # keep trying to reach OFF
                    self.last_error = f"Watchdog service error: {exc}"

        self._thread = threading.Thread(target=run, name="fan-watchdog", daemon=True)
        self._thread.start()

    def stop_watchdog_thread(self):
        if self._thread is not None:
            self._stop.set()
            self._thread.join(timeout=1.0)
            self._thread = None

    def status(self):
        with self.lock:
            age = None if self.last_command_at is None else self.clock() - self.last_command_at
            return {
                "link_ready": self.opened and not self.faulted,
                "armed": self.enabled,
                "watchdog_expired": self.watchdog_expired,
                "faulted": self.faulted,
                "sequence": self.sequence,
                "command_age_ms": None if age is None else round(age * 1000, 1),
                "applied": dict(zip(self.names,self.applied.values())),
                "pwm_frequency_hz": self.actual_frequency_hz,
                "last_error": self.last_error,
            }

    def read_outputs(self):
        """Read back the duty of each fan channel from the PCA9685."""
        with self.lock:
            return {name: round(self.pca.get_duty(ch), 2)
                    for name, ch in self.cfg.channel_map.items()}

    # -- internals ---------------------------------------------------------
    def _verify(self, duty):
        if self.strict and any(self.pca.get_duty(c) != 0 for c in self.unused):
            self._fault("Unused channel not OFF")
        for name, value in dict(zip(self.names, duty.values())).items():
            got = self.pca.get_duty(self.cfg.channel_map[name])
            if abs(got - value) > 0.05:
                self._fault(f"Read-back mismatch on {name}: wrote {value}, read {got:.2f}")

    def _write_off(self):
        self.pca.all_off() if self.strict else self.pca.all_off(self.cfg.channel_map.values())
        self.applied = self.off
        if self.cfg.verify_readback:
            outputs = {name: self.pca.get_duty(ch) for name, ch in self.cfg.channel_map.items()}
            if any(outputs.values()) or (self.strict and any(self.pca.get_duty(c) != 0 for c in self.unused)):
                self.faulted = True
                self.enabled = False
                self.last_error = f"Outputs not OFF after all-off: {outputs}"
                raise ActuatorFault(self.last_error)

    def _fault(self, message):
        self.faulted = True
        self.enabled = False
        self.last_error = message
        if self.output_enable is not None:
            try:
                self.output_enable.disable()
            except Exception:
                pass
        try:
            self._write_off()
        except Exception as exc:
            self.last_error = f"{message}; all-off also failed: {exc}"
        raise ActuatorFault(self.last_error)
