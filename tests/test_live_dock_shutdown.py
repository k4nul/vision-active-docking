"""live_dock always ends with fan outputs OFF, even when the camera fails (session 2026-12-14-2139)."""
import json

import pytest

from core.camera import open_source as real_open_source


class FailingSource:
    def __init__(self, inner, fail_read_at=None, fail_close=False):
        self.inner, self.fail_read_at, self.fail_close = inner, fail_read_at, fail_close
        self.info, self.reads = inner.info, 0

    def read(self):
        self.reads += 1
        if self.fail_read_at is not None and self.reads >= self.fail_read_at:
            raise RuntimeError("simulated camera read failure")
        return self.inner.read()

    def close(self):
        self.inner.close()
        if self.fail_close:
            raise RuntimeError("simulated imx708 stop_streaming failure")


@pytest.mark.parametrize("fail_read_at,fail_close", [(40, False), (None, True), (40, True)])
def test_outputs_off_and_log_closed_on_camera_errors(tmp_path, monkeypatch, fail_read_at, fail_close):
    cv2 = pytest.importorskip("cv2")
    if not hasattr(cv2, "aruco"):
        pytest.skip("cv2.aruco unavailable")
    from tools import _hw, live_dock
    monkeypatch.setattr(_hw, "CAPTURES", tmp_path)
    monkeypatch.setattr(live_dock, "open_source",
                        lambda *a, **k: FailingSource(real_open_source(*a, **k), fail_read_at, fail_close))
    built = {}
    real_build = live_dock.build_actuator

    def build(args, cfg):
        built["actuator"], built["bus"] = real_build(args, cfg)
        built["bus"].close = lambda: None  # keep the fake registers readable after the run
        return built["actuator"], built["bus"]

    monkeypatch.setattr(live_dock, "build_actuator", build)
    code = live_dock.main(["--config", "config/hardware-rpi-pca9685-4fan.yaml", "--source", "synthetic",
                           "--actuator", "pca9685", "--fake", "--enable-output", "--quiet",
                           "--force-target", "ACCEPT", "--seconds", "30"])
    assert code == 4
    records = [json.loads(l) for l in next(tmp_path.glob("*.jsonl")).read_text().splitlines()]
    frames = [r for r in records if r["type"] == "frame"]
    assert any(max(r["applied"].values()) > 0 for r in frames), "fans must be running before the failure"
    assert [r for r in records if r["type"] == "close"][0]["outputs"] == {"N": 0.0, "S": 0.0, "E": 0.0, "W": 0.0}
    assert all(built["bus"].channel_duty(ch) == 0 for ch in range(4))
    assert records[-1]["type"] == "summary" and records[-1]["exit_code"] == 4
    stages = {r["stage"] for r in records if r["type"] == "error"}
    assert ("loop" in stages) == (fail_read_at is not None)
    assert ("source_close" in stages) == fail_close
