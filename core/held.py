"""Decide while the drop object is still held from above (release demo only).

The upward camera sees the object and the arm as one silhouette touching a
single image edge. The hand grips from above, so it cannot cover a downward
marker. A held view supplies identification only; it never confirms a drop.
Thresholds are candidates chosen from recorded demo drops (session
2026-12-15-1031) and still need live confirmation.
"""
from collections import deque
from math import hypot

from core.vision import edge_count

REJECT_FRAMES = 20     # marked drops showed at most 9 untagged held frames before the first read
REJECT_SECONDS = 1.0
HELD_OUTPUT_LIMIT_S = 5.0
TIP_FRACTION = 0.30    # far part of the silhouette, away from the entry edge
FRAGMENT_FRACTION = 0.25  # small detached piece of a held body, untagged run only
SMOOTH_FRAMES = 4        # about 0.2 s of held guidance points averaged
SMOOTH_RESET_S = 0.1     # a longer output gap restarts the average


class HeldJudge:
    def __init__(self, cfg):
        v = cfg.vision
        self.roi = v.roi
        self.valid_ids = set(v.valid_marker_ids)
        self.margin = v.marker_bbox_margin_px
        self.min_area = v.min_evaluable_area
        self.jump = v.max_track_jump_px
        self.max_gap = 1.5 / cfg.camera.fps_target
        self.hits_required = v.positive_hits
        self.window = deque(maxlen=v.marker_history)
        self.reset()

    def reset(self):
        self.window.clear()
        self.marker_id = None
        self.decision = None
        self.held = False
        self.last = None            # (t, blob) of the previous held view
        self.last_held_at = None
        self.empty_since = None     # start of the current untagged held run
        self.empty_frames = 0
        self.output_since = None
        self.point = None
        self.tag_point = None       # (t, x, y) of the last marker on the held body
        self.out = None             # (t, x, y) of the last guided point
        self.recent = deque(maxlen=SMOOTH_FRAMES)  # (t, decision, x, y) before release
        self.entry = None           # side of the last one-side held view in this try

    def _inside(self, marker, bbox):
        x, y, w, h = bbox
        m = self.margin
        return x - m <= marker.cx <= x + w + m and y - m <= marker.cy <= y + h + m

    def _sides(self, bbox):
        """ROI sides the bbox touches, as names."""
        rx, ry, rw, rh = self.roi
        x, y, w, h = bbox
        return {side for side, hit in (("top", y <= ry), ("bottom", y + h >= ry + rh),
                                       ("left", x <= rx), ("right", x + w >= rx + rw)) if hit}

    def _tip(self, blob, entry=None):
        """Mean of contour points in the part farthest from the entry edge."""
        rx, ry, rw, rh = self.roi
        x, y, w, h = blob.bbox
        if blob.contour is None or not len(blob.contour):
            return None
        points = blob.contour.reshape(-1, 2)
        if entry is None:
            touched = self._sides(blob.bbox)
            entry = next((e for e in ("top", "bottom", "left") if e in touched), "right")
        if entry == "top":                # entered from the top: tip is the bottom
            depth, extent = points[:, 1] - y, h
        elif entry == "bottom":
            depth, extent = (y + h) - points[:, 1], h
        elif entry == "left":
            depth, extent = points[:, 0] - x, w
        else:
            depth, extent = (x + w) - points[:, 0], w
        far = points[depth >= (1 - TIP_FRACTION) * extent]
        if not len(far):
            return None
        return float(far[:, 0].mean()), float(far[:, 1].mean())

    def _held_view(self, result):
        obs = result.observation
        if len(result.blobs) != 1 or obs.frame_filling:
            return None
        blob = result.blobs[0]
        rx, ry, rw, rh = self.roi
        if blob.area < self.min_area or blob.area >= .5 * rw * rh:
            return None
        sides = self._sides(blob.bbox)
        if len(sides) == 1:
            self.entry = next(iter(sides))
            return blob
        # Arm and object spanning to the opposite side (seen 11:13): accept only
        # when one side is where this try's hand last entered.
        if self.entry in sides and sides in ({"top", "bottom"}, {"left", "right"}):
            return blob
        return None

    def isolated_tag(self, result):
        """Allow a continuous, uniquely enclosed tag beside distant edge strips."""
        if (len(result.markers) != 1 or len(result.blobs) < 2
                or result.tag_path_length < self.hits_required
                or result.observation.frame_filling):
            return None
        tag = result.markers[0]
        if tag.marker_id not in self.valid_ids or len(tag.corners) != 4:
            return None
        import cv2
        rx, ry, rw, rh = self.roi
        center = (tag.cx-rx, tag.cy-ry)
        matches = [b for b in result.blobs if b.contour is not None
                   and cv2.pointPolygonTest(b.contour, center, False) > 0]
        if len(matches) != 1:
            return None
        body = matches[0]
        if (not self.min_area <= body.area < rw*rh/2 or edge_count(body.bbox, self.roi) >= 3
                or any(cv2.pointPolygonTest(body.contour, (x-rx, y-ry), False) < 0
                       for x, y in tag.corners)):
            return None
        x, y, w, h = body.bbox
        peripheral = False
        for other in result.blobs:
            if other is body:
                continue
            u, v, a, b = other.bbox
            # A small border fragment may have an overlapping bounding box.
            # Use clearance from the entire tag, not from the arm's bounding box.
            gap = min(u-rx, v-ry, rx+rw-u-a, ry+rh-v-b)
            if gap > 0:
                if (peripheral or gap > self.margin or other.area >= .1*body.area
                        or not (max(px for px, _ in tag.corners) + self.margin < u
                                or min(px for px, _ in tag.corners) > u+a+self.margin
                                or max(py for _, py in tag.corners) + self.margin < v
                                or min(py for _, py in tag.corners) > v+b+self.margin)):
                    return None
                peripheral = True
                continue
            if max(u-x-w, x-u-a, v-y-h, y-v-b) <= self.margin:
                return None
            # A large compact region could be another object. Only long, thin
            # regions spanning most of a frame dimension qualify as edge strips.
            strip = (a >= .6*rw and a >= 3*b) or (b >= .6*rh and b >= 3*a)
            if other.area >= body.area/2 and not strip:
                return None
        return tag

    def _marked_edge_gap(self, result, stamp):
        """Keep a decoded tag across a brief loss of contact with the entry edge."""
        if (self.last is None or not self.held or self.tag_point is None
                or len(result.blobs) != 1 or len(result.markers) != 1
                or result.observation.frame_filling or result.observation.association_ambiguous):
            return None
        t, old = self.last
        tag, blob = result.markers[0], result.blobs[0]
        x, y, w, h = blob.bbox
        rx, ry, rw, rh = self.roi
        gaps = {"left": x-rx, "right": rx+rw-x-w, "top": y-ry, "bottom": ry+rh-y-h}
        # Only bridge one frame. A detached or stationary object cannot seed another.
        if (self._sides(old.bbox) != {self.entry} or self._sides(blob.bbox)
                or gaps[self.entry] > self.margin or not 0 < stamp-t <= self.max_gap
                or not self.min_area <= blob.area < .5*rw*rh
                or not .8 <= blob.area/old.area <= 1.2
                or hypot(blob.cx-old.cx, blob.cy-old.cy) > self.margin
                or tag.marker_id != self.marker_id or self.tag_point[0] != t
                or hypot(tag.cx-self.tag_point[1], tag.cy-self.tag_point[2]) > self.margin
                or not (x <= tag.cx < x+w and y <= tag.cy < y+h)):
            return None
        return blob

    def observe(self, result, stamp, saw_marker):
        """Update evidence; return the latched decision (None, ACCEPT or REJECT)."""
        blob = self._held_view(result) or self._marked_edge_gap(result, stamp)
        body = blob if blob is not None else self._fragment_view(result)
        if body is not None and self.last is not None:
            t, old = self.last
            if (not 0 < stamp - t <= self.max_gap
                    or hypot(body.cx - old.cx, body.cy - old.cy) > self.jump):
                self._break()
        self.held = blob is not None
        if saw_marker and self.decision == "REJECT":
            self.decision = None        # never keep REJECT after a valid marker
        if body is None:
            self._break()
            return self.decision
        if blob is None:
            # A fragment view only extends the untagged run (REJECT evidence).
            # It never adds ACCEPT evidence or a guidance point.
            self.last = (stamp, body)
            self._count_empty(result.markers, stamp, saw_marker)
            return self.decision
        self.last = (stamp, blob)
        self.last_held_at = stamp
        markers = result.markers
        valid = (len(markers) == 1 and markers[0].marker_id in self.valid_ids
                 and self._inside(markers[0], blob.bbox))
        if valid:
            if markers[0].marker_id != self.marker_id:
                self.window.clear()
                self.marker_id = markers[0].marker_id
            self.tag_point = (stamp, markers[0].cx, markers[0].cy)
        elif markers:
            self.window.clear()          # another ID or several tags: no association
            self.marker_id = None
        self.window.append(valid)
        if valid and sum(self.window) >= self.hits_required:
            self.decision = "ACCEPT"
        self._count_empty(markers, stamp, saw_marker)
        self.point = self._point(blob, stamp)
        return self.decision

    def _count_empty(self, markers, stamp, saw_marker):
        if markers:
            self.empty_since, self.empty_frames = None, 0
            return
        if self.empty_since is None:
            self.empty_since = stamp
        self.empty_frames += 1
        if (self.decision is None and not saw_marker
                and self.empty_frames >= REJECT_FRAMES
                and stamp - self.empty_since >= REJECT_SECONDS):
            self.decision = "REJECT"

    def _fragment_view(self, result):
        """The held body plus one small detached piece next to it.

        Recorded unmarked drops showed such pieces while held (session
        2026-12-15-1053); they must be under a quarter of the body and lie
        within the body's box enlarged by the marker margin.
        """
        if len(result.blobs) != 2 or result.observation.frame_filling:
            return None
        sides = [edge_count(b.bbox, self.roi) for b in result.blobs]
        if sorted(sides) != [0, 1]:
            return None
        body = result.blobs[sides.index(1)]
        piece = result.blobs[sides.index(0)]
        rx, ry, rw, rh = self.roi
        if (body.area < self.min_area or body.area >= .5 * rw * rh
                or piece.area >= FRAGMENT_FRACTION * body.area):
            return None
        x, y, w, h = body.bbox
        u, v, a, c = piece.bbox
        m = self.margin
        if u > x + w + m or u + a < x - m or v > y + h + m or v + c < y - m:
            return None
        return body

    def _point(self, blob, stamp):
        if self.decision == "ACCEPT" and self.tag_point and stamp - self.tag_point[0] <= .25:
            return self.tag_point[1:]
        return self._tip(blob, self.entry)

    def guided(self, stamp, point):
        """Remember where output was last applied, for continuity checks."""
        self.out = (stamp, *point)

    def smooth(self, stamp, point):
        """Average recent held guidance points so a swinging hand does not
        swap fan levels frame by frame. Restarts after a gap or a new decision."""
        if self.recent and (stamp - self.recent[-1][0] > SMOOTH_RESET_S + 1e-6
                            or self.recent[-1][1] != self.decision):
            self.recent.clear()
        self.recent.append((stamp, self.decision, *point))
        n = len(self.recent)
        return (sum(r[2] for r in self.recent) / n, sum(r[3] for r in self.recent) / n)

    def follow(self, result, stamp):
        """Point for keeping a latched decision through a non-held view.

        Supplies no evidence. Accepts only (A) the arm and the object as two
        regions, one touching one edge and one touching none, or (B) one region
        crossing a corner (two edges) without filling the frame; the object must
        stay near the last guided point.
        """
        if self.decision is None or self.out is None:
            return None
        t, ox, oy = self.out
        if not 0 < stamp - t <= 2 * self.max_gap or result.observation.frame_filling:
            return None
        blobs = result.blobs
        rx, ry, rw, rh = self.roi
        point = None
        body = self._fragment_view(result)
        if body is not None:
            # Held body with a small detached piece: guide from the body.
            tags = [m for m in result.markers if self._inside(m, body.bbox)]
            if (self.decision == "ACCEPT" and len(result.markers) == 1 and tags
                    and tags[0].marker_id in self.valid_ids):
                point = (tags[0].cx, tags[0].cy)
            else:
                point = self._tip(body)
        elif len(blobs) == 2:
            sides = [edge_count(b.bbox, self.roi) for b in blobs]
            if sorted(sides) != [0, 1]:
                return None
            body = blobs[sides.index(0)]
            if body.area < self.min_area:
                return None
            point = (body.cx, body.cy)
            tags = [m for m in result.markers if self._inside(m, body.bbox)]
            if (self.decision == "ACCEPT" and len(result.markers) == 1 and tags
                    and tags[0].marker_id in self.valid_ids):
                point = (tags[0].cx, tags[0].cy)
        elif len(blobs) == 1:
            blob = blobs[0]
            if edge_count(blob.bbox, self.roi) != 2 or blob.area >= .5 * rw * rh:
                return None
            point = self._tip(blob)
        if point is None or hypot(point[0] - ox, point[1] - oy) > self.jump:
            return None
        return point

    def _break(self):
        self.window.clear()
        self.marker_id = None
        self.last = None
        self.empty_since, self.empty_frames = None, 0
