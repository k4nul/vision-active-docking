"""Injected detections reproduce the camera pipeline and the demo exactly."""
import json

import cv2
import pytest

from core import hw_config
from core.camera import SyntheticSource
from core.geometry import InjectedPipeline, to_detections
from core.vision import VisionPipeline
from tools import continuous_demo as app
from tools.demo_replay_compare import compare


def test_malformed_rows_are_rejected():
    with pytest.raises(ValueError):
        to_detections([[1, 2, 3, [0, 0, 1], []]], [])
    with pytest.raises(ValueError):
        to_detections([], [[1, 2, 3, [[0, 0]] * 3]])


def _recorded_run():
    cfg = app.hw_config.load(app.CONFIG)
    pipe = VisionPipeline(cfg.vision, demo_association=True, release_association=True)
    blank = SyntheticSource(empty_frames=10, marker_id=None).read()[0]
    held = SyntheticSource(empty_frames=0, marker_id=1, radius=25, start=(100, 100),
                           velocity=(0, 0)).read()[0]
    cv2.rectangle(held, (122, 91), (319, 109), (235,) * 3, -1)
    rows, live = [], []
    demo = app.Demo(cfg, release=True)
    import io
    log = app.GeometryLog(io.StringIO())
    for i, frame in enumerate([blank] * 50 + [held] * 30 + [blank] * 10):
        result = pipe.process(frame, i * .05)
        if result is None:
            continue
        log.write(i * .05, result)
        duty = demo.update_frame(result, i * .05, i * .05 + .015)
        live.append((*duty.values(), demo.state))
    rows = [json.loads(line) for line in log.stream.getvalue().splitlines()]
    return cfg, rows, live


def test_injected_rows_reproduce_live_demo_output():
    cfg, rows, live = _recorded_run()
    assert any(any(v[:4]) for v in live)          # premise: output happened
    injected = InjectedPipeline(cfg.vision)
    demo = app.Demo(cfg, release=True)
    replay = []
    for t, blobs, tags in rows:
        result = injected.process(*to_detections(blobs, tags), t)
        duty = demo.update_frame(result, t, t + .015)
        replay.append((*duty.values(), demo.state))
    assert replay == live


def test_compare_reports_each_changed_field():
    cfg, rows, live = _recorded_run()
    commands = [dict(zip(("north", "south", "east", "west", "state"), v),
                     sequence=i, frame_s=rows[i][0], received_s=rows[i][0] + .015,
                     force_off=not any(v[:4]))
                for i, v in enumerate(live)]
    assert compare(rows, commands, cfg)["mismatches"] == []
    commands[-1]["state"] = "X"
    commands[0]["north"] = 9
    assert len(compare(rows, commands, cfg)["mismatches"]) == 2
    assert compare(rows, commands[:-5], cfg)["missing"] == 5
