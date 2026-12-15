"""Camera-free end-to-end release tests, with actual foreground and tag detection."""
import cv2
import numpy as np
import pytest

from core.camera import SyntheticSource
from tools import continuous_demo as app


def scene(radius=25, tag=1, x=100, arm=False):
    image = SyntheticSource(empty_frames=0, marker_id=tag, radius=radius,
                            start=(x, 100), velocity=(0, 0)).read()[0]
    if arm:
        cv2.rectangle(image, (x+radius-3, 91), (319, 109), (235,)*3, -1)
    return image


class Drop:
    def __init__(self):
        cfg = app.hw_config.load(app.CONFIG)
        self.pipeline = app.VisionPipeline(cfg.vision, demo_association=True, release_association=True)
        self.demo = app.Demo(cfg, release=True, held=False)  # release gate alone; held path: test_held.py
        self.blank = np.full((240, 320, 3), 90, np.uint8)
        self.t = 0.
        self.feed(self.blank, 32)
        assert self.demo.state == "READY"

    def feed(self, image, count=1, off=True):
        for _ in range(count):
            self.t += .05
            r = self.pipeline.process(image, self.t)
            if r is None:
                continue
            duty = self.demo.update_frame(r, self.t, self.t + .015)
            if off:
                assert not any(duty.values()), (self.demo.state, self.t)
            else:
                assert any(duty.values())
        return self.demo.state


def test_continuous_release_and_loss():
    d = Drop()
    assert d.feed(scene(arm=True), 14) == "WAIT"
    assert d.feed(scene(), 5) == "WAIT"
    assert d.demo.guide_since is None
    d.feed(scene(27))
    assert d.feed(scene(30), off=False) == "ACCEPT"
    assert d.demo.gate.phase == "RELEASE"
    d.feed(scene(33), off=False)
    assert d.demo.gate.phase == "TRACK"
    d.feed(d.blank)
    assert d.feed(scene(37)) == "REMOVE"
    assert d.feed(d.blank, 15) == "READY"
    d.feed(scene(tag=None, arm=True), 6)
    for radius in (22, 22, 22, 23, 25, 27, 29, 31):
        d.feed(scene(radius, None))
    assert d.demo.control.engine.evaluable_count < 8 or d.demo.state == "VERIFY"
    assert d.feed(scene(34, None), off=False) == "REJECT"


@pytest.mark.parametrize("case", ["static", "translate", "merged", "no_entry", "occlude",
                                  "changed_tag", "jump", "lost_marker", "fault", "stopped"])
def test_false_release_and_interruptions(case):
    d = Drop()
    if case != "no_entry":
        d.feed(scene(arm=True), 6)
    if case == "merged":
        for radius in range(23, 47, 2):
            d.feed(scene(radius, arm=True))
    elif case in ("static", "translate", "no_entry"):
        for i in range(16):
            d.feed(scene(23+i if case == "no_entry" else 25,
                         x=100+3*i if case == "translate" else 100))
    elif case == "lost_marker":
        for radius in range(22, 48, 2):
            d.feed(scene(radius, None))
        assert d.demo.saw_marker
    else:
        d.feed(scene(23), 4)
        d.feed(scene(26))
        d.feed(scene(30), off=False)
        if case == "fault":
            d.t += .25
            assert d.feed(scene(34)) == "FAULT"
            assert d.feed(d.blank, 20) == "FAULT"
            return
        if case == "stopped":
            d.feed(scene(30), off=False)
        image = {"occlude": scene(34, arm=True), "changed_tag": scene(34, 2),
                 "jump": scene(34, x=210), "stopped": scene(30)}[case]
        assert d.feed(image) == "REMOVE"
        d.feed(scene(38), 4)


def test_negative_evidence_does_not_survive_overlap():
    d = Drop()
    d.feed(scene(tag=None, arm=True), 6)
    d.feed(scene(tag=None), 7)
    assert d.demo.control.engine.evaluable_count > 0
    d.feed(scene(tag=None, arm=True), 3)
    assert d.demo.control.engine.evaluable_count == 0
    for radius in (22, 25, 29, 32):
        d.feed(scene(radius, None))
    assert d.demo.gate.phase == "TRACK"


