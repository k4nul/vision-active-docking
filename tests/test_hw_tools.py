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


FOUR = "config/hardware-rpi-pca9685-4fan.yaml"


def test_four_fan_closed_loop_config_loads_with_three_fan_limits():
    from core import hw_config
    cfg = hw_config.load(FOUR)
    a = cfg.actuator
    assert not cfg.bench_only and a.four_fan_bench
    assert a.channel_map == {"N": 0, "S": 1, "E": 2, "W": 3}
    assert a.max_duty == 100 and a.command_timeout_s == 0.3 and a.verify_readback  # 85 -> 100, session 2026-12-14-1947
    assert not hw_config.load().bench_only


def test_four_fan_bench_rejects_other_maps():
    from core.actuator import ActuatorConfig
    with pytest.raises(ValueError):
        ActuatorConfig(channel_map={"N": 1, "S": 0, "E": 2, "W": 3}, four_fan_bench=True)
    with pytest.raises(ValueError):
        ActuatorConfig(four_fan_bench=True, max_duty=90)


def test_four_fan_sweep_preview_and_fake_live(capsys):
    assert pca_fan_sweep.main(["--config", FOUR, "--channel", "W", "--no-log"]) == 0
    out = capsys.readouterr().out
    assert "N,S,E,W=(0, 0, 0, 0)" in out and "PREVIEW ONLY" in out
    assert pca_fan_sweep.main(["--config", FOUR, "--channel", "ALL", "--levels", "0", "30", "0",
                               "--seconds", "0.1", "--fake", "--enable-output", "--no-log"]) == 0
    assert pca_fan_sweep.main(["--config", FOUR, "--combo", "N=40,W=40", "--seconds", "0.1",
                               "--fake", "--enable-output", "--no-log"]) == 0
    with pytest.raises(SystemExit):
        pca_fan_sweep.main(["--config", FOUR, "--channel", "F1", "--no-log"])
    with pytest.raises(SystemExit):
        pca_fan_sweep.main(["--channel", "N", "--no-log"])


def test_four_fan_without_geometry_remains_bench_only(tmp_path):
    from tools import live_dock
    bench = tmp_path / "bench.yaml"
    from pathlib import Path
    source = Path(FOUR).read_text(encoding="utf-8")
    start = source.index("fan_geometry:")
    end = source.index("mechanical:", start)
    bench.write_text(source[:start] + source[end:], encoding="utf-8")
    with pytest.raises(SystemExit):
        live_dock.main(["--config", str(bench), "--fake"])
    with pytest.raises(SystemExit):
        actuator_watchdog_check.main(["--config", str(bench), "--fake"])


def test_four_fan_watchdog_check_fake():
    assert actuator_watchdog_check.main([
        "--config", FOUR, "--channel", "W", "--fake", "--enable-output", "--no-log",
    ]) == 0


def test_four_fan_bench_actuator_checks_unused_channels():
    from core import hw_config
    from core.actuator import ActuatorFault, FanActuator
    from core.pca9685 import PCA9685
    from core.protocol import FanDuty
    from tools._hw import open_bus
    import argparse
    cfg = hw_config.load(FOUR)
    bus = open_bus(argparse.Namespace(fake=True, bus=None), cfg)
    act = FanActuator(PCA9685(bus, cfg.actuator.address), cfg.actuator)
    act.open(); act.enable()
    assert act.command(FanDuty(west=30)) == FanDuty(west=30)
    assert act.read_outputs() == {"N": 0.0, "S": 0.0, "E": 0.0, "W": 30.0}
    act.pca.set_duty(5, 20)  # stray output on an unused channel must latch a fault
    with pytest.raises(ActuatorFault):
        act.command(FanDuty(west=30))
    act.close()
    assert act.read_outputs() == {"N": 0.0, "S": 0.0, "E": 0.0, "W": 0.0}


def test_watchdog_timing_log_and_missing_off_detection(tmp_path, monkeypatch):
    import json

    from tools import _hw
    from tools.check_log import inspect

    monkeypatch.setattr(_hw, "CAPTURES", tmp_path)
    args = ["--config", FOUR, "--channel", "W", "--duty", "20",
            "--fake", "--enable-output", "--expiry-only"]
    assert actuator_watchdog_check.main(args) == 0
    log = next(tmp_path.glob("*.jsonl"))
    assert inspect(log, 20)[0] == []
    records = [json.loads(line) for line in log.read_text().splitlines()]
    last_refresh = [r for r in records if r["type"] == "refresh"][-1]
    expiry = next(r for r in records if r.get("name") == "watchdog turns outputs OFF")
    assert expiry["last_command_at"] == last_refresh["t"]
    assert .3 <= expiry["read_at"] - last_refresh["t"] <= .4

    original_build = actuator_watchdog_check.build_actuator

    def without_watchdog(args, cfg):
        actuator, bus = original_build(args, cfg)
        actuator.start_watchdog_thread = lambda **_: None
        return actuator, bus

    monkeypatch.setattr(actuator_watchdog_check, "build_actuator", without_watchdog)
    assert actuator_watchdog_check.main([*args, "--no-log"]) == 1


@pytest.mark.parametrize("camera_state", ["ready", "early_exit", "timeout"])
def test_synchronized_sweep_waits_for_first_camera_frame(tmp_path, monkeypatch, camera_state):
    import json
    import subprocess
    import sys

    from tools import _hw

    monkeypatch.setattr(_hw, "CAPTURES", tmp_path)
    programs = {
        "ready": ("import json, time; time.sleep(.25); "
                  "print('CAMERA_READY ' + json.dumps({'first_t': time.monotonic(), "
                  "'path': 'test-camera-check.jsonl'}), flush=True); time.sleep(1.5)"),
        "early_exit": "raise SystemExit(1)",
        "timeout": "import time; time.sleep(10)",
    }

    def start_camera(_):
        return subprocess.Popen([sys.executable, "-c", programs[camera_state]],
                                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True,
                                start_new_session=True)

    if camera_state == "timeout":
        monkeypatch.setattr(pca_fan_sweep.select, "select", lambda *_: ([], [], []))
    monkeypatch.setattr(pca_fan_sweep, "start_camera_capture", start_camera)
    status = pca_fan_sweep.main([
        "--config", FOUR, "--channel", "N", "--levels", "0", "20", "0",
        "--seconds", ".1", "--capture-camera", "--enable-output", "--fake",
    ])
    records = [json.loads(line) for line in next(tmp_path.glob("*.jsonl")).read_text().splitlines()]
    assert records[-1]["type"] == "close"
    assert not any(records[-1]["outputs"].values())
    steps = [r for r in records if r["type"] == "step"]
    if camera_state == "ready":
        assert status == 0
        ready = next(r for r in records if r["type"] == "camera_ready")
        assert ready["first_t"] <= steps[0]["samples"][0]["t"]
        assert [r["readback"]["N"] for r in steps] == [0, 20, 0]
        release = next(r for r in records if r["type"] == "release_cue")
        assert release["applied_at"] >= steps[1]["samples"][0]["t"]
    else:
        assert status == 2
        assert not steps
        assert not any(r["type"] == "release_cue" for r in records)
