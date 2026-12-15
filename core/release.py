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
        self.clean_since = None
        self.tag = None
        self.gap_at = None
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
            if split:
                # For a deforming silhouette, verify expansion of the rigid
                # tag and its enclosing box together, on three detached views.
                if any(f.split_tag_area is None for f in (a, b, c)):
                    return True
                areas = [f.split_tag_area for f in (a, b, c)]
                # Reject common expansion of both regions (camera motion).
                edge_start = sum(blob.area for blob in a.blobs) - a.area
                edge_end = sum(blob.area for blob in c.blobs) - c.area
                if (edge_end > 1.1 * edge_start or not all(
                        f.observation.marker_valid_now and f.marker_id == c.marker_id
                        for f in (a, b, c))):
                    return True
                if not (c.bbox[2] * c.bbox[3] >= 1.25 * a.bbox[2] * a.bbox[3]
                        and c.area > a.area):
                    return True
            else:
                areas = [a.area, b.area, c.area]
            if (areas[1] >= 1.04 * areas[0] and areas[2] >= 1.04 * areas[1]
                    and areas[2] >= 1.25 * areas[0]
                    and all(v >= 1.06 * u for u, v in zip(a.bbox[2:], c.bbox[2:]))):
                self.released_at = stamp
                self.phase = "RELEASE"
        else:
            # Do not keep driving a stationary, receding or landed object.
            if (frame.rim_tag or stamp - self.released_at >= .6 or frame.area < 1.06 * self.samples[0][1].area
                    or (split and (prev.split_tag_area is None
                                   or frame.split_tag_area <= prev.split_tag_area))):
                self.phase = "REMOVE"
                return False
            self.phase = "TRACK"
        return True