def test_release_preview_status_and_no_actuator(monkeypatch, capsys, tmp_path):
    blank = np.full((240, 320, 3), 90, np.uint8)
    frames = iter([blank]*34 + [scene(arm=True)]*10 + [scene(22)]*4 +
                  [scene(25), scene(29), scene(32)] + [blank]*15)

    class Source:
        t = 0.
        closed = False

        def read(self):
            self.t += .05
            return next(frames), self.t, {}

        def close(self):
            self.closed = True

    source = Source()
    monkeypatch.setattr(app, "time", type("Clock", (), {"monotonic": lambda: source.t + .01}))
    monkeypatch.setattr(app, "ROOT", tmp_path)
    monkeypatch.setattr(app, "open_source", lambda *a, **kw: source)
    monkeypatch.setattr(app, "raise_on_sigterm", lambda: None)
    monkeypatch.setattr(app, "build_actuator", lambda *a: pytest.fail("preview used hardware"))
    with pytest.raises(StopIteration):
        app.main(["--release"])
    assert source.closed
    out = capsys.readouterr().out
    assert "[WAIT] #1 WAIT" in out
    assert "[RELEASE] #1 ACCEPT" in out
    assert "[TRACK] #1 ACCEPT" in out
    assert "#1 READY" in out
    assert out.count("#1 종료 ·") == 1
    assert "#1 READY" in out.splitlines()[-1]
    # Positive control: the recorded geometry alone reproduces the decisions.
    import json
    from core.vision import Blob, MarkerHit, VisionPipeline
    [path] = (tmp_path / ".workflow-local").glob("live-geometry-*.jsonl")
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    cfg = app.hw_config.load(app.CONFIG)

    class Feed:
        ready, blobs, hits = True, [], []
        valid_ids = set(cfg.vision.valid_marker_ids)

        def detect(self, gray):
            return self.blobs

    class Tags(Feed):
        def detect(self, gray):
            return self.hits
    feed, tags = Feed(), Tags()
    pipe = VisionPipeline(cfg.vision, detector=feed, markers=tags,
                          demo_association=True, release_association=True)
    demo = app.Demo(cfg, release=True, held=False)  # release gate alone; held path: test_held.py
    states = []
    for t, blobs, marks in rows:
        feed.blobs = [Blob(x, y, a, tuple(b), np.int32(c).reshape(-1, 1, 2))
                      for x, y, a, b, c in blobs]
        tags.hits = [MarkerHit(i, x, y, tuple(map(tuple, c))) for i, x, y, c in marks]
        result = pipe.process(blank, t)
        duty = demo.update_frame(result, t, t + .01)
        states.append((demo.state, any(duty.values())))
    assert ("ACCEPT", True) in states and states[-1] == ("READY", False)
    live = [line.split()[1] for line in out.splitlines() if line.startswith("[RELEASE]")]
    assert live == ["#1"]


def test_reject_stays_blocked_after_brief_pre_release_tag():
    d = Drop()
    d.feed(scene(arm=True), 4)
    d.feed(scene(22), 2)
    for radius in range(22, 48, 2):
        d.feed(scene(radius, None))
    assert d.demo.saw_marker and d.demo.gate.released_at is not None
    assert d.demo.last_guide is None


def detached(radius, tag=1, left=205, top=70):
    image = scene(radius, tag)
    return cv2.rectangle(image, (left, top), (319, 130), (235,)*3, -1)


def test_detached_tag_with_visible_arm_and_recontact():
    d = Drop()
    d.feed(scene(arm=True), 8)
    assert sum(d.demo.window) == 0
    for radius in (24, 27):
        assert d.feed(detached(radius)) == "WAIT"
    assert d.feed(detached(32), off=False) == "ACCEPT"
    assert d.demo.gate.phase == "RELEASE"
    assert d.demo.gate.samples[-1][1].observation.x == pytest.approx(100, abs=1)
    assert d.feed(detached(36), off=False) == "ACCEPT"
    assert d.feed(scene(39, arm=True)) == "REMOVE"
    d.feed(detached(42), 3)


@pytest.mark.parametrize("case", ["no_anchor", "third", "near", "two_tags", "wrong_tag",
                                  "both_grow", "static", "lost", "stale", "peer"])
def test_detached_tag_negative_controls(case):
    d = Drop()
    if case != "no_anchor":
        d.feed(scene(arm=True), 6)
    if case == "stale":
        d.feed(detached(23), 8)
    for i, radius in enumerate((23, 26, 30, 34)):
        image = detached(25 if case == "static" else radius,
                         2 if case == "wrong_tag" else 1,
                         left=radius + 107 if case == "near" else 205,
                         top=85 - 12*i if case == "both_grow" else 70)
        if case == "third":
            cv2.circle(image, (55, 195), 18, (235,)*3, -1)
        if case == "two_tags":
            image[:, 160:] = scene(28, 2, 245)[:, 160:]
        if case == "lost" and i >= 2:
            image = detached(radius, None)
        if case == "peer":
            image = scene(radius)
            cv2.circle(image, (230, 100), 35, (235,)*3, -1)
        d.feed(image)
    assert d.demo.gate.released_at is None


