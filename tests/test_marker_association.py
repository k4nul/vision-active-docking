"""Exercise the demo's real contour and ArUco pipeline with synthetic images."""
import cv2
import numpy as np
import pytest

from core.camera import SyntheticSource
from tools import continuous_demo as app


def tagged(tag=1, x=100, y=100):
    return SyntheticSource(empty_frames=0, marker_id=tag, start=(x, y),
                           velocity=(0, 0)).read()[0]


def extra(image, radius=12, x=230):
    return cv2.circle(image.copy(), (x, 100), radius, (235, 235, 235), -1)


class Scene:
    def __init__(self, enabled=True):
        cfg = app.hw_config.load(app.CONFIG)
        self.pipeline = app.VisionPipeline(cfg.vision, demo_association=enabled)
        self.demo = app.Demo(cfg)
        self.t = 0
        self.empty = np.full((240, 320, 3), 90, np.uint8)
        self.feed(self.empty, 32)
        assert self.demo.state == "READY"

    def feed(self, frame, n):
        states = []
        for _ in range(n):
            self.t += .05
            self.result = self.pipeline.process(frame, self.t)
            if self.result is None:
                continue
            self.duty = self.demo.update_frame(self.result, self.t, self.t + .02)
            if self.demo.state not in ("ACCEPT", "REJECT"):
                assert not any(self.duty.values())
            states.append(self.demo.state)
        return states


def test_separated_clutter_control_and_loss():
    old, s = Scene(False), Scene()
    frame = extra(tagged())
    assert set(old.feed(frame, 20)) == {"HOLD"}
    assert old.result.marker_id == 1
    states = s.feed(frame, 20)
    assert "ACCEPT" not in states[:2] and set(states[2:]) == {"ACCEPT"}
    assert s.result.note == "isolated marker"
    assert len(s.result.blobs) == 2 and s.result.observation.object_count == 1
    assert any(s.duty.values())
    assert set(s.feed(extra(tagged(None)), 8)) == {"HOLD"}
    assert not {"ACCEPT", "REJECT"}.intersection(s.feed(tagged(None), 12))
    s.feed(s.empty, 14)
    assert s.feed(tagged(None), 12)[-1] == "REJECT"
    s.feed(s.empty, 14)
    assert s.feed(extra(tagged(3)), 8)[-1] == "ACCEPT"


@pytest.mark.parametrize("case", ["two_markers", "same_id", "peer", "near",
                                  "merged", "edge", "full", "unmarked"])
def test_ambiguous_stays_off(case):
    s = Scene()
    image = tagged()
    if case in ("two_markers", "same_id"):
        image[:, 160:] = tagged(2 if case == "two_markers" else 1, 230)[:, 160:]
    elif case == "peer":
        image = extra(image, 28)
    elif case == "near":
        image = extra(image, 12, 148)
    elif case == "merged":
        image = extra(image, 28, 157)
    elif case == "edge":
        image = extra(tagged(1, 24))
    elif case == "full":
        image = extra(image, 155, 230)
    else:
        image = extra(tagged(None))
    assert set(s.feed(image, 15)) == {"HOLD"}, (case, s.result.note)
    if case not in ("full", "unmarked"):
        assert s.result.markers


def test_no_combining_ids_or_sparse_hits():
    s = Scene()
    for tag in (1, 2, 1, 3, 2, 1, 3):
        assert s.feed(extra(tagged(tag)), 1) != ["ACCEPT"]
    s.feed(s.empty, 15)
    for _ in range(3):
        assert "ACCEPT" not in s.feed(extra(tagged()), 2)
        assert set(s.feed(extra(tagged(), 24), 5)) == {"HOLD"}


def test_display_shows_short_output_and_summary(monkeypatch, capsys):
    cfg = app.hw_config.load(app.CONFIG)
    empty = np.full((240, 320, 3), 90, np.uint8)
    center = SyntheticSource(empty_frames=0, marker_id=1, start=(189, 91),
                             velocity=(0, 0)).read()[0]
    frames = iter([empty]*32 + [center]*6 + [tagged(1, 156, 91)]*3 + [empty]*15)

    class Source:
        t = 0

        def read(self):
            self.t += .05
            return next(frames), self.t, {}

    source = Source()
    monkeypatch.setattr(app, "time", type("Clock", (), {"monotonic": lambda: source.t+.01}))
    with pytest.raises(StopIteration):
        app.run(cfg, source)
    lines = capsys.readouterr().out.splitlines()
    assert any("ACCEPT" in line and "목표 근처" in line for line in lines)
    assert any("ACCEPT" in line and "N/S/E/W=(0, 0, 50, 0)" in line for line in lines)
    assert any("최대 예상 출력 50%" in line for line in lines)


@pytest.mark.parametrize("tag,expected", [(1, "ACCEPT"), (None, "REJECT")])
def test_separate_edge_fragment_preserves_target(tag, expected):
    s = Scene()
    states = s.feed(extra(tagged(tag), 25, 0), 18)
    assert s.result.edge_ignored == 1
    assert s.result.observation.object_count == 1
    assert states[-1] == expected and any(s.duty.values())
    assert "REJECT" not in states if tag else "ACCEPT" not in states


@pytest.mark.parametrize("x,radius", [(100, 35), (60, 24)])
def test_near_or_large_edge_object_still_blocks(x, radius):
    s = Scene()
    assert set(s.feed(extra(tagged(1, x), radius, 0), 12)) == {"HOLD"}
    assert not s.result.edge_ignored


def polygon(points):
    from core.vision import Blob
    c = np.int32(points).reshape(-1, 1, 2)
    m = cv2.moments(c)
    return Blob(m["m10"]/m["m00"], m["m01"]/m["m00"], m["m00"],
                cv2.boundingRect(c), c)


def test_tag_boundary_and_diagonal_clutter():
    from core.vision import MarkerHit
    pipeline = Scene().pipeline
    target = polygon([(100, 50), (150, 100), (100, 150), (50, 100)])
    tag = MarkerHit(1, 100, 100, ((100, 50), (145, 100), (100, 145), (55, 100)))
    far = polygon([(40, 40), (60, 40), (60, 60), (40, 60)])
    near = polygon([(50, 50), (70, 50), (70, 70), (50, 70)])
    assert not pipeline._separated(target, far)
    assert pipeline._marked_target([target, far], [tag]) == (target, "isolated marker")
    assert pipeline._marked_target([target, near], [tag]) == (None, "nearby foreground")
    outside = MarkerHit(1, 100, 100, ((100, 49), *tag.corners[1:]))
    assert pipeline._marked_target([target], [outside]) == (None, "marker outside contour")


def test_notch_crossing_tag_edge_blocks_even_with_all_corners_inside():
    from core.vision import MarkerHit
    pipeline = Scene().pipeline
    target = polygon([(50, 50), (90, 50), (100, 75), (110, 50), (150, 50),
                      (150, 150), (50, 150)])
    tag = MarkerHit(1, 100, 100, ((60, 60), (140, 60), (140, 140), (60, 140)))
    assert pipeline._marked_target([target], [tag]) == (None, "marker outside contour")


def test_two_edge_foreground_not_negative_evidence():
    s = Scene()
    image = cv2.rectangle(s.empty.copy(), (210, 0), (319, 110), (235,)*3, -1)
    assert not {"ACCEPT", "REJECT"}.intersection(s.feed(image, 20))
    assert s.result.note == "multiple edges"
    assert s.demo.control.engine.evaluable_count == 0
