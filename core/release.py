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
        self.tag = None
        self.phase = "WAIT"

    def observe(self, frame, stamp):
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
        if self.released_at is not None and len(frame.blobs) != 1:
            self.phase = "REMOVE"
            return False
        if not clean:
            self.samples.clear()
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
            if (not 0 < stamp - t <= self.max_gap or not obs.tracking_stable
                    or old.track_id != obs.track_id
                    or distance > min(self.jump, .65 * max(prev.bbox[2:]))
                    or not .65 <= frame.area / prev.area <= 2.25
                    or (self.tag is not None and frame.markers
                        and self.tag != frame.markers[0].marker_id)):
                self.phase = "REMOVE"
                return False
        if frame.markers:
            self.tag = frame.markers[0].marker_id
        self.samples.append((stamp, frame))

        if self.released_at is None:
            self.phase = "WAIT"
            if stamp - self.edge_at > .6:
                self.phase = "REMOVE"
                return False
            if len(frame.blobs) != 1 or len(self.samples) < 3:
                return True
            (_, a), (_, b), (_, c) = self.samples
            if (b.area >= 1.04 * a.area and c.area >= 1.04 * b.area
                    and c.area >= 1.25 * a.area
                    and all(v >= 1.06 * u for u, v in zip(a.bbox[2:], c.bbox[2:]))):
                self.released_at = stamp
                self.phase = "RELEASE"
        else:
            # Do not keep driving a stationary, receding or landed object.
            if stamp - self.released_at >= .6 or frame.area < 1.06 * self.samples[0][1].area:
                self.phase = "REMOVE"
                return False
            self.phase = "TRACK"
        return True