def retreat(radius, left):
    image = scene(radius, None)
    cv2.rectangle(image, (left, 91), (319, 109), (235,)*3, -1)
    return image


def prepare_unmarked(d):
    d.feed(scene(22, None, arm=True), 6)
    d.feed(retreat(22, 134))
    assert d.demo.control.engine.evaluable_count == 0
    for radius, start in [(23, 150), (24, 165), (26, 185), (28, 210)]:
        assert d.feed(retreat(radius, start)) == "WAIT"
    assert d.demo.control.engine.evaluable_count == 4


@pytest.mark.parametrize("early", [False, True])
def test_pre_release_views_keep_count_and_time_guards(early):
    d = Drop()
    prepare_unmarked(d)
    for radius in (31, 34, 37):
        d.feed(scene(radius, None))
    assert d.demo.control.engine.evaluable_count == 7
    d.t += -.004 if early else .004
    state = d.feed(scene(40, None), off=early)
    assert d.demo.control.engine.evaluable_count == 8
    assert state == ("VERIFY" if early else "REJECT")
    if early:
        assert d.feed(scene(43, None), off=False) == "REJECT"


@pytest.mark.parametrize("case", ["rejoin", "third", "reverse", "tag", "empty"])
def test_clear_early_views_on_interruption(case):
    d = Drop()
    prepare_unmarked(d)
    image = {"rejoin": scene(30, None, arm=True), "reverse": retreat(30, 175),
             "third": cv2.circle(retreat(30, 220), (240, 200), 20, (235,)*3, -1),
             "tag": scene(30, 1), "empty": d.blank}[case]
    d.feed(image)
    if case == "tag":
        assert d.demo.saw_marker
    else:
        assert d.demo.control.engine.evaluable_count == 0
    for radius in (32, 35, 38, 42):
        d.feed(scene(radius, None))


def test_continue_expanding_tag_after_edge_exits():
    d = Drop()
    d.feed(scene(arm=True), 6)
    for r in (22, 25):
        d.feed(detached(r))
    d.feed(detached(29), off=False)
    for r in (33, 37, 41):
        assert d.feed(scene(r), off=False) == "ACCEPT"
        assert d.demo.gate.samples[-1][1].note == "continuing tag"
    assert d.feed(scene(44, 2)) == "REMOVE"


def test_increased_processing_latency_cannot_replace_observation_time():
    d = Drop()
    prepare_unmarked(d)
    for radius in (31, 34, 37):
        d.feed(scene(radius, None))
    d.t += .045
    result = d.pipeline.process(scene(40, None), d.t)
    duty = d.demo.update_frame(result, d.t, d.t + .035)
    assert d.demo.control.engine.evaluable_count == 8
    assert d.demo.reason == "capture interval"
    assert not any(duty.values())


def test_one_missing_tag_preserves_track_not_hit():
    d = Drop()
    d.feed(scene(arm=True), 6)
    d.feed(detached(22))
    d.feed(detached(25))
    identity = d.demo.identity
    assert d.feed(detached(27, None)) == "WAIT"
    assert list(d.demo.window) == [True, True, False]
    assert d.demo.gate.gap_at is not None
    assert d.feed(detached(30), off=False) == "ACCEPT"
    assert d.demo.identity == identity
    assert sum(d.demo.window) == 3
    assert d.feed(detached(32, None)) == "HOLD"
    assert d.feed(detached(36), off=False) == "ACCEPT"


@pytest.mark.parametrize("case", ["second_miss", "switch", "jump", "multiple", "stale", "rejoin"])
def test_no_transfer_after_gap(case):
    d = Drop()
    d.feed(scene(arm=True), 6)
    d.feed(detached(23))
    d.feed(detached(26))
    d.feed(detached(30), off=False)
    assert d.feed(detached(32, None)) == "HOLD"
    image = detached(36)
    if case == "second_miss":
        image = detached(36, None)
    elif case == "switch":
        image = detached(36, 2)
    elif case == "jump":
        image = scene(36, x=210)
    elif case == "multiple":
        image[:, 160:] = scene(30, 2, 235)[:, 160:]
    elif case == "stale":
        d.t += .05
    else:
        image = scene(36, arm=True)
    assert d.feed(image) == "REMOVE"
    d.feed(scene(40), 4)


def test_no_credit_for_two_missing_views_before_release():
    d = Drop()
    d.feed(scene(arm=True), 6)
    d.feed(detached(23))
    d.feed(detached(26))
    d.feed(detached(28, None), 2)
    assert not any(d.demo.window)
    d.feed(detached(32))
    assert d.demo.last_guide is None


