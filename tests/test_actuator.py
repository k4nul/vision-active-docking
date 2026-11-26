import pytest

from core.actuator import ActuatorConfig, ActuatorFault, FanActuator
from core.pca9685 import PCA9685, FakePCA9685Bus
from core.protocol import FanDuty, OFF


class Clock:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


class FakeOE:
    def __init__(self):
        self.state = "init"

    def enable(self):
        self.state = "enabled"

    def disable(self):
        self.state = "disabled"

    def close(self):
        self.state = "closed"


def make(**cfg):
    bus = FakePCA9685Bus()
    clock = Clock()
    oe = FakeOE()
    act = FanActuator(PCA9685(bus), ActuatorConfig(**cfg), oe, clock=clock)
    act.open()
    return act, bus, clock, oe


def duties(bus):
    return tuple(bus.channel_duty(ch) for ch in range(4))


def test_open_leaves_off_and_disabled_commands_are_held_off():
    act, bus, _, oe = make()
    assert duties(bus) == (0, 0, 0, 0)
    assert oe.state == "disabled"
    assert act.command(FanDuty(north=60)) == OFF
    assert duties(bus) == (0, 0, 0, 0)
    assert "not enabled" in act.status()["last_error"]


def test_enabled_command_uses_channel_map():
    act, bus, _, oe = make(channel_map={"N": 3, "S": 2, "E": 1, "W": 0})
    act.enable()
    assert oe.state == "enabled"
    act.command(FanDuty(north=50, west=25))
    assert bus.channel_duty(3) == 50 and bus.channel_duty(0) == 25
    assert act.read_outputs() == {"N": 50, "S": 0, "E": 0, "W": 25}


def test_watchdog_expiry_turns_off_and_requires_fresh_enable():
    act, bus, clock, oe = make(command_timeout_s=0.3)
    act.enable()
    act.command(FanDuty(east=60))
    clock.t += 0.2
    assert not act.service()
    clock.t += 0.2
    assert act.service()
    assert duties(bus) == (0, 0, 0, 0)
    assert oe.state == "disabled"
    assert act.status()["watchdog_expired"]
    assert act.command(FanDuty(east=60)) == OFF
    act.enable()
    act.command(FanDuty(east=60))
    assert bus.channel_duty(2) == pytest.approx(60, abs=0.05)


def test_over_limit_latches_fault_until_cleared():
    act, bus, _, _ = make(max_duty=70)
    act.enable()
    act.command(FanDuty(south=60))
    with pytest.raises(ActuatorFault):
        act.command(FanDuty(south=71))
    assert duties(bus) == (0, 0, 0, 0)
    with pytest.raises(ActuatorFault):
        act.enable()
    act.clear_fault()
    act.enable()
    assert act.command(FanDuty(south=60)) == FanDuty(south=60)


def test_i2c_error_faults_and_readback_mismatch_detected():
    act, bus, _, _ = make()
    act.enable()
    bus.fail = True
    with pytest.raises(ActuatorFault):
        act.command(FanDuty(north=50))
    assert act.status()["faulted"]
    bus.fail = False
    act.clear_fault()
    act.enable()
    bus.corrupt_readback = True
    with pytest.raises(ActuatorFault):
        act.command(FanDuty(north=50))


def test_close_turns_everything_off():
    act, bus, _, oe = make()
    act.enable()
    act.command(FanDuty(10, 20, 30, 40))
    act.close()
    assert duties(bus) == (0, 0, 0, 0)
    assert oe.state == "closed"
    with pytest.raises(ActuatorFault):
        act.command(FanDuty(north=10))


@pytest.mark.parametrize("cfg", [
    {"channel_map": {"N": 0, "S": 0, "E": 2, "W": 3}},
    {"channel_map": {"N": 0, "S": 1, "E": 2}},
    {"max_duty": 101},
    {"command_timeout_s": 0},
])
def test_invalid_config_rejected(cfg):
    with pytest.raises(ValueError):
        ActuatorConfig(**cfg)
