"""Static-background foreground tracking plus ArUco marker association.

Needs numpy and OpenCV with cv2.aruco (python3-opencv on Raspberry Pi OS).
Object detection and marker verification stay separate: a missing tag never
proves an object is invalid, and more than one blob makes association
ambiguous so the decision core suppresses REJECT airflow.
"""
from dataclasses import dataclass, field
from math import hypot
from typing import Optional

from core.decision import Observation
from core.hw_config import VisionConfig
from core.tag_path import TagPath


@dataclass(frozen=True)
class Blob:
    cx: float
    cy: float
    area: float
    bbox: tuple  # x, y, w, h
    contour: object = field(default=None, repr=False, compare=False)


def edge_count(bbox, roi):
    """Number of ROI sides (0..4) the bbox touches or crosses."""
    rx, ry, rw, rh = roi
    bx, by, bw, bh = bbox
    return sum((bx <= rx, by <= ry, bx + bw >= rx + rw, by + bh >= ry + rh))


def center_inside(blob, roi, margin):
    rx, ry, rw, rh = roi
    return (rx + margin <= blob.cx <= rx + rw - margin
            and ry + margin <= blob.cy <= ry + rh - margin)


@dataclass(frozen=True)
class MarkerHit:
    marker_id: int
    cx: float
    cy: float
    corners: tuple = ()


@dataclass(frozen=True)
class FrameResult:
    timestamp: float
    observation: Observation
    blobs: tuple = ()
    markers: tuple = ()
    vx: float = 0.0
    vy: float = 0.0
    marker_id: int = -1
    sharpness: float = 0.0
    note: str = ""
    edge_ignored: int = 0
    # Diagnostics only (session 2026-12-14-2019): not used by the decision.
    bbox: tuple | None = None
    area: float | None = None
    fully_visible: bool | None = None
    evaluable_raw: bool | None = None
    edges_touched: int | None = None
    split_tag_area: float | None = None
    tag_gap: bool = False
    rim_tag: bool = False
    tag_path_length: int = 0


def _gray(frame):
    import cv2
    if frame.ndim == 2:
        return frame
    return cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)


class ForegroundDetector:
    def __init__(self, cfg: VisionConfig):
        self.cfg = cfg
        self._acc = None
        self._count = 0
        self.background = None

    @property
    def ready(self):
        return self.background is not None

    def add_background(self, frame):
        import numpy as np
        gray = _gray(frame).astype(np.float32)
        self._acc = gray if self._acc is None else self._acc + gray
        self._count += 1
        if self._count >= self.cfg.background_frames:
            self.background = (self._acc / self._count).astype(np.uint8)
        return self.ready

    def detect(self, gray):
        import cv2
        x, y, w, h = self.cfg.roi
        diff = cv2.absdiff(self.background[y:y + h, x:x + w], gray[y:y + h, x:x + w])
        diff = cv2.GaussianBlur(diff, (5, 5), 0)
        _, mask = cv2.threshold(diff, self.cfg.diff_threshold, 255, cv2.THRESH_BINARY)
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        blobs = []
        for contour in contours:
            area = cv2.contourArea(contour)
            if area < self.cfg.min_contour_area:
                continue
            m = cv2.moments(contour)
            if m["m00"] <= 0:
                continue
            bx, by, bw, bh = cv2.boundingRect(contour)
            blobs.append(Blob(m["m10"] / m["m00"] + x, m["m01"] / m["m00"] + y,
                              area, (bx + x, by + y, bw, bh), contour))
        return sorted(blobs, key=lambda b: b.area, reverse=True)


class CentroidTracker:
    """Single-object nearest-centroid tracker with conservative identity."""

    def __init__(self, cfg: VisionConfig):
        self.cfg = cfg
        self.next_id = 1
        self.track_id = None
        self.last = None
        self.last_t = None
        self.missing = 0

    def update(self, blobs, t):
        """Return (track_id, blob, vx, vy, stable)."""
        if not blobs:
            self.missing += 1
            if self.missing > self.cfg.max_missing_frames:
                self.track_id, self.last, self.last_t = None, None, None
            return None, None, 0.0, 0.0, False
        blob = blobs[0]
        if self.last is not None:
            blob = min(blobs, key=lambda b: hypot(b.cx - self.last.cx, b.cy - self.last.cy))
        stable = True
        vx = vy = 0.0
        if self.last is None:
            self.track_id = self.next_id
            self.next_id += 1
            stable = False  # one frame is not a stable track yet
        else:
            jump = hypot(blob.cx - self.last.cx, blob.cy - self.last.cy)
            if jump > self.cfg.max_track_jump_px:
                self.track_id = self.next_id  # identity cannot be carried over
                self.next_id += 1
                stable = False
            elif t > self.last_t:
                vx = (blob.cx - self.last.cx) / (t - self.last_t)
                vy = (blob.cy - self.last.cy) / (t - self.last_t)
        self.last, self.last_t, self.missing = blob, t, 0
        return self.track_id, blob, vx, vy, stable


