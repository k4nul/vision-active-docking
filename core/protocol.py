"""ASCII v1: $BODY*XX\n with XOR-8 of BODY (not CRC-8)."""
from dataclasses import dataclass


@dataclass(frozen=True)
class FanDuty:
    north: int = 0
    south: int = 0
    east: int = 0
    west: int = 0

    def __post_init__(self):
        if any(type(x) is not int or not 0 <= x <= 100 for x in self.values()):
            raise ValueError("Each fan duty must be an integer in 0..100")

    def values(self):
        return self.north, self.south, self.east, self.west


OFF = FanDuty()


def _sequence(seq: int):
    if type(seq) is not int or not 0 <= seq <= 65535:
        raise ValueError("Sequence must be integer 0..65535")
    return seq


def _encode(body: str) -> bytes:
    data = body.encode("ascii")
    checksum = 0
    for byte in data:
        checksum ^= byte
    return b"$" + data + f"*{checksum:02X}\n".encode("ascii")


def arm_frame(seq: int) -> bytes:
    return _encode(f"ARM,{_sequence(seq)}")


def stop_frame(seq: int) -> bytes:
    return _encode(f"STOP,{_sequence(seq)}")


def fan_frame(seq: int, duty: FanDuty) -> bytes:
    if type(duty) is not FanDuty:
        raise ValueError('Serial protocol requires legacy four-fan duty')
    _sequence(seq)
    return _encode("F," + str(seq) + "," + ",".join(map(str, duty.values())))


def _uint(s: str, maximum: int) -> int:
    if not s or not s.isascii() or not s.isdecimal():
        raise ValueError("Expected unsigned decimal integer")
    value = int(s)
    if value > maximum:
        raise ValueError("Integer out of range")
    return value


def decode_frame(data: bytes):
    """Return (command, sequence, FanDuty|None); reject malformed frames."""
    if not 6 <= len(data) <= 79 or not data.startswith(b"$") or not data.endswith(b"\n"):
        raise ValueError("Invalid framing or frame length")
    try:
        body, checksum_text = data[1:-1].decode("ascii").rsplit("*", 1)
        if len(checksum_text) != 2:
            raise ValueError("Invalid checksum width")
        checksum = 0
        for byte in body.encode("ascii"):
            checksum ^= byte
        if int(checksum_text, 16) != checksum:
            raise ValueError("Checksum mismatch")
        fields = body.split(",")
        if len(fields) == 2 and fields[0] in ("ARM", "STOP"):
            return fields[0], _uint(fields[1], 65535), None
        if len(fields) == 6 and fields[0] == "F":
            return "F", _uint(fields[1], 65535), FanDuty(
                *(_uint(item, 100) for item in fields[2:])
            )
    except (UnicodeError, ValueError) as exc:
        raise ValueError(f"Malformed frame: {exc}") from exc
    raise ValueError("Unknown command or wrong field count")


@dataclass(frozen=True)
class ThreeFanDuty:
    """Active PCA9685 command; never a legacy Serial packet."""
    f1: int = 0
    f2: int = 0
    f3: int = 0

    def __post_init__(self):
        if any(type(v) is not int or not 0 <= v <= 100 for v in self.values()):
            raise ValueError("Three fan duties must be integers in 0..100")

    def values(self):
        return self.f1, self.f2, self.f3


THREE_OFF = ThreeFanDuty()
