"""Conservative apparent approach detector for the upward-facing demo camera."""
from collections import deque
from math import hypot

from core.vision import edge_count


class ReleaseGate:
    """Require an edge entry, separation and sustained expansion on one track.

    These are candidate image-space thresholds at 20 Hz, not a measurement of
    height or proof of free fall. Only a confirmed empty scene resets a drop.
    """
    def __init__(self, cfg):
        self.roi = cfg.vision.roi
        self.min_area = cfg.vision.min_evaluable_area
        self.jump = cfg.vision.max_track_jump_px
        self.max_gap = 1.5 / cfg.camera.fps_target
        self.samples = deque(maxlen=3)
        self.reset()

    def reset(self):
        self.samples.clear()
        self.edge_frames = 0
        self.edge_at = self.released_at = None
        self.recovery_area = None
        self.paused = False
        self.clean_since = None
        self.tag = None
        self.gap_at = None
        self.phase = "WAIT"

    @staticmethod
    def _tag_area(frame):
        """Area in pixels of a verified quadrilateral, including direct releases."""
        if not frame.observation.marker_valid_now or len(frame.markers) != 1:
            return None
        if frame.split_tag_area is not None:
            return frame.split_tag_area
        corners = frame.markers[0].corners
        if len(corners) != 4:
            return None
        return abs(sum(x*v - y*u for (x, y), (u, v)
                       in zip(corners, corners[1:] + corners[:1]))) / 2

    @staticmethod
    def _tag_step(a, b):
        """Require a plausible displacement for both marker and enclosing body."""
        old, new = a.markers[0], b.markers[0]
        dx, dy = new.cx - old.cx, new.cy - old.cy
        body_x = b.observation.x - a.observation.x
        body_y = b.observation.y - a.observation.y
        span = min(b.bbox[2:])
        return (old.marker_id == new.marker_id
                and hypot(dx, dy) <= .25 * span
                and hypot(dx - body_x, dy - body_y) <= .30 * span)

    def _tag_approach(self, a, b, c):
        """Use tag expansion for approach; reject conflicting foreground motion."""
        areas = [self._tag_area(f) for f in (a, b, c)]
        if not all(areas) or not self._tag_step(a, b) or not self._tag_step(b, c):
            return False
        if any(len(f.blobs) > 1 and f.split_tag_area is None for f in (a, b, c)):
            return False
        edge_start = sum(blob.area for blob in a.blobs) - a.area
        edge_end = sum(blob.area for blob in c.blobs) - c.area
        # The canopy can deform without expanding equally along both axes.
        # A zoom of the entire scene or just an enlarged tag is not enough.
        return (edge_end <= 1.1 * edge_start
                and c.bbox[2] * c.bbox[3] > a.bbox[2] * a.bbox[3]
                and c.area > a.area
                and 1.04 * areas[0] <= areas[1] <= 2.25 * areas[0]
                and 1.04 * areas[1] <= areas[2] <= 2.25 * areas[1]
                and areas[2] >= 1.25 * areas[0])

    @staticmethod
    def _expanding_outline(frames):
        """Three consecutive single-body views expanding on both axes."""
        import cv2
        last = None
        for f in frames:
            if len(f.blobs) != 1 or f.markers or f.blobs[0].contour is None:
                return False
            hull = cv2.contourArea(cv2.convexHull(f.blobs[0].contour))
            if hull <= 0 or f.area < .55 * hull:
                return False
            size = (*f.bbox[2:], hull)
            if last and not all(1.04 * a <= b <= 1.4 * a for a, b in zip(last, size)):
                return False
            last = size
        return True

    def observe(self, frame, stamp, *, allow_pause=False):
        """Return whether evidence may be accumulated, never a fan command."""
        if self.phase == "REMOVE":
            return False
        obs = frame.observation
        if self.released_at is None:
            edge = any(0 < edge_count(b.bbox, self.roi) < 3 for b in frame.blobs)
            self.edge_frames = self.edge_frames + 1 if edge and not obs.frame_filling else 0
            if self.edge_frames >= 2:
                self.edge_at = stamp

        clean = (obs.object_count == 1 and not obs.association_ambiguous
                 and not obs.frame_filling and obs.track_id is not None
                 and frame.fully_visible and frame.area >= self.min_area
                 and frame.evaluable_raw and len(frame.markers) <= 1)
        split = frame.split_tag_area is not None and obs.marker_valid_now
        # One frame may preserve a trajectory, but contributes no evidence.
        # Only a missing tag (not a contour split) can pause active guidance.
        gap, self.gap_at = self.gap_at, None
        if (frame.tag_gap and gap is None and self.samples and self.tag is not None
                and self.samples[-1][1].split_tag_area is not None
                and (self.released_at is None or not frame.markers)
                and obs.tracking_stable and not obs.frame_filling and frame.fully_visible
                and obs.track_id == self.samples[-1][1].observation.track_id
                and 0 < stamp - self.samples[-1][0] <= self.max_gap):
            self.gap_at = stamp
            self.phase = "HOLD" if self.released_at is not None else "WAIT"
            return False
        if gap is not None and (not split or not 0 < stamp - gap <= self.max_gap):
            if self.released_at is not None:
                self.phase = "REMOVE"
                return False
            clean = False
        if self.released_at is not None and len(frame.blobs) != 1 and not split:
            self.phase = "REMOVE"
            return False
        if not clean:
            self.samples.clear()
            self.clean_since = None
            if self.released_at is not None:
                self.phase = "REMOVE"
            else:
                self.phase = "WAIT"
                self.tag = None
                if not obs.object_count or obs.frame_filling:
                    self.edge_at = None
            return False

        if self.edge_at is None:
            return False
        if self.samples:
            t, prev = self.samples[-1]
            old = prev.observation
            distance = hypot(obs.x - old.x, obs.y - old.y)
            interval = self.max_gap if gap is None else 2 * self.max_gap
            if (not 0 < stamp - t <= interval or not obs.tracking_stable
                    or old.track_id != obs.track_id
                    or distance > min(self.jump, .65 * max(prev.bbox[2:]))
                    or not .65 <= frame.area / prev.area <= 2.25
                    or (self.tag is not None and frame.markers
                        and self.tag != frame.markers[0].marker_id)):
                self.phase = "REMOVE"
                return False
        if frame.markers:
            self.tag = frame.markers[0].marker_id
        if not self.samples:
            self.clean_since = stamp
        self.samples.append((stamp, frame))

        if self.released_at is None:
            self.phase = "WAIT"
            if frame.rim_tag:
                return True
            if stamp - self.edge_at > .6:
                self.phase = "REMOVE"
                return False
            if len(self.samples) < 3 or (len(frame.blobs) != 1 and not split):
                return True
            (_, a), (_, b), (_, c) = self.samples
            if obs.marker_valid_now:
                approaching = self._tag_approach(a, b, c)
            else:
                # Keep the unmarked path independent of marker geometry.
                approaching = (b.area >= 1.04 * a.area and c.area >= 1.04 * b.area
                               and c.area >= 1.25 * a.area
                               and all(v >= 1.06 * u for u, v in zip(a.bbox[2:], c.bbox[2:])))
            if approaching:
                self.released_at = stamp
                self.phase = "RELEASE"
        else:
            # Do not keep driving a stationary, receding or landed object.
            first = self.samples[0][1]
            if obs.marker_valid_now:
                start_area, area = self._tag_area(first), self._tag_area(frame)
                previous_area = self._tag_area(prev)
                moving = (start_area and area and previous_area
                          and self._tag_step(prev, frame)
                          and area >= 1.06 * start_area
                          and previous_area <= area <= 2.25 * previous_area
                          and (not split or area > previous_area))
            else:
                moving = frame.area >= 1.06 * first.area
            if self.recovery_area is not None:
                # A paused view contributed no evidence. Require immediate
                # recovery above the pre-dip peak, not just above the trough.
                moving = (moving and not frame.markers and frame.area > self.recovery_area
                          and self._expanding_outline(f for _, f in self.samples))
                self.recovery_area = None
            elif (not moving and allow_pause and not self.paused and self.tag is None
                  and not frame.markers
                  and stamp - self.released_at < .6 and .90 * first.area <= frame.area < first.area
                  and self._expanding_outline(f for _, f in self.samples)):
                self.paused = True
                self.recovery_area = max(first.area, prev.area)
                self.phase = "HOLD"
                return False
            if frame.rim_tag or stamp - self.released_at >= .6 or not moving:
                self.phase = "REMOVE"
                return False
            self.phase = "TRACK"
        return True
