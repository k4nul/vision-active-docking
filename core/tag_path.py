"""Short independent ArUco history. A path alone never authorizes output."""
from collections import deque
from math import hypot, sqrt


class TagPath:
    def __init__(self):
        self.samples = deque(maxlen=8)
        self.reset()

    def reset(self):
        self.samples.clear()
        self.anchor = None
        self.body = None
        self.separate = False

    def observe(self, markers, valid_ids, t):
        """Follow one decoded ID, regardless of foreground segmentation."""
        import cv2
        import numpy as np
        if len(markers) != 1 or markers[0].marker_id not in valid_ids:
            self.reset()
            return
        tag = markers[0]
        quad = np.float32(tag.corners)
        if quad.shape != (4, 2) or not np.isfinite(quad).all() or not cv2.isContourConvex(quad):
            self.reset()
            return
        area = cv2.contourArea(quad)
        if area <= 0:
            self.reset()
            return
        if self.samples:
            last, old, size = self.samples[-1]
            if (tag.marker_id != old.marker_id or not 0 < t - last <= .075
                    or not .5 <= area / size <= 2
                    or hypot(tag.cx - old.cx, tag.cy - old.cy) > sqrt(size)):
                self.reset()
        self.samples.append((t, tag, area))

    def attach(self, bbox):
        if self.samples:
            t, tag, _ = self.samples[-1]
            self.anchor = t, tag, bbox
            self.body = None
            self.separate = False

    def support(self, interior, edge_count, roi):
        """Keep a possible body while a tag briefly becomes its own contour.

        An extra interior component is permitted only as a compact footprint
        of the decoded tag. This observation supplies no authentication hits.
        """
        if not self.samples or self.anchor is None:
            return False
        t, tag, area = self.samples[-1]
        if (t - self.anchor[0] > .3 or edge_count > 1 or not 1 <= len(interior) <= 2):
            self.anchor = None
            return False
        import cv2
        rx, ry, _, _ = roi
        pt = (tag.cx - rx, tag.cy - ry)
        body = max(interior, key=lambda b: b.area)
        if len(interior) == 2:
            chip = next(b for b in interior if b is not body)
            if (not .65 * area <= chip.area <= 2 * area or chip.area > .25 * body.area
                    or hypot(chip.cx - tag.cx, chip.cy - tag.cy) > .3 * sqrt(area)
                    or chip.contour is None or cv2.pointPolygonTest(chip.contour, pt, False) <= 0):
                self.anchor = None
                return False
        if body.contour is None:
            self.anchor = None
            return False
        distance = cv2.pointPolygonTest(body.contour, pt, True)
        old = self.body
        if (distance < -1.5 * sqrt(area)
                or (old and (hypot(body.cx-old.cx, body.cy-old.cy) > .25 * min(old.bbox[2:])
                             or not .60 <= body.area / old.area <= 1.8))):
            self.anchor = None
            return False
        self.body = body
        self.separate |= distance < 0 or len(interior) == 2
        return (self.separate and old is not None and len(self.samples) >= 3
                and len(interior) == 1 and distance > 0)
