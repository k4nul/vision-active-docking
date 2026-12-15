"""Conservative single-track decision prototype, with sticky fault and accept."""
from collections import deque
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class Mode(str, Enum):
    IDLE = "IDLE"
    VERIFY = "VERIFY_MARK"
    ACCEPT = "ACCEPT_GUIDE"
    REJECT = "REJECT_GUIDE"
    SAFE_ACCEPT = "SAFE_ACCEPT"
    FAIL_SAFE = "FAIL_SAFE"


@dataclass(frozen=True)
class Observation:
    track_id: Optional[int]
    object_count: int
    x: Optional[float] = None
    y: Optional[float] = None
    marker_valid_now: bool = False
    marker_roi_evaluable: bool = False
    association_ambiguous: bool = False
    tracking_stable: bool = True
    frame_filling: bool = False  # blob touches >=3 ROI sides or covers >=50% (session 2026-12-14-2220)


@dataclass(frozen=True)
class Decision:
    mode: Mode
    target: str   # ACCEPT / REJECT / NONE
    permit_fans: bool
    reason: str


class DecisionEngine:
    def __init__(self, hits_required=3, history_size=5,
                 negative_frames=8, verify_seconds=0.35,
                 missing_grace_seconds=0.5, ambiguity_clear_frames=20,
                 block_reject_for_start_objects=False, keep_negative_evidence=False,
                 reject_block_frame_filling=False):
        if not 1 <= hits_required <= history_size:
            raise ValueError("Invalid marker hit window")
        if ambiguity_clear_frames < 1:
            raise ValueError("ambiguity_clear_frames must be at least 1")
        self.ambiguity_clear_frames = ambiguity_clear_frames
        # Objects already in view at the first observation (i.e. while the
        # background was learned) are never rejected: their marker may not be
        # readable yet (session 1425 run 143745). Kept across reset().
        # Session 2026-12-14-1844.
        self.block_reject_for_start_objects = block_reject_for_start_objects
        # Session 2026-12-14-2220: a hand seen now and then must not restart
        # the negative evidence of the same track; a frame-filling blob
        # (camera covered, scene change) never drives REJECT.
        self.keep_negative_evidence = keep_negative_evidence
        self.reject_block_frame_filling = reject_block_frame_filling
        self.observed = False
        self.start_ids = set()
        self.hits_required = hits_required
        self.history_size = history_size
        self.negative_frames = negative_frames
        self.verify_seconds = verify_seconds
        self.missing_grace_seconds = missing_grace_seconds
        self.reset()

    def reset(self):
        """Explicit operator reset or confirmed end of trial."""
        self.track_id = None
        self.history = deque(maxlen=self.history_size)
        self.first_seen = None
        self.last_seen = None
        self.evaluable_count = 0
        self.any_valid = False
        self.accepted = False
        self.ambiguity = False
        self.clean_frames = 0
        self.candidate_id = None
        self.fault = False

    def _new_track(self, ident, now):
        self.track_id = ident
        self.first_seen = now
        self.last_seen = now
        self.evaluable_count = 0
        self.history.clear()
        self.any_valid = False
        self.accepted = False

    def _mark_ambiguous(self):
        self.ambiguity = True
        self.clean_frames = 0

    def _clean_frame_clears(self, now, same_track=False):
        """Count one clean single-object frame. After ambiguity_clear_frames in a
        row the ambiguity is cleared and REJECT evidence restarts from now.
        Marker evidence seen before (any_valid, accepted) is kept, so an object
        that ever showed a valid marker still never reaches REJECT. Student
        decision 2026-12-14 (session 1408)."""
        self.clean_frames += 1
        if self.clean_frames < self.ambiguity_clear_frames:
            return False
        self.ambiguity = False
        self.clean_frames = 0
        self.candidate_id = None
        if not (self.keep_negative_evidence and same_track):
            self.first_seen = now
            self.evaluable_count = 0
        return True

    def update(self, obs: Observation, now: float, healthy=True) -> Decision:
        if not healthy:
            self.fault = True
        if self.fault:
            return Decision(Mode.FAIL_SAFE, "NONE", False, "Fault latched; operator reset required")
        if not self.observed:
            self.observed = True
            if obs.object_count > 0 and obs.track_id is not None:
                self.start_ids.add(obs.track_id)
        if obs.object_count <= 0:
            if self.last_seen is not None and now - self.last_seen <= self.missing_grace_seconds:
                return Decision(Mode.SAFE_ACCEPT, "NONE", False, "Temporary object loss")
            self.reset()
            return Decision(Mode.IDLE, "NONE", False, "Trial ended; landing outcome unconfirmed")
        if obs.association_ambiguous or obs.object_count > 1:
            self._mark_ambiguous()
            return Decision(Mode.SAFE_ACCEPT, "NONE", False, "Overlapping or multiple objects")
        if obs.track_id is None or obs.x is None or obs.y is None:
            return Decision(Mode.SAFE_ACCEPT, "NONE", False, "Missing object coordinates")
        if self.track_id is None:
            self._new_track(obs.track_id, now)
        elif obs.track_id != self.track_id:
            # A new ID after loss/overlap may be an accepted object. Never reject
            # until it has stayed a single clean track long enough (below).
            if obs.track_id != self.candidate_id:
                self._mark_ambiguous()
                self.candidate_id = obs.track_id
            if not self._clean_frame_clears(now):
                return Decision(Mode.SAFE_ACCEPT, "NONE", False, "Track identity changed")
            self.track_id = obs.track_id
            # The new ID may be a different object (ghost, stick, static edge
            # blob), so it must show its own marker hits before fans run.
            # any_valid is kept: an ID change never opens the REJECT path.
            # Session 2026-12-14-1817.
            self.accepted = False
            self.history.clear()
        elif self.ambiguity and not self.accepted:
            self._clean_frame_clears(now, same_track=True)
        self.last_seen = now
        self.history.append(bool(obs.marker_valid_now))
        self.any_valid |= bool(obs.marker_valid_now)
        if sum(self.history) >= self.hits_required:
            self.accepted = True
        if self.ambiguity:
            # Positive marker evidence may still latch ACCEPT after an overlap,
            # but an ambiguous track never reaches the REJECT path.
            if not self.accepted:
                return Decision(Mode.SAFE_ACCEPT, "NONE", False, "Identity continuity uncertain")
            self.ambiguity = False
        if not obs.tracking_stable:
            return Decision(Mode.SAFE_ACCEPT, "NONE", False, "Track unstable")
        if self.accepted:
            return Decision(Mode.ACCEPT, "ACCEPT", True, "Positive marker latch")
        if self.reject_block_frame_filling and obs.frame_filling:
            return Decision(Mode.SAFE_ACCEPT, "NONE", False, "Frame-filling object; reject held")
        if obs.marker_roi_evaluable:
            self.evaluable_count += 1
        if self.first_seen is None or now - self.first_seen < self.verify_seconds:
            return Decision(Mode.VERIFY, "NONE", False, "Marker verification ongoing")
        if self.any_valid:
            return Decision(Mode.SAFE_ACCEPT, "NONE", False, "Partial positive marker evidence")
        if self.evaluable_count >= self.negative_frames:
            if self.block_reject_for_start_objects and self.track_id in self.start_ids:
                return Decision(Mode.SAFE_ACCEPT, "NONE", False, "Present at start; reject blocked")
            return Decision(Mode.REJECT, "REJECT", True, "Repeated negative views; residual risk")
        return Decision(Mode.SAFE_ACCEPT, "NONE", False, "Insufficient negative evidence")
