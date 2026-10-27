"""Host-side synchronous transport: explicit ARM, per-command ACK and STOP.

This is a P0-P2 bench transport, NOT a background ROS safety monitor.
Arduino enforces its own independent 300 ms watchdog.
"""
import time
from core.protocol import FanDuty, arm_frame, fan_frame, stop_frame


class SerialLinkError(RuntimeError):
    pass


class SerialLink:
    def __init__(self, serial_port, ack_timeout_s=0.2):
        if ack_timeout_s <= 0:
            raise ValueError("ack_timeout_s must be positive")
        self.port = serial_port
        self.ack_timeout_s = ack_timeout_s
        self.sequence = 0
        self.armed = False

    def _send(self, maker, *args):
        seq = self.sequence
        self.sequence = (self.sequence + 1) % 65536
        self.port.write(maker(seq, *args))
        deadline = time.monotonic() + self.ack_timeout_s
        while time.monotonic() < deadline:
            raw = self.port.readline()
            if not raw:
                continue
            line = raw.strip()
            if line.startswith(b"@ERR,"):
                self.armed = False
                raise SerialLinkError(line.decode("ascii", "replace"))
            if line == f"@ACK,{seq}".encode("ascii"):
                return
            if line.startswith(b"@ACK,"):
                self.armed = False
                raise SerialLinkError(f"Mismatched ACK: {line!r}")
            if line.startswith(b"@READY,"):
                self.armed = False
                raise SerialLinkError("Arduino reset; explicit re-arm required")
            self.armed = False
            raise SerialLinkError(f"Unexpected device response: {line!r}")
        self.armed = False
        raise SerialLinkError(f"No ACK for sequence {seq}")

    def arm(self):
        self.armed = False
        self._send(arm_frame)
        self.armed = True

    def set_fans(self, duty: FanDuty):
        if not self.armed:
            raise SerialLinkError("Not armed")
        self._send(fan_frame, duty)

    def stop(self):
        try:
            self._send(stop_frame)
        finally:
            self.armed = False


def open_arduino(port: str, baudrate: int = 115200, reset_wait_s: float = 2.0):
    """Caller owns returned pyserial handle; UNO may reset on port open."""
    import serial
    handle = serial.Serial(port, baudrate, timeout=0.05, write_timeout=0.2)
    time.sleep(reset_wait_s)
    handle.reset_input_buffer()
    return handle
