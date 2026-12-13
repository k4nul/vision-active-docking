import json

import pytest

from core.actuator import ActuatorConfig
from core import hw_config
from tools import _hw, pca_fan_sweep

FOUR = "config/hardware-rpi-pca9685-4fan.yaml"


def test_default_four_fan_cap_unchanged():
    assert hw_config.load(FOUR).actuator.max_duty == 85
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
