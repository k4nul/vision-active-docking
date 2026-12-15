import sys
import types

import pytest

from core import camera
from tools import camera_check


def test_auto_exposure_leaves_controls_unchanged():
    assert camera.manual_exposure_controls(20.0) == {}


def test_manual_exposure_and_gain_controls():
    assert camera.manual_exposure_controls(20.0, 3000, 8) == {"ExposureTime": 3000, "AnalogueGain": 8.0}


@pytest.mark.parametrize("exposure,gain", [(0, None), (-1, None), (50001, None), (None, 0.5), (None, 17)])
def test_manual_exposure_limits(exposure, gain):
    with pytest.raises(ValueError):
        camera.manual_exposure_controls(20.0, exposure, gain)


class FakePicamera2:
    def __init__(self):
        self.configured = None
        self.camera_properties = {"Model": "fake"}

    def create_video_configuration(self, **kwargs):
        return kwargs

    def configure(self, config):
        self.configured = config

    def start(self):
        pass


@pytest.fixture
def fake_picamera(monkeypatch):
    monkeypatch.setitem(sys.modules, "picamera2", types.SimpleNamespace(Picamera2=FakePicamera2))


def test_picamera_source_passes_manual_controls(fake_picamera):
    source = camera.PicameraSource(320, 240, 20.0, exposure_us=3000, gain=8)
    controls = source.camera.configured["controls"]
    assert controls == {"FrameDurationLimits": (50000, 50000), "ExposureTime": 3000, "AnalogueGain": 8.0}
    assert (source.info["exposure_request_us"], source.info["gain_request"]) == (3000, 8.0)


def test_picamera_source_default_is_auto_exposure(fake_picamera):
    source = camera.PicameraSource(320, 240, 20.0)
    assert source.camera.configured["controls"] == {"FrameDurationLimits": (50000, 50000)}
    assert source.info["exposure_request_us"] is None


def test_exposure_rejected_for_non_camera_sources():
    with pytest.raises(ValueError):
        camera.open_source("synthetic", 320, 240, 20.0, exposure_us=3000)
    with pytest.raises(SystemExit):
        camera_check.main(["--source", "synthetic", "--exposure-us", "3000", "--no-log"])


def test_live_dock_exposure_options(fake_picamera, monkeypatch):
    from tools import live_dock
    with pytest.raises(SystemExit):
        live_dock.main(["--source", "synthetic", "--exposure-us", "3000", "--no-log"])
    with pytest.raises(SystemExit):
        live_dock.main(["--exposure-us", "60000", "--no-log"])
    seen = {}

    def fake_open(spec, width, height, fps, realtime=False, exposure_us=None, gain=None):
        seen.update(spec=spec, exposure_us=exposure_us, gain=gain)
        raise RuntimeError("stop after open_source")
    monkeypatch.setattr(live_dock, "open_source", fake_open)
    with pytest.raises(RuntimeError):
        live_dock.main(["--exposure-us", "3000", "--gain", "8", "--no-log"])
    assert seen == {"spec": "picamera", "exposure_us": 3000, "gain": 8.0}
