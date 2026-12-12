"""Run the hardware tools end to end against the simulated PCA9685."""
import pytest

from tools import actuator_watchdog_check, pca9685_check, pca_fan_sweep


def test_pca9685_check_fake():
    assert pca9685_check.main(["--fake", "--no-log"]) == 0


def test_pca9685_read_only_preserves_standby(monkeypatch, capsys):
    from core.pca9685 import FakePCA9685Bus

    bus = FakePCA9685Bus()
    original_registers = bytes(bus.registers)
    monkeypatch.setattr(pca9685_check, "open_bus", lambda args, cfg: bus)
    assert pca9685_check.main(["--fake", "--read-only", "--no-log"]) == 0
    assert bytes(bus.registers) == original_registers
    assert bus.writes == []
    output = capsys.readouterr().out
    assert "SLEEP=True" in output
    assert "CH15: 0.00%" in output

def test_watchdog_check_fake():
    assert actuator_watchdog_check.main(["--fake", "--enable-output", "--no-log"]) == 0


def test_sweep_preview_writes_nothing(capsys):
    assert pca_fan_sweep.main(["--channel", "F1", "--no-log"]) == 0
    assert "PREVIEW ONLY" in capsys.readouterr().out


def test_sweep_fake_live_and_limits():
    assert pca_fan_sweep.main(["--combo", "F1=60,F2=40", "--seconds", "0.1",
                               "--fake", "--enable-output", "--no-log"]) == 0
    with pytest.raises(SystemExit):
        pca_fan_sweep.main(["--levels", "90", "--fake", "--no-log"])


@pytest.mark.parametrize("continuous,expected_enables", [(False, 3), (True, 1)])
def test_hold_sweep_keeps_enable_between_steps(monkeypatch, continuous, expected_enables):
    from core.actuator import FanActuator

    original_enable = FanActuator.enable
    calls = []

    def enable(actuator):
        calls.append(actuator)
        original_enable(actuator)

    monkeypatch.setattr(FanActuator, "enable", enable)
    args = ["--channel", "F1", "--levels", "50", "20", "0", "--seconds", "0.01",
            "--fake", "--enable-output", "--no-log"]
    if continuous:
        args.append("--continuous")
    assert pca_fan_sweep.main(args) == 0
    assert len(calls) == expected_enables
    assert all(calls[0].pca.get_duty(channel) == 0 for channel in range(16))


def test_continuous_sweep_rejects_stop_between_steps():
    with pytest.raises(SystemExit):
        pca_fan_sweep.main(["--continuous", "--ask", "--fake", "--no-log"])


def test_watchdog_check_stops_at_first_failed_check(monkeypatch, capsys):
    original_build = actuator_watchdog_check.build_actuator

    def build(args, cfg):
        actuator, bus = original_build(args, cfg)
        actuator.read_outputs = lambda: dict.fromkeys(("F1", "F2", "F3"), 0.0)
        return actuator, bus

    monkeypatch.setattr(actuator_watchdog_check, "build_actuator", build)
    assert actuator_watchdog_check.main(["--fake", "--enable-output", "--no-log"]) == 1
    output = capsys.readouterr().out
    assert "[FAIL] enabled command reaches channel" in output
    assert "CHECK STOPPED" in output
    assert "over-limit command faults" not in output


def test_live_dock_synthetic_with_fake_actuator():
    cv2 = pytest.importorskip("cv2")
    if not hasattr(cv2, "aruco"):
        pytest.skip("cv2.aruco unavailable")
    from tools import live_dock
    assert live_dock.main(["--source", "synthetic", "--actuator", "pca9685", "--fake",
                           "--enable-output", "--no-log", "--quiet"]) == 0
