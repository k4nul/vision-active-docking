import json

import pytest

from core.hw_config import VisionConfig
from core.presentation import PresentationTracker
from tools import _hw, presentation_dry_run


@pytest.fixture
def frame():
    cv2 = pytest.importorskip("cv2")
    np = pytest.importorskip("numpy")
    if not hasattr(cv2, "aruco"):
        pytest.skip("cv2.aruco unavailable")
    aruco = cv2.aruco
    dictionary = aruco.getPredefinedDictionary(aruco.DICT_4X4_50)
    generate = getattr(aruco, "generateImageMarker", None) or aruco.drawMarker

    def make(ident=1, x=100, size=36, hand_x=None):
        image = np.full((240, 320, 3), 225, dtype=np.uint8)
        y = 100
        image[y:y + size, x:x + size] = generate(dictionary, ident, size)[:, :, None]
        if hand_x is not None:
            image[20:50, hand_x:hand_x + 30] = (90, 115, 180)
        return image

    return make


def test_hold_lock_release_and_short_marker_loss(frame, monkeypatch):
    tracker = PresentationTracker(VisionConfig(), .2)
    for i in range(6):
        result = tracker.step(frame(hand_x=120 + 10 * i), i * .05)
    assert (result.phase, result.target) == ("PRESENTED", "ACCEPT")

    assert tracker.step(frame(x=104, size=42), .30).phase == "PRESENTED"
    assert tracker.step(frame(x=109, size=48), .35).phase == "FALLING"

    monkeypatch.setattr(tracker.detector, "detect_quads", lambda gray: [])
    result = tracker.step(frame(x=111, size=48), .40)
    assert (result.phase, result.target, result.position_source) == ("FALLING", "ACCEPT", "flow")
    assert tracker.step(frame(x=111, size=48), .80).phase == "LOST"
    assert tracker.step(frame(x=111, size=48), .85).phase == "WAITING_CLEAR"


def test_different_id_cannot_inherit_latched_target(frame):
    tracker = PresentationTracker(VisionConfig(), .2)
    for i in range(3):
        result = tracker.step(frame(ident=15), i * .05)
    assert (result.phase, result.target) == ("PRESENTED", "REJECT")
    result = tracker.step(frame(ident=1), .15)
    assert result.phase == "AMBIGUOUS" and result.target is None


def test_dry_run_only_logs_simulated_commands(tmp_path, monkeypatch, frame):
    cv2 = pytest.importorskip("cv2")
    path = tmp_path / "clip"
    path.mkdir()
    for i, image in enumerate([frame()] * 4 + [frame(x=105, size=42), frame(x=110, size=48)]):
        assert cv2.imwrite(str(path / f"{i:02d}.png"), image)
    monkeypatch.setattr(_hw, "CAPTURES", tmp_path)
    assert presentation_dry_run.main(["--source", f"folder:{path}", "--quiet"]) == 0
    entries = [json.loads(line) for line in next(tmp_path.glob("*.jsonl")).read_text().splitlines()]
    assert entries[0]["actuator"] == "none"
    presented = [row for row in entries if row.get("phase") == "PRESENTED"]
    falling = [row for row in entries if row.get("phase") == "FALLING"]
    assert presented and falling
    assert not any(any(row["command"].values()) for row in presented)
    assert any(any(row["command"].values()) for row in falling)
    assert not any(any(row["applied"].values()) for row in presented + falling)
