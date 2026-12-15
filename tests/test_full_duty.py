import json

import pytest

from core.actuator import ActuatorConfig
from core import hw_config
from tools import _hw, pca_fan_sweep

FOUR = "config/hardware-rpi-pca9685-4fan.yaml"


def test_four_fan_closed_loop_cap_is_100_with_flag_only():
    # Session 2026-12-14-1947: student raised the four-fan closed loop cap to 100%.
    a = hw_config.load(FOUR).actuator
    assert a.max_duty == 100 and a.closed_loop_full_duty
    with pytest.raises(ValueError):
        ActuatorConfig(four_fan_bench=True, max_duty=100)


def test_full_duty_flag_only_for_four_fan_bench():
    assert ActuatorConfig(four_fan_bench=True, bench_full_duty=True, max_duty=100).max_duty == 100
    with pytest.raises(ValueError):
        ActuatorConfig(bench_full_duty=True, max_duty=100)


def test_above_85_refused_without_flag():
    with pytest.raises(SystemExit):
        pca_fan_sweep.main(["--config", FOUR, "--channel", "N", "--levels", "0", "100", "0", "--fake"])


@pytest.mark.parametrize("extra", [
    ["--channel", "ALL", "--levels", "0", "100", "0"],
    ["--combo", "N=100,S=100"],
    ["--channel", "N", "--levels", "0", "100", "0", "--seconds", "6"],
    ["--channel", "N", "--levels", "0", "100", "95", "0"],
])
def test_full_duty_restrictions(extra):
    with pytest.raises(SystemExit):
        pca_fan_sweep.main(["--config", FOUR, "--fake", "--allow-full-duty", *extra])


def test_full_duty_fake_sweep_reaches_100_and_ends_off(tmp_path, monkeypatch):
    monkeypatch.setattr(_hw, "CAPTURES", tmp_path)
    monkeypatch.setattr("builtins.input", lambda *_: "ENABLE")
    monkeypatch.setattr("sys.stdin.isatty", lambda: True, raising=False)
    status = pca_fan_sweep.main(["--config", FOUR, "--channel", "W", "--levels", "0", "100", "0",
                                 "--seconds", ".1", "--allow-full-duty", "--enable-output", "--fake"])
    assert status == 0
    records = [json.loads(l) for l in next(tmp_path.glob("*.jsonl")).read_text().splitlines()]
    assert records[0]["allow_full_duty"] is True and records[0]["actuator"]["max_duty"] == 100
    steps = [r for r in records if r["type"] == "step"]
    assert [s["readback"]["W"] for s in steps] == [0, 100, 0]
    assert all(s["readback"][k] == 0 for s in steps for k in ("N", "S", "E"))
    assert not any(records[-1]["outputs"].values())


def test_closed_loop_full_duty_needs_four_fan_layout():
    with pytest.raises(ValueError):
        ActuatorConfig(closed_loop_full_duty=True, max_duty=100)
    assert ActuatorConfig(four_fan_bench=True, closed_loop_full_duty=True, max_duty=100).max_duty == 100


def test_three_fan_control_stays_at_85():
    from core.three_fan import ThreeFanControlConfig, default_geometry
    with pytest.raises(ValueError):
        ThreeFanControlConfig(max_duty=100, far_duty=100, geometry=default_geometry(), allow_full_duty=True)
    with pytest.raises(ValueError):
        ThreeFanControlConfig(max_duty=100, geometry=default_geometry())


def test_four_fan_control_needs_flag_above_85():
    from dataclasses import replace
    ctl = hw_config.load(FOUR).control
    assert ctl.max_duty == 100 and ctl.far_duty == 100 and ctl.fine_limit == 55
    with pytest.raises(ValueError):
        replace(ctl, allow_full_duty=False)


def test_far_object_gets_100_and_fake_board_reads_back(tmp_path):
    from core.three_fan import allocate
    from core.actuator import FanActuator
    from core.pca9685 import PCA9685, FakePCA9685Bus
    cfg = hw_config.load(FOUR)
    result = allocate(0, 200, cfg.control)
    assert max(result.fans.values()) == 100
    bus = FakePCA9685Bus()
    act = FanActuator(PCA9685(bus), cfg.actuator, clock=lambda: 0.0)
    with act:
        act.enable()
        assert act.command(result.fans) == result.fans
        assert max(bus.channel_duty(ch) for ch in range(4)) == 100
        assert act.status()["last_error"] in (None, "")


def test_sweep_still_refuses_above_85_without_flag():
    with pytest.raises(SystemExit):
        pca_fan_sweep.main(["--config", FOUR, "--channel", "N", "--levels", "0", "90", "0", "--fake"])