class MarkerDetector:
    def __init__(self, cfg: VisionConfig):
        import cv2
        if not hasattr(cv2, "aruco"):
            raise RuntimeError("OpenCV build lacks cv2.aruco (install python3-opencv "
                               "or opencv-contrib-python)")
        aruco = cv2.aruco
        dictionary = aruco.getPredefinedDictionary(getattr(aruco, cfg.aruco_dictionary))
        if hasattr(aruco, "ArucoDetector"):
            detector = aruco.ArucoDetector(dictionary, aruco.DetectorParameters())
            self._detect = detector.detectMarkers
        else:  # OpenCV < 4.7
            params = aruco.DetectorParameters_create()
            self._detect = lambda g: aruco.detectMarkers(g, dictionary, parameters=params)
        self.valid_ids = set(cfg.valid_marker_ids)

    def detect_quads(self, gray):
        corners, ids, _ = self._detect(gray)
        if ids is None:
            return []
        return [(int(ident), quad.reshape(4, 2)) for quad, ident in zip(corners, ids.flatten())]

    def detect(self, gray):
        return [MarkerHit(ident, float(pts[:, 0].mean()), float(pts[:, 1].mean()),
                          tuple(map(tuple, pts.tolist())))
                for ident, pts in self.detect_quads(gray)]


def _inside(marker, bbox, margin):
    x, y, w, h = bbox
    return (x - margin <= marker.cx <= x + w + margin
            and y - margin <= marker.cy <= y + h + margin)


