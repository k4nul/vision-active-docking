import math
import pytest

from core.control import compute_fans


def test_deadzone_all_off():
    assert compute_fans(151, 128, 160, 120).fans.values() == (0, 0, 0, 0)


@pytest.mark.parametrize("position,push,pin", [
    ((50, 120), "PUSH_RIGHT", "west"),
    ((280, 120), "PUSH_LEFT", "east"),
    ((160, 20), "PUSH_DOWN", "north"),
    ((160, 220), "PUSH_UP", "south"),
])
def test_direction_and_single_channel(position, push, pin):
    result = compute_fans(*position, 160, 120)
    assert result.push == push
    assert getattr(result.fans, pin) == result.duty
    assert sum(result.fans.values()) == result.duty


def test_fine_limits_duty():
    assert compute_fans(30, 120, 160, 120, fine=True).duty <= 55


@pytest.mark.parametrize("x,y", [(math.nan, 10), (math.inf, 10), (-1, 10), (320, 10)])
def test_bad_position_rejected(x, y):
    with pytest.raises(ValueError):
        compute_fans(x, y, 160, 120)
