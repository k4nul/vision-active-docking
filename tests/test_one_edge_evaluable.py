"""One-edge evaluable rule for the upward camera (session 2026-12-14-2032)."""
from dataclasses import replace

import pytest

from core import hw_config
from core.hw_config import VisionConfig
from core.vision import Blob, center_inside, edge_count

ROI = (0, 0, 320, 240)


def test_edge_count():
    assert edge_count((10, 10, 50, 50), ROI) == 0
    assert edge_count((80, 0, 170, 160), ROI) == 1
    assert edge_count((0, 0, 170, 210), ROI) == 2
    assert edge_count((0, 0, 320, 240), ROI) == 4


def test_center_margin():
    assert center_inside(Blob(150, 100, 8000, (80, 0, 170, 160)), ROI, 40)
    assert not center_inside(Blob(150, 20, 3000, (80, 0, 170, 40)), ROI, 40)


def test_default_is_off_and_four_fan_turns_it_on():
    assert VisionConfig().one_edge_evaluable is False
    assert hw_config.load().vision.one_edge_evaluable is False
    v = hw_config.load("config/hardware-rpi-pca9685-4fan.yaml").vision
    assert v.one_edge_evaluable is True and v.one_edge_center_margin_px == 40


def _pipeline(one_edge):
    cv2 = pytest.importorskip("cv2")
    np = pytest.importorskip("numpy")
    if not hasattr(cv2, "aruco"):
        pytest.skip("cv2.aruco unavailable")
    from core.vision import VisionPipeline
    cfg = replace(VisionConfig(), one_edge_evaluable=one_edge)
    p = VisionPipeline(cfg)
    bg = np.full((240, 320, 3), 40, np.uint8)
    for i in range(cfg.background_frames):
        p.process(bg, i * .05)
    return p, bg, np


@pytest.mark.parametrize("one_edge,expected", [(False, False), (True, True)])
def test_held_object_touching_top_edge(one_edge, expected):
    p, bg, np = _pipeline(one_edge)
    frame = bg.copy()
    frame[0:150, 100:220] = 220  # stick + canopy blob touching only the top edge
    r = p.process(frame, 1.0)
    assert r.edges_touched == 1 and r.fully_visible is False
    assert r.evaluable_raw is expected
    assert r.observation.marker_roi_evaluable is expected


def test_two_edges_or_edge_centre_stay_unevaluable():
    p, bg, np = _pipeline(True)
    frame = bg.copy()
    frame[0:200, 0:150] = 220  # corner: two edges
    r = p.process(frame, 1.0)
    assert r.edges_touched == 2 and r.evaluable_raw is False
    p, bg, np = _pipeline(True)
    frame = bg.copy()
    frame[0:50, 100:220] = 220  # one edge but centre within 40 px of it
    r = p.process(frame, 1.0)
    assert r.edges_touched == 1 and r.evaluable_raw is False