def test_rim_tag_alone_never_authorizes_output():
    d = Drop()
    for i in range(7):
        radius = 35 + i
        image = d.blank.copy()
        cv2.rectangle(image, (100-radius, 65), (100+radius, 65+2*radius), (235,)*3, -1)
        cv2.rectangle(image, (130 if i < 3 else 205, 90), (319, 110), (235,)*3, -1)
        dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
        draw = getattr(cv2.aruco, "generateImageMarker", None) or cv2.aruco.drawMarker
        tag = draw(dictionary, 1, 18)
        image[69:87, 91:109] = tag[:, :, None]
        d.feed(image)
    assert d.demo.gate.samples[-1][1].rim_tag
    assert d.demo.gate.released_at is None


def panel(width, height, side, dx=0, connected=False):
    """Separate tag scale from silhouette scale in camera-free trials."""
    frame = np.full((240, 320, 3), 90, np.uint8)
    cv2.rectangle(frame, (100-width//2, 100-height//2),
                  (100+width//2, 100+height//2), (235,)*3, -1)
    if connected:
        cv2.rectangle(frame, (125, 91), (319, 109), (235,)*3, -1)
    dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
    draw = getattr(cv2.aruco, "generateImageMarker", None) or cv2.aruco.drawMarker
    x, y = 100+dx-side//2, 100-side//2
    frame[y:y+side, x:x+side] = draw(dictionary, 1, side)[:, :, None]
    return frame


def test_tag_expansion_with_deforming_canopy():
    d = Drop()
    d.feed(panel(74, 72, 22, connected=True), 5)
    d.feed(panel(74, 72, 22))
    d.feed(panel(80, 71, 25))
    assert d.feed(panel(90, 70, 28), off=False) == "ACCEPT"
    assert d.feed(panel(94, 69, 31), off=False) == "ACCEPT"
    assert d.feed(panel(100, 72, 26)) == "REMOVE"


@pytest.mark.parametrize("case", ["tag_only", "body_only", "jump", "receding"])
def test_tag_and_body_must_agree(case):
    d = Drop()
    d.feed(panel(74, 72, 22, connected=True), 6)
    for i in range(3):
        w = 74 if case == "tag_only" else 74+12*i
        side = {"body_only": 22, "receding": 30-3*i}.get(case, 22+3*i)
        dx = (-12, 12, -12)[i] if case == "jump" else 0
        d.feed(panel(w, w, side, dx))
        assert d.demo.gate.samples[-1][1].observation.marker_valid_now
    assert d.demo.gate.released_at is None


def test_initial_bbox_reversal_retains_position_only():
    d = Drop()
    d.feed(scene(22, None, arm=True), 6)
    for radius, start in [(22, 134), (23, 132), (24, 145), (26, 162)]:
        assert d.feed(retreat(radius, start)) == "WAIT"
        expected = {22: 0, 23: 0, 24: 1, 26: 2}[radius]
        assert d.demo.control.engine.evaluable_count == expected
    d.feed(retreat(27, 150))
    assert d.demo.control.engine.evaluable_count == 0


def deformed_frame(d, size, area, tag=False):
    from dataclasses import replace
    from core.vision import MarkerHit
    d.t += .05
    raw = d.pipeline.process(scene(size // 2, None), d.t)
    # Model a concave canopy using a centered notch of the specified depth.
    h = size // 2
    depth = (size * size - area) // h
    contour = np.int32([(0, 0), (size, 0), (size, size), (h, size),
                        (h, size-depth), (0, size-depth)]) + 100 - h
    blob = replace(raw.blobs[0], area=cv2.contourArea(contour), contour=contour)
    markers = (MarkerHit(1, 100, 100),) if tag else ()
    frame = replace(raw, blobs=(blob,), area=blob.area, markers=markers)
    return d.demo.update_frame(frame, d.t, d.t + .015)


@pytest.mark.parametrize("case", ["recover", "flat", "second_dip", "marker", "lost"])
def test_deforming_body_pauses_without_credit(case):
    d = Drop()
    prepare_unmarked(d)
    for size, area in [(62, 3200), (68, 3900), (74, 3700)]:
        assert not any(deformed_frame(d, size, area).values())
    assert d.demo.control.engine.evaluable_count == 7
    assert not any(deformed_frame(d, 80, 3600).values())
    assert d.demo.state == "HOLD" and d.demo.control.engine.evaluable_count == 7
    if case == "lost":
        d.feed(d.blank)
        d.feed(scene(46, None))
        assert d.demo.state == "REMOVE"
        return
    size, area = {"flat": (80, 4700), "second_dip": (86, 3750)}.get(case, (86, 5000))
    duty = deformed_frame(d, size, area, case == "marker")
    assert any(duty.values()) == (case == "recover")
    assert d.demo.state == ("REJECT" if case == "recover" else "REMOVE")
