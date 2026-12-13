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


def _lock(tracker, frame, **kw):
    for i in range(6):
        result = tracker.step(frame(**kw), i * .05)
    return result


def test_hold_lock_release_and_short_marker_loss(frame, monkeypatch):
    tracker = PresentationTracker(VisionConfig(), .2)
    for i in range(6):
        result = tracker.step(frame(hand_x=120 + 10 * i), i * .05)
    assert (result.phase, result.target) == ("PRESENTED", "ACCEPT")

    assert tracker.release(.30)
    assert not tracker.release(.31)
    assert tracker.step(frame(x=104, size=42), .30).phase == "FALLING"
    assert tracker.step(frame(x=109, size=48), .35).phase == "FALLING"

    monkeypatch.setattr(tracker.detector, "detect_quads", lambda gray: [])
    result = tracker.step(frame(x=111, size=48), .40)
    assert (result.phase, result.target, result.position_source) == ("FALLING", "ACCEPT", "flow")
    assert tracker.step(frame(x=111, size=48), .80).phase == "LOST"
    assert tracker.step(frame(x=111, size=48), .85).phase == "WAITING_CLEAR"


def test_growth_and_motion_without_release_stay_presented(frame):
    tracker = PresentationTracker(VisionConfig(), .2)
    assert _lock(tracker, frame).phase == "PRESENTED"
    for i, (x, size) in enumerate([(102, 40), (105, 44), (108, 48), (111, 52), (114, 56)]):
        result = tracker.step(frame(x=x, size=size), .30 + i * .05)
        assert (result.phase, result.target) == ("PRESENTED", "ACCEPT")


def test_release_before_lock_is_ignored(frame):
    tracker = PresentationTracker(VisionConfig(), .2)
    assert not tracker.release(0.0)
    tracker.step(frame(), 0.0)
    assert not tracker.release(.04)
    result = _lock(tracker, frame)
    assert result.phase == "PRESENTED" and not tracker.released


def test_follow_window_ends_off(frame):
    tracker = PresentationTracker(VisionConfig(), .2)
    _lock(tracker, frame)
    assert tracker.release(.30)
    t = .30
    while t - .30 <= tracker.max_follow_s:
        assert tracker.step(frame(), t).phase == "FALLING"
        t += .05
    assert tracker.step(frame(), t).phase == "DONE"
    assert tracker.step(frame(), t + .05).phase == "WAITING_CLEAR"


def test_different_id_cannot_inherit_latched_target(frame):
    tracker = PresentationTracker(VisionConfig(), .2)
    for i in range(3):
        result = tracker.step(frame(ident=15), i * .05)
    assert (result.phase, result.target) == ("PRESENTED", "REJECT")
    result = tracker.step(frame(ident=1), .15)
    assert result.phase == "AMBIGUOUS" and result.target is None


def _clip(tmp_path, frame, monkeypatch):
    cv2 = pytest.importorskip("cv2")
    path = tmp_path / "clip"
    path.mkdir()
    images = [frame()] * 4 + [frame(x=105, size=42), frame(x=110, size=48), frame(x=115, size=54)]
    for i, image in enumerate(images, 1):
        assert cv2.imwrite(str(path / f"frame-{i:05d}.png"), image)
    monkeypatch.setattr(_hw, "CAPTURES", tmp_path)
    return path


def _entries(tmp_path):
    return [json.loads(line) for line in next(tmp_path.glob("*.jsonl")).read_text().splitlines()]


def test_dry_run_only_logs_simulated_commands(tmp_path, monkeypatch, frame):
    path = _clip(tmp_path, frame, monkeypatch)
    assert presentation_dry_run.main(["--source", f"folder:{path}", "--quiet",
                                      "--release-frame", "6"]) == 0
    entries = _entries(tmp_path)
    assert entries[0]["actuator"] == "none"
    releases = [row for row in entries if row.get("type") == "release"]
    assert [(r["i"], r["input"], r["accepted"]) for r in releases] == [(6, "replay", True)]
    frames = [row for row in entries if row.get("type") == "frame"]
    assert [row["phase"] for row in frames] == ["READING", "READING", "PRESENTED", "PRESENTED",
                                                 "PRESENTED", "FALLING", "FALLING"]
    assert not any(any(row["command"].values()) for row in frames[:5])
    assert any(any(row["command"].values()) for row in frames[5:])
    assert not any(any(row["applied"].values()) for row in frames)


def test_dry_run_without_release_never_commands(tmp_path, monkeypatch, frame):
    path = _clip(tmp_path, frame, monkeypatch)
    assert presentation_dry_run.main(["--source", f"folder:{path}", "--quiet"]) == 0
    frames = [row for row in _entries(tmp_path) if row.get("type") == "frame"]
    assert "FALLING" not in {row["phase"] for row in frames}
    assert not any(any(row["command"].values()) for row in frames)


def test_release_frame_requires_replay():
    with pytest.raises(SystemExit):
        presentation_dry_run.main(["--release-frame", "3"])


def test_live_run_without_terminal_input_is_refused(monkeypatch):
    monkeypatch.setattr("sys.stdin.isatty", lambda: False, raising=False)
    with pytest.raises(SystemExit):
        presentation_dry_run.main(["--source", "picamera"])
