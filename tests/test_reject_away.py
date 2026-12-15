"""REJECT guidance pushes away from the ACCEPT target, not across it."""
import math

import pytest

from core import hw_config
from core.control import reject_away_target
from core.decision import DecisionEngine
from core.runtime import DockingController
from tools import continuous_demo as app

CFG = hw_config.load(app.CONFIG)
CTL = CFG.control
ACCEPT = CFG.accept_target


def push(duty):
    """Resultant push direction of a four-fan command in camera coordinates."""
    x = y = 0.0
    for value, fan in zip(duty.values(), CTL.geometry):
        x += value * math.cos(math.radians(fan.direction_deg))
        y += value * math.sin(math.radians(fan.direction_deg))
    return x, y


def test_four_fan_config_uses_away_policy():
    assert CFG.reject_policy == "away_from_accept"
    assert hw_config.load("config/hardware-rpi-pca9685.yaml").reject_policy == "fixed"


@pytest.mark.parametrize("point", [(95, 168), (300, 30), (40, 20), (280, 220), (189, 200)])
def test_target_lies_on_the_border_beyond_the_object(point):
    tx, ty = reject_away_target(*point, ACCEPT, CTL)
    assert 0 <= tx <= CTL.width - 1 and 0 <= ty <= CTL.height - 1
    assert min(tx, CTL.width - 1 - tx, ty, CTL.height - 1 - ty) < 1e-6
    ox, oy = point[0] - ACCEPT[0], point[1] - ACCEPT[1]
    gx, gy = tx - ACCEPT[0], ty - ACCEPT[1]
    assert abs(ox * gy - oy * gx) < 1e-6 * math.hypot(gx, gy) * math.hypot(ox, oy) + 1e-6
    assert ox * gx + oy * gy > 0 and math.hypot(gx, gy) >= math.hypot(ox, oy) - 1e-6


def test_dead_zone_falls_back_to_fixed_target():
    assert reject_away_target(ACCEPT[0] + 5, ACCEPT[1] - 5, ACCEPT, CTL) is None
    ctl = DockingController(CTL, ACCEPT, CFG.reject_target, engine=DecisionEngine(),
                            reject_policy="away_from_accept")
    assert ctl.target("REJECT", ACCEPT[0] + 5, ACCEPT[1]) == tuple(CFG.reject_target)


def test_fixed_policy_and_accept_are_unchanged():
    fixed = DockingController(CTL, ACCEPT, CFG.reject_target, engine=DecisionEngine())
    away = DockingController(CTL, ACCEPT, CFG.reject_target, engine=DecisionEngine(),
                             reject_policy="away_from_accept")
    assert fixed.target("REJECT", 95, 168) == tuple(CFG.reject_target)
    assert away.target("ACCEPT", 95, 168) == fixed.target("ACCEPT", 95, 168) == tuple(ACCEPT)
    with pytest.raises(ValueError):
        DockingController(CTL, ACCEPT, CFG.reject_target, reject_policy="sideways")


def test_bad_policy_in_config_is_refused(tmp_path):
    text = open(app.CONFIG).read().replace("reject_policy: away_from_accept",
                                           "reject_policy: sideways")
    path = tmp_path / "bad.yaml"
    path.write_text(text)
    with pytest.raises(ValueError):
        hw_config.load(str(path))


@pytest.mark.parametrize("point", [(95, 168), (300, 30), (60, 40), (260, 200)])
def test_reject_command_pushes_away_from_accept(point):
    ctl = app.make_controller(CFG)
    fans = app.compute_fans(*point, *ctl.target("REJECT", *point), CTL).fans
    px, py = push(fans)
    assert px * (point[0] - ACCEPT[0]) + py * (point[1] - ACCEPT[1]) > 0


def test_held_unmarked_object_is_pushed_away_from_accept():
    from tests.test_held import REJECT_FRAMES, Run, held
    run = Run()
    frames = run.feed(held(tag=None), REJECT_FRAMES + 4)
    assert frames[-1][0] == "REJECT" and any(frames[-1][2].values())
    point = run.demo.held.out[1:]
    px, py = push(frames[-1][2])
    assert px * (point[0] - ACCEPT[0]) + py * (point[1] - ACCEPT[1]) > 0


@pytest.mark.parametrize("point", [(100, 230), (20, 150), (300, 20), (189, 225)])
def test_reject_near_the_border_still_pushes_with_full_duty(point):
    ctl = app.make_controller(CFG)
    result, target = ctl.guidance("REJECT", *point)
    px, py = push(result.fans)
    ox, oy = point[0] - ACCEPT[0], point[1] - ACCEPT[1]
    outward = (px * ox + py * oy) / math.hypot(ox, oy)
    # The object-sized command would be weak this close to the border.
    weak = app.compute_fans(*point, *target, CTL)
    assert math.hypot(*push(weak.fans)) < 0.9 * CTL.far_duty
    assert outward >= 0.99 * CTL.far_duty


def test_controller_step_uses_full_duty_away_command():
    ctl = app.make_controller(CFG)
    assert ctl.guidance("ACCEPT", 100, 230)[0] == app.compute_fans(100, 230, *ACCEPT, CTL)
    fixed = DockingController(CTL, ACCEPT, CFG.reject_target, engine=DecisionEngine())
    assert fixed.guidance("REJECT", 100, 230)[0] == app.compute_fans(
        100, 230, *CFG.reject_target, CTL)
