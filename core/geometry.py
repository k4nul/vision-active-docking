"""Per-frame detections as plain rows, and a pipeline that takes them injected.

A row is ``[t, blobs, tags]`` in the format written by the release demo's
geometry log: ``blob = [cx, cy, area, [x, y, w, h], [[px, py], ...]]`` and
``tag = [marker_id, cx, cy, [[x, y] * 4]]``. The ROS demo path sends the same
content, so a recorded run and a ROS replay drive identical decision code.
"""
import numpy as np

from core.vision import Blob, MarkerHit, VisionPipeline

BLANK = np.zeros((240, 320), np.uint8)


def to_detections(blobs, tags):
    """Rows to (Blob list, MarkerHit list); raises ValueError on a malformed row."""
    out_blobs, out_tags = [], []
    for cx, cy, area, bbox, contour in blobs:
        if len(bbox) != 4:
            raise ValueError("bbox needs four values")
        points = np.asarray(contour, np.int32).reshape(-1, 2)
        out_blobs.append(Blob(float(cx), float(cy), float(area), tuple(int(v) for v in bbox),
                              points.reshape(-1, 1, 2)))
    for marker_id, cx, cy, corners in tags:
        corners = tuple(tuple(float(v) for v in c) for c in corners)
        if len(corners) != 4 or any(len(c) != 2 for c in corners):
            raise ValueError("a tag needs four corners")
        out_tags.append(MarkerHit(int(marker_id), float(cx), float(cy), corners))
    return out_blobs, out_tags


class _Injected:
    ready = True

    def __init__(self, valid_ids=()):
        self.valid_ids = set(valid_ids)
        self.items = []

    def detect(self, gray):
        return self.items


class InjectedPipeline:
    """VisionPipeline whose detector and marker reader return given detections."""

    def __init__(self, vision_cfg, release=True):
        self.blobs = _Injected()
        self.tags = _Injected(vision_cfg.valid_marker_ids)
        self.pipeline = VisionPipeline(vision_cfg, detector=self.blobs, markers=self.tags,
                                       demo_association=True, release_association=release)

    def process(self, blobs, tags, stamp):
        self.blobs.items, self.tags.items = blobs, tags
        return self.pipeline.process(BLANK, stamp)
