import pytest

from core.protocol import FanDuty, decode_frame
from core.transport import SerialLink, SerialLinkError


class MockSerial:
    def __init__(self):
        self.replies = []
        self.commands = []

    def write(self, packet):
        cmd, seq, duty = decode_frame(packet)
        self.commands.append((cmd, seq, duty))
        self.replies.append(f"@ACK,{seq}\n".encode())

    def readline(self):
        return self.replies.pop(0) if self.replies else b""


def test_arm_fan_stop_sequence():
    mock = MockSerial()
    link = SerialLink(mock, ack_timeout_s=0.05)
    with pytest.raises(SerialLinkError):
        link.set_fans(FanDuty(west=50))
    link.arm()
    link.set_fans(FanDuty(west=50))
    link.stop()
    assert [c[0] for c in mock.commands] == ["ARM", "F", "STOP"]
    assert mock.commands[1][2].west == 50
    assert not link.armed


def test_sequence_wrap():
    mock = MockSerial()
    link = SerialLink(mock, ack_timeout_s=0.05)
    link.sequence = 65535
    link.arm()
    link.set_fans(FanDuty())
    assert [c[1] for c in mock.commands] == [65535, 0]


def test_bad_ack_disarms():
    class BadSerial(MockSerial):
        def write(self, packet):
            self.replies.append(b"@ERR,CHECKSUM\n")
    link = SerialLink(BadSerial(), ack_timeout_s=0.05)
    with pytest.raises(SerialLinkError):
        link.arm()
    assert not link.armed
