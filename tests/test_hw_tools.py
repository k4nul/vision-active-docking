"""Run the hardware tools end to end against the simulated PCA9685."""
import pytest

from tools import actuator_watchdog_check, pca9685_check, pca_fan_sweep


def test_pca9685_check_fake():
    assert pca9685_check.main(["--fake", "--no-log"]) == 0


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


def test_live_dock_synthetic_with_fake_actuator():
    cv2 = pytest.importorskip("cv2")
    if not hasattr(cv2, "aruco"):
        pytest.skip("cv2.aruco unavailable")
    from tools import live_dock
    assert live_dock.main(["--source", "synthetic", "--actuator", "pca9685", "--fake",
                           "--enable-output", "--no-log", "--quiet"]) == 0
