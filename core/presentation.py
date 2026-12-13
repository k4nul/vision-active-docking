"""Experimental presentation-and-release tracker for video-only verification."""
from collections import deque
from dataclasses import dataclass
from math import hypot, isfinite

from core.vision import MarkerDetector, _gray


@dataclass(frozen=True)
class Presentation:
    phase: str
    marker_id: int | None = None
    target: str | None = None
    center: tuple[float, float] | None = None
    position_source: str | None = None


class PresentationTracker:
    """Track one verified tag while it is presented and across short decoding gaps."""

    # Candidate limits for the fixed upward-looking camera. Live output is disabled.
    max_flow_age_s = .35
    max_flow_error_px = 1.5
    release_area_ratio = 1.30
    release_step_area_ratio = 1.04
    release_motion_px = 2

    def __init__(self, vision, frame_stale_s):
        self.detector = MarkerDetector(vision)
        self.history = deque(maxlen=vision.marker_history)
        self.hits_required = vision.positive_hits
        self.max_jump = vision.max_track_jump_px
        self.frame_stale_s = frame_stale_s
        self.reset()

    def reset(self):
        self.history.clear()
        self.ident = None
        self.target = None
        self.previous = None
        self.quad = None
        self.last_time = None
        self.last_decode = None
        self.held_area = None
        self.previous_area = None
        self.release_hits = 0
        self.released = False
        self.clear_frames = None

    def _discard(self, phase):
        was_locked = self.ident is not None or self.clear_frames is not None
        self.reset()
        if was_locked:
            self.clear_frames = 0
        return Presentation(phase)

    @staticmethod
    def _measure(quad, gray):
        import cv2
        import numpy as np

        height, width = gray.shape
        if not np.isfinite(quad).all() or np.any(quad < 0) or np.any(quad >= (width, height)):
            return None
        area = abs(cv2.contourArea(quad))
        if area < 16 or not cv2.isContourConvex(quad):
            return None
        return tuple(float(v) for v in quad.mean(axis=0)), area

    def _follow(self, gray, now):
        import cv2
        import numpy as np

        if self.quad is None or now - self.last_decode > self.max_flow_age_s:
            return None
        points = self.quad.reshape(-1, 1, 2)
        forward, good, _ = cv2.calcOpticalFlowPyrLK(self.previous, gray, points, None)
        if forward is None or good is None or not good.all():
            return None
        backward, good, _ = cv2.calcOpticalFlowPyrLK(gray, self.previous, forward, None)
        if backward is None or good is None or not good.all():
            return None
        if np.linalg.norm((backward - points).reshape(4, 2), axis=1).max() > self.max_flow_error_px:
            return None
        return forward.reshape(4, 2)

    def step(self, frame, timestamp, *, healthy=True):
        if (not healthy or not isfinite(timestamp) or
                (self.last_time is not None and not 0 < timestamp - self.last_time <= self.frame_stale_s)):
            return self._discard("LOST")

        gray = _gray(frame)
        tags = self.detector.detect_quads(gray)
        if self.clear_frames is not None:
            self.clear_frames = 0 if tags else self.clear_frames + 1
            if self.clear_frames >= self.history.maxlen:
                self.reset()
            return Presentation("WAITING_CLEAR")
        if len(tags) > 1 or (tags and self.ident is not None and tags[0][0] != self.ident):
            return self._discard("AMBIGUOUS")
        source = "marker" if tags else "flow"
        if tags:
            ident, quad = tags[0]
        elif self.ident is not None:
            ident, quad = self.ident, self._follow(gray, timestamp)
        else:
            self.history.append(None)
            return Presentation("WAITING")
        current = self._measure(quad, gray) if quad is not None else None
        if current is None:
            return self._discard("LOST")
        center, area = current
        displacement = 0.0
        if self.quad is not None:
            x, y = self.quad.mean(axis=0)
            displacement = hypot(center[0] - x, center[1] - y)
        if displacement > self.max_jump:
            return self._discard("LOST")

        self.previous, self.quad, self.last_time = gray, quad, timestamp
        if tags:
            self.last_decode = timestamp
        if self.ident is None:
            self.history.append(ident)
            if self.history.count(ident) < self.hits_required:
                return Presentation("READING", ident, center=center, position_source=source)
            self.ident = ident
            self.target = "ACCEPT" if ident in self.detector.valid_ids else "REJECT"
            self.held_area = self.previous_area = area
            return Presentation("PRESENTED", ident, self.target, center, source)

        if not self.released:
            growing = (area >= self.held_area * self.release_area_ratio
                       and area >= self.previous_area * self.release_step_area_ratio
                       and displacement >= self.release_motion_px)
            self.release_hits = self.release_hits + 1 if growing else 0
            self.released = self.release_hits >= 2
        self.previous_area = area
        phase = "FALLING" if self.released else "PRESENTED"
        return Presentation(phase, ident, self.target, center, source)
