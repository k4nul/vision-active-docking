import pytest

cv2 = pytest.importorskip("cv2")
if not hasattr(cv2, "aruco"):
    pytest.skip("cv2.aruco unavailable", allow_module_level=True)

from core.camera import SyntheticSource  # noqa: E402
from core.decision import DecisionEngine, Mode  # noqa: E402
from core.hw_config import VisionConfig  # noqa: E402
from core.vision import VisionPipeline  # noqa: E402


def run(marker_id, frames=45):
    cfg = VisionConfig()
    pipeline = VisionPipeline(cfg)
    source = SyntheticSource(frames=frames, marker_id=marker_id)
    engine = DecisionEngine()
    results, modes = [], []
    while True:
        try:
            frame, t, meta = source.read()
        except StopIteration:
            break
        result = pipeline.process(frame, t)
        if result is None:
            continue
        results.append((result, meta))
        modes.append(engine.update(result.observation, t).mode)
    return results, modes


def test_tracks_centroid_and_accepts_valid_marker():
    results, modes = run(marker_id=1)
    assert len(results) == 30
    for result, meta in results:
        x, y = meta["truth"]
        assert abs(result.observation.x - x) < 3 and abs(result.observation.y - y) < 3
        assert result.observation.track_id == 1
    assert sum(r.observation.marker_valid_now for r, _ in results) >= 25
    assert Mode.ACCEPT in modes


def test_invalid_marker_is_not_accepted():
    _, modes = run(marker_id=7)
    assert Mode.ACCEPT not in modes


def test_two_objects_are_ambiguous():
    cfg = VisionConfig()
    pipeline = VisionPipeline(cfg)
    source = SyntheticSource(frames=17, marker_id=None)
    result = None
    for _ in range(17):
        frame, t, _ = source.read()
        if source.index > source.empty_frames:
            cv2.circle(frame, (280, 200), 20, (235, 235, 235), -1)
        result = pipeline.process(frame, t) or result
    assert result.observation.object_count == 2
    assert result.observation.association_ambiguous


def _run_with_extra(extra_center, extra_radius, main_center=(160, 120)):
    cfg = VisionConfig()
    pipeline = VisionPipeline(cfg, use_markers=False)
    source = SyntheticSource(frames=20, marker_id=None)
    result = None
    for _ in range(20):
        frame, t, _ = source.read()
        if source.index > source.empty_frames:
            cv2.circle(frame, extra_center, extra_radius, (20, 20, 20), -1)
        result = pipeline.process(frame, t) or result
    return result


def test_edge_blob_ignored_while_tracked_object_is_clear():
    result = _run_with_extra((315, 200), 25)
    assert result.edge_ignored >= 1
    assert not result.observation.association_ambiguous


def test_inner_second_object_stays_ambiguous():
    result = _run_with_extra((280, 200), 20)
    assert result.edge_ignored == 0
    assert result.observation.association_ambiguous
