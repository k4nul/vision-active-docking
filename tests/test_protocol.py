import pytest

from core.protocol import FanDuty, OFF, arm_frame, stop_frame, fan_frame, decode_frame


@pytest.mark.parametrize("seq", [0, 1, 255, 65535])
def test_round_trip(seq):
    duty = FanDuty(north=12, east=85)
    assert decode_frame(fan_frame(seq, duty)) == ("F", seq, duty)
    assert decode_frame(arm_frame(seq)) == ("ARM", seq, None)
    assert decode_frame(stop_frame(seq)) == ("STOP", seq, None)
    assert OFF.values() == (0, 0, 0, 0)


@pytest.mark.parametrize("bad", [True, 1.2, -1, 65536])
def test_sequence_validation(bad):
    with pytest.raises(ValueError):
        arm_frame(bad)


@pytest.mark.parametrize("bad", [101, -1, 1.5, True])
def test_duty_validation(bad):
    with pytest.raises(ValueError):
        FanDuty(west=bad)


def test_checksum_tamper():
    frame = fan_frame(8, FanDuty(west=70))
    with pytest.raises(ValueError):
        decode_frame(frame.replace(b"70", b"71"))


@pytest.mark.parametrize("frame", [
    b"F,1,0,0,0,0\n",
    b"$F,1,0,0,0,0*00\n",
    b"$BAD,1*00\n",
    b"$F,1,0,0,0,0*0\n",
])
def test_invalid_packet(frame):
    with pytest.raises(ValueError):
        decode_frame(frame)