@dataclass
class VisionPipeline:
    cfg: VisionConfig
    detector: ForegroundDetector = None
    tracker: CentroidTracker = None
    markers: Optional[MarkerDetector] = None
    use_markers: bool = True
    demo_association: bool = False
    release_association: bool = False
    _tag_path: TagPath = field(default_factory=TagPath, init=False)
    _attached: tuple | None = field(default=None, init=False)
    _edge_source: tuple | None = field(default=None, init=False)
    _pair: tuple | None = field(default=None, init=False)
    _last_split: tuple | None = field(default=None, init=False)
    _gap_view: tuple | None = field(default=None, init=False)

    def __post_init__(self):
        self.detector = self.detector or ForegroundDetector(self.cfg)
        self.tracker = self.tracker or CentroidTracker(self.cfg)
        if self.use_markers and self.markers is None:
            self.markers = MarkerDetector(self.cfg)

    def _contained_tag(self, blobs, markers):
        """Require unique containment of the entire allowed tag."""
        import cv2
        if len(markers) != 1:
            return None, "multiple markers"
        marker = markers[0]
        if marker.marker_id not in self.markers.valid_ids:
            return None, "unlisted marker" if len(blobs) > 1 else ""
        rx, ry, rw, rh = self.cfg.roi
        # Contours are ROI-local. Bounding boxes of disjoint objects may overlap.
        import numpy as np
        center = (marker.cx - rx, marker.cy - ry)
        candidates = [b for b in blobs if b.contour is not None
                      and cv2.pointPolygonTest(b.contour, center, False) > 0]
        if len(candidates) != 1:
            return None, "marker location ambiguous"
        target = candidates[0]
        # A decoded corner may lie on a foreground pixel at the boundary.
        # Require the entire tag footprint, including all edges, inside the mask.
        if len(marker.corners) != 4 or any(
            cv2.pointPolygonTest(target.contour, (x - rx, y - ry), False) < 0
            for x, y in marker.corners
        ):
            return None, "marker outside contour"
        corners = np.rint(np.asarray(marker.corners) - (rx, ry)).astype(np.int32)
        if not cv2.isContourConvex(corners):
            return None, "marker outside contour"
        outside = np.zeros((rh, rw), np.uint8)
        cv2.fillConvexPoly(outside, corners, 1)
        cv2.fillPoly(outside, [target.contour], 0)
        if cv2.countNonZero(outside):
            return None, "marker outside contour"
        if target.area < self.cfg.min_evaluable_area or target.area >= rw * rh / 2:
            return None, "target size or edge"
        return target, ""

    def _split_target(self, blobs, marker, target, t, *, linked=False):
        """Associate a detached tag with a recent edge-connected silhouette.

        The attached observation establishes provenance only. It is never a
        positive hit. Expansion and track continuity are checked by ReleaseGate.
        """
        import cv2
        _, _, w, h = self.cfg.roi
        if len(blobs) != 2 or self._attached is None:
            return None
        at, old, attached_box = self._attached
        other = next(b for b in blobs if b is not target)
        # The residual contour must remain on a side touched before separation.
        rx, ry, rw, rh = self.cfg.roi
        def sides(box):
            x, y, width, height = box
            return (x <= rx, y <= ry, x + width >= rx + rw, y + height >= ry + rh)

        if (not any(a and b for a, b in zip(sides(attached_box), sides(other.bbox)))
                or not 0 < t - at <= .3 or old.marker_id != marker.marker_id
                or hypot(old.cx - marker.cx, old.cy - marker.cy) > self.cfg.max_track_jump_px
                or not 1 <= edge_count(other.bbox, self.cfg.roi) <= 2
                or other.area + target.area >= .5 * w * h
                or not self._marker_gap(target, other)):
            return None
        # A continuous tag can stay near the rim during a change in shape.
        # ReleaseGate withholds guidance until it is central again.
        area = self._canopy_tag_area(target, marker, limit=.45 if linked else .30)
        if area is not None:
            return area
        # A tilted tag at the rim can establish motion, never enable output.
        # Require a compact silhouette and proximity to the attached tag.
        if (hypot(old.cx - marker.cx, old.cy - marker.cy) <= .25 * min(target.bbox[2:])
                and target.area >= .85 * cv2.contourArea(cv2.convexHull(target.contour))):
            return self._canopy_tag_area(target, marker, limit=.45)
        return None

    @staticmethod
    def _canopy_tag_area(target, marker, limit=.30):
        import cv2
        # A flexible canopy can be concave. Require the complete tag within
        # its contour, a compact envelope and a bounded tag-to-centroid offset.
        _, _, bw, bh = target.bbox
        if (abs(marker.cx - target.cx) > limit * bw
                or abs(marker.cy - target.cy) > limit * bh
                or target.area < .6 * cv2.contourArea(cv2.convexHull(target.contour))):
            return None
        import numpy as np
        return cv2.contourArea(np.float32(marker.corners))

    @staticmethod
    def _near_track(old, new):
        return (hypot(old.cx - new.cx, old.cy - new.cy) <= .25 * min(old.bbox[2:])
                and .60 <= new.area / old.area <= 1.8)

    def _bridge(self, blobs, markers, t, prior):
        """One observation without a usable tag, for localization only."""
        if self._gap_view is not None or not blobs or len(markers) > 1:
            return None
        if prior is None:
            # The tag may disappear just as the hand starts to withdraw.
            if self._attached is None or markers or len(blobs) != 2:
                return None
            at, tag, _ = self._attached
            interior = [b for b in blobs if not self._touches_edge(b)]
            if (len(interior) == 1 and 0 < t - at <= .15
                    and _inside(tag, interior[0].bbox, 0)):
                return interior[0]
            return None
        last, tag, old = prior
        if not 0 < t - last <= .075:
            return None
        if markers:
            # A transient contour split can keep the position before release.
            # Do not take a marker hit or steer from this ambiguous frame.
            if len(blobs) != 3 or markers[0].marker_id != tag.marker_id:
                return None
            candidate, _ = self._contained_tag(blobs, markers)
            if (candidate is None or self._touches_edge(candidate)
                    or not self._near_track(old, candidate)
                    or hypot(tag.cx - markers[0].cx, tag.cy - markers[0].cy) > .20 * min(old.bbox[2:])):
                return None
            parts = [b for b in blobs if not self._touches_edge(b)]
            if len(parts) != 2 or not all(_inside(b, old.bbox, 0) for b in parts):
                return None
            return candidate
        if len(blobs) > 2:
            return None
        interior = [b for b in blobs if not self._touches_edge(b)]
        if len(interior) != 1 or not self._near_track(old, interior[0]):
            return None
        candidate = interior[0]
        if any(b is not candidate and (edge_count(b.bbox, self.cfg.roi) > 2
               or not self._marker_gap(candidate, b)) for b in blobs):
            return None
        return candidate

    def _follow_tag(self, blobs, markers, t, relink=False):
        """Reconfirm both the tag and its enclosing contour after separation."""
        prior, self._last_split = self._last_split, None
        gap, self._gap_view = self._gap_view, None
        if (not blobs or len(markers) != 1 or len(blobs) > 2
                or (self._attached and self._attached[1].marker_id != markers[0].marker_id)):
            self._attached = None
            return None, None
        marker = markers[0]
        candidate, _ = self._contained_tag(blobs, markers)
        if candidate is None:
            return None, None
        sides = edge_count(candidate.bbox, self.cfg.roi)
        if sides:
            self._attached = (t, marker, candidate.bbox) if sides <= 2 else None
            if self._attached and len(blobs) == 1:
                self._tag_path.attach(candidate.bbox)
            return None, None
        if gap and (not 0 < t - gap[0] <= .075 or not self._near_track(gap[1], candidate)):
            return None, None
        if prior:
            last, tag, old = prior
            if (not 0 < t - last <= (.15 if gap else .075)
                    or marker.marker_id != tag.marker_id
                    or not self._near_track(old, candidate)
                    or hypot(marker.cx - tag.cx, marker.cy - tag.cy)
                    > .25 * min(candidate.bbox[2:])):
                return None, None
        # Recovery never supplies a hit by itself: the current tag footprint,
        # silhouette and clearance must pass the ordinary detached checks.
        if relink and prior is None:
            _, origin, _ = self._tag_path.anchor
            relink = (candidate is self._tag_path.body and
                      hypot(marker.cx - origin.cx, marker.cy - origin.cy)
                      <= self.cfg.max_track_jump_px)
            if relink:
                self._attached = self._tag_path.anchor
        linked = prior is not None or relink
        if len(blobs) == 1 and linked:
            area = self._canopy_tag_area(candidate, marker, limit=.45)
        else:
            area = self._split_target(blobs, marker, candidate, t, linked=linked)
        if area is not None:
            self._last_split = (t, marker, candidate)
        return candidate, area

    def _separating_pair(self, blobs, t):
        """Follow only an interior component splitting off one edge silhouette.

        The first view seeds tracking only. Require the residual component to
        withdraw along the original edge normal before counting observations.
        Raw blobs stay in the frame so ReleaseGate cannot guide a pair.
        """
        source, pair = self._edge_source, self._pair
        self._edge_source = self._pair = None
        rx, ry, rw, rh = self.cfg.roi

        def margins(blob):
            x, y, w, h = blob.bbox
            return (x - rx, y - ry, rx + rw - x - w, ry + rh - y - h)

        if len(blobs) == 1:
            b = blobs[0]
            if edge_count(b.bbox, self.cfg.roi) == 1 and b.area < .5 * rw * rh:
                self._edge_source = (t, b)
            return None, False
        if len(blobs) != 2 or (source is None and pair is None):
            return None, False
        interior = [b for b in blobs if not self._touches_edge(b)]
        if len(interior) != 1:
            return None, False
        target = interior[0]
        edge = next(b for b in blobs if b is not target)
        if (not 1 <= edge_count(edge.bbox, self.cfg.roi) <= 2
                or target.area < self.cfg.min_evaluable_area
                or target.area + edge.area >= .5 * rw * rh):
            return None, False
        # Keep the original side even if the retreating arm reaches a corner.
        side = pair[3] if pair else next(
            i for i, v in enumerate(margins(source[1])) if v <= 0)
        if margins(edge)[side] != 0:
            return None, False
        depth = edge.bbox[2 + side % 2]
        gap = margins(target)[side] - depth
        if gap < 0 and pair is None:
            return None, False
        jitter = False
        if source is not None:
            last, parent = source
            start = t
            if (not all(_inside(b, parent.bbox, 0) for b in blobs)
                    or not .6 <= (edge.area + target.area) / parent.area <= 1.4):
                return None, False
        else:
            start, last, prev, _, prev_gap, prev_depth, pending = pair
            # Before any evidence, keep localization through one small bbox
            # reversal. Never credit that view or transfer a confirmed pair.
            jitter = (pending and gap <= prev_gap and gap >= -self.cfg.marker_bbox_margin_px
                      and prev_gap - gap <= self.cfg.marker_bbox_margin_px
                      and abs(depth - prev_depth) <= self.cfg.marker_bbox_margin_px
                      and self._near_track(prev, target))
            if gap == prev_gap <= 0 and depth < prev_depth:
                jitter = True  # Still blocked while the arm withdraws.
            if ((gap <= prev_gap and not jitter)
                    or hypot(target.cx - prev.cx, target.cy - prev.cy) > .35 * min(prev.bbox[2:])
                    or not .65 <= target.area / prev.area <= 1.6):
                return None, False
        if not 0 < t - last <= .075 or t - start > .35:
            return None, False
        self._pair = (start, t, target, side, gap, depth, pair is None)
        if pair is None or jitter or gap < 0:
            return target, False
        return target, depth < prev_depth and self._marker_gap(target, edge)

    def _marked_target(self, blobs, markers):
        import cv2
        target, reason = self._contained_tag(blobs, markers)
        if target is None:
            return None, reason
        marker = markers[0]
        if edge_count(target.bbox, self.cfg.roi) >= 2:
            return None, "target size or edge"
        # A marker on one lobe of a merged pair can still be fully inside.
        _, _, width, height = target.bbox
        if (abs(marker.cx - target.cx) > 0.20 * width
                or abs(marker.cy - target.cy) > 0.20 * height):
            return None, "off-center marker"
        # A strongly concave silhouette is not a clear association.
        if target.area < 0.85 * cv2.contourArea(cv2.convexHull(target.contour)):
            return None, "irregular contour"
        if len(blobs) == 1:
            return target, ""
        if self._touches_edge(target):
            return None, "target clipped"
        others = [b for b in blobs if b is not target]
        if sum(b.area for b in others) > target.area / 4:
            return None, "additional large foreground"
        if any(not self._marker_gap(target, b) for b in others):
            return None, "nearby foreground"
        return target, "isolated marker"

    def _marker_gap(self, target, other):
        """Check empty pixel clearance for small clutter near a verified tag."""
        if self._separated(target, other):
            return True
        if other.contour is None:
            return False
        import cv2
        import numpy as np
        _, _, w, h = self.cfg.roi
        mask = np.zeros((h, w), np.uint8)
        cv2.fillPoly(mask, [target.contour], 1)
        # Include one pixel for the occupied boundary, as in the bbox gap.
        radius = self.cfg.marker_bbox_margin_px + 1
        expanded = cv2.dilate(mask, np.ones((2 * radius + 1,) * 2, np.uint8))
        mask.fill(0)
        cv2.fillPoly(mask, [other.contour], 1)
        return not cv2.countNonZero(cv2.bitwise_and(expanded, mask))

    def _separated(self, target, other):
        x, y, w, h = target.bbox
        u, v, a, c = other.bbox
        gap = max(u - x - w, x - u - a, v - y - h, y - v - c)
        return gap > self.cfg.marker_bbox_margin_px

    def process(self, frame, t) -> Optional[FrameResult]:
        """Return None while learning the background, else a FrameResult."""
        if not self.detector.ready:
            self.detector.add_background(frame)
            return None
        import cv2
        gray = _gray(frame)
        blobs = self.detector.detect(gray)
        markers = self.markers.detect(gray) if self.markers else []
        raw_blobs = blobs
        note = ""
        blocked = False
        split_area = None
        provisional = None
        continuing = rim = False
        bridge = None
        if self.release_association and self.demo_association:
            self._tag_path.observe(markers, self.markers.valid_ids if self.markers else (), t)
            interior = [b for b in blobs if not self._touches_edge(b)]
            relink = self._tag_path.support(interior, len(blobs) - len(interior), self.cfg.roi)
            bridge = self._bridge(blobs, markers, t, self._last_split)
            provisional, separated = self._separating_pair(
                [] if markers or bridge is not None else blobs, t)
            if bridge is not None:
                self._gap_view = (t, bridge)
            else:
                candidate, split_area = self._follow_tag(blobs, markers, t, relink)
                if split_area is not None:
                    continuing = len(blobs) == 1
                    rim = self._canopy_tag_area(candidate, markers[0]) is None
        if split_area is not None:
            blobs, edge_ignored = [candidate], len(raw_blobs) - 1
            note = "rim tag" if rim else ("continuing tag" if continuing else "detached tag")
        elif bridge is not None:
            blobs, edge_ignored, blocked = [bridge], 0, True
            note = "tag gap"
        elif provisional is not None:
            blobs, edge_ignored = [provisional], int(separated)
            blocked = not separated
            note = "separating view" if separated else "separation pending"
        else:
            blobs, edge_ignored = self._drop_edge_intruders(blobs, markers)
        if split_area is None and bridge is None and self.demo_association and blobs and markers:
            target, note = self._marked_target(blobs, markers)
            if target is not None:
                blobs = [target]
            else:
                blocked = bool(note)
        sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        track_id, blob, vx, vy, stable = self.tracker.update(blobs, t)
        if blob is None:
            return FrameResult(t, Observation(None, 0), tuple(blobs), tuple(markers),
                               sharpness=sharpness, note="no object")
        inside = [m for m in markers if _inside(m, blob.bbox, self.cfg.marker_bbox_margin_px)]
        valid = any(m.marker_id in self.markers.valid_ids for m in inside) if self.markers else False
        rx, ry, rw, rh = self.cfg.roi
        bx, by, bw, bh = blob.bbox
        fully_visible = bx > rx and by > ry and bx + bw < rx + rw and by + bh < ry + rh
        edges_touched = edge_count(blob.bbox, self.cfg.roi)
        visible_enough = fully_visible or (
            self.cfg.one_edge_evaluable and edges_touched == 1
            and center_inside(blob, self.cfg.roi, self.cfg.one_edge_center_margin_px))
        evaluable = (self.markers is not None and visible_enough
                     and blob.area >= self.cfg.min_evaluable_area
                     and sharpness >= self.cfg.min_sharpness)
        # A marker inside a different blob means overlap with another object.
        foreign = any(not _inside(m, blob.bbox, self.cfg.marker_bbox_margin_px)
                      and any(_inside(m, b.bbox, 0) for b in blobs if b is not blob)
                      for m in markers)
        observation = Observation(
            track_id, len(blobs), blob.cx, blob.cy,
            marker_valid_now=valid,
            marker_roi_evaluable=evaluable or valid,
            association_ambiguous=blocked or len(blobs) > 1 or foreign,
            tracking_stable=stable,
            frame_filling=edges_touched >= 3 or blob.area >= 0.5 * rw * rh)
        if self.demo_association and not note and len(blobs) == 1 and edges_touched >= 2:
            note = "multiple edges"
        marker_id = inside[0].marker_id if inside else -1
        return FrameResult(t, observation, tuple(raw_blobs if self.demo_association else blobs),
                           tuple(markers), vx, vy,
                           marker_id, sharpness, note=note, edge_ignored=edge_ignored,
                           bbox=tuple(int(v) for v in blob.bbox), area=float(blob.area),
                           fully_visible=bool(fully_visible), evaluable_raw=bool(evaluable),
                           edges_touched=edges_touched, split_tag_area=split_area,
                           tag_gap=bridge is not None, rim_tag=rim,
                           tag_path_length=len(self._tag_path.samples))

    def _touches_edge(self, blob):
        rx, ry, rw, rh = self.cfg.roi
        bx, by, bw, bh = blob.bbox
        return bx <= rx or by <= ry or bx + bw >= rx + rw or by + bh >= ry + rh

    def _drop_edge_intruders(self, blobs, markers=()):
        """Ignore extra blobs touching the ROI edge (stick, hand, arm) while the
        blob that continues the track stays clear of the edge. Student decision
        2026-12-14 (session 1251); a second object is ambiguous again once it
        leaves the edge."""
        if len(blobs) < 2:
            return blobs, 0
        last = self.tracker.last
        main = blobs[0] if last is None else min(
            blobs, key=lambda b: hypot(b.cx - last.cx, b.cy - last.cy))
        if self._touches_edge(main):
            return blobs, 0
        def keep(blob):
            if blob is main or not self._touches_edge(blob):
                return True
            if not self.demo_association:
                return False
            # Never hide a competing tag, a nearby contour or a peer-sized object.
            return (blob.area >= main.area / 2 or not self._separated(main, blob)
                    or any(_inside(m, blob.bbox, self.cfg.marker_bbox_margin_px) for m in markers))

        kept = [b for b in blobs if keep(b)]
        return kept, len(blobs) - len(kept)
