"""Independent path tracking across a flexible canopy's silhouette changes."""
import cv2
import numpy as np
import pytest

from tools import continuous_demo as app


def view(side=24, tag=1, *, split=False, attached=False, extra=False, offset=0):
    image = np.full((240, 320, 3), 90, np.uint8)
    white = (235,)*3
    bottom = 140 if split else 176 + side - 24
    cv2.rectangle(image, (60, 60), (140, bottom), white, -1)
    cv2.rectangle(image, (130 if attached else 205, 90), (319, 110), white, -1)
    x, y = 100 + offset, 165 if split else 144
    if extra:
        cv2.circle(image, (225, 185), 24, white, -1)
    if tag is not None:
        dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
        draw = getattr(cv2.aruco, "generateImageMarker", None) or cv2.aruco.drawMarker
        cv2.rectangle(image, (x-side//2-3, y-side//2-3),
                      (x+side//2+2, y+side//2+2), (255,)*3, -1)
        image[y-side//2:y+side//2, x-side//2:x+side//2] = draw(dictionary, tag, side)[:, :, None]
    return image


@pytest.mark.parametrize("case", ["rejoin", "arm_exits", "third", "changed", "lost", "jump", "late"])
def test_independent_path_requires_reconfirmation(case):
    cfg = app.hw_config.load(app.CONFIG)
    demo = app.Demo(cfg, release=True, held=False)  # release gate alone; held path: test_held.py
    pipe = app.VisionPipeline(cfg.vision, demo_association=True, release_association=True)
    t = 0.

    def feed(image, guide=False):
        nonlocal t
        t += .05
        frame = pipe.process(image, t)
        if frame is not None:
            duty = demo.update_frame(frame, t, t + .015)
            assert any(duty.values()) == guide, (t, demo.state, frame.note)
        return frame

    for _ in range(32):
        feed(np.full((240, 320, 3), 90, np.uint8))
    for _ in range(6):
        feed(view(attached=True))
    assert demo.gate.phase == "WAIT"
    first = feed(view(split=True))
    assert len(first.blobs) == 3 and first.tag_path_length >= 3
    assert sum(demo.window) == 0
    frame = feed(view(split=True, extra=case=="third",
                      tag={"changed": 2, "lost": None}.get(case, 1),
                      offset=45 if case=="jump" else 0))
    if case == "late":
        for _ in range(6):
            feed(view(split=True))
    if case == "rejoin":
        assert frame.tag_path_length >= 4
    assert sum(demo.window) == 0
    for side in (24, 28, 32):
        image = view(side)
        if case == "arm_exits":
            image[:, 185:] = 90
        result = feed(image, guide=case in ("rejoin", "arm_exits") and side == 32)
        if case == "arm_exits":
            assert result.split_tag_area is not None
    assert demo.last_guide == ("ACCEPT" if case in ("rejoin", "arm_exits") else None)
