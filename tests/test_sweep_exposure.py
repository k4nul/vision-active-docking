import argparse

import pytest

from tools import pca_fan_sweep


def _args(**kw):
    base = dict(fake=False, config=None, camera_exposure_us=None, camera_gain=None)
    base.update(kw)
    return argparse.Namespace(**base)


def _command(monkeypatch, args):
    seen = {}

    def fake_popen(command, **_):
        seen["command"] = command
        return None

    monkeypatch.setattr(pca_fan_sweep.subprocess, "Popen", fake_popen)
    pca_fan_sweep.start_camera_capture(args)
    return seen["command"]


def test_camera_command_unchanged_without_exposure(monkeypatch):
    command = _command(monkeypatch, _args())
    assert "--exposure-us" not in command and "--gain" not in command
    assert command[-2:] == ["--defer-save", "--announce-ready"]


def test_camera_command_forwards_exposure_and_gain(monkeypatch):
    command = _command(monkeypatch, _args(camera_exposure_us=3000, camera_gain=8.0))
    assert command[command.index("--exposure-us") + 1] == "3000"
    assert command[command.index("--gain") + 1] == "8.0"


def test_exposure_without_capture_is_refused():
    with pytest.raises(SystemExit):
        pca_fan_sweep.main(["--fake", "--camera-exposure-us", "3000"])
