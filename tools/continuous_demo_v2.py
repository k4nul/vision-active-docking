"""Supervised four-fan demonstration, V2. No camera frames are retained.

V2 (session 2026-12-15-1607-direct-v2-drop-end) differs from continuous_demo
in direct mode only: once a decision has been shown, a landing object ends the
decision. Landing = the largest region at least doubles within LAND_WINDOW_S and
reaches a quarter of the view (today's drops: about 4,000-13,000 px held, then
20,000-65,000 px within 0.2-0.4 s). Three-sided regions alone are not used:
full-width strips at the top or bottom appear while the object is still held.
Fans go OFF and the view must be cleared before the next object.

With --release, per-frame contour and marker geometry (no images) is written to
.workflow-local/live-geometry-*.jsonl so a live drop can be replayed offline.
"""
import argparse
from contextlib import ExitStack
from dataclasses import replace
from datetime import datetime
from collections import deque
import fcntl
import json
import logging
from logging.handlers import RotatingFileHandler
import math
import sys
import time
import traceback

from core import hw_config
from core.camera import open_source
from core.decision import Mode
from core.vision import VisionPipeline, edge_count
from core.release import ReleaseGate
from core.held import HELD_OUTPUT_LIMIT_S, REJECT_FRAMES, REJECT_SECONDS, HeldJudge
from core.control import compute_fans
from tools._hw import ROOT, build_actuator, confirm_live, raise_on_sigterm
from tools.live_dock import make_controller

CONFIG = ROOT / "config/hardware-rpi-pca9685-4fan.yaml"
GEOMETRY_LIMIT_BYTES = 12_000_000  # about five minutes at 20 Hz
GUIDE_WINDOW = 2.0  # seconds from first guide decision, never extended by a track change
# Keep the last held command while the view breaks up at the moment of release
# (student decision 2026-12-15, session 2026-12-15-1324-release-output-hold).
RELEASE_HOLD_S = 0.6
LAND_WINDOW_S = 0.5


class Demo:
    def __init__(self, cfg, release=False, held=True, marked_only=False, direct=False):
        self.direct = direct and release and held and not marked_only
        self.marked_only = marked_only
        self.gate = ReleaseGate(cfg) if release else None
        self.held = HeldJudge(cfg) if release and held else None
        self.held_on = False
        self.release_hold_on = False
        self.hold_fans = None       # command of the last held output frame
        self.hold_since = None      # start of the current release hold
        self.hold_used = False      # one hold per return to a held view
        self.control = make_controller(cfg)
        self.off = self.control.off
        self.state = "CLEAR"
        self.empty_since = self.guide_since = self.previous = None
        self.number = 0
        self.active = False
        self.last_guide = None

        self.valid_ids = set(cfg.vision.valid_marker_ids)
        self.window = deque(maxlen=cfg.vision.marker_history)
        self.identity = None
        self.saw_marker = False
        self.direct_tag = None      # last valid marker of the current object (direct mode)
        self.dropped = None         # decision shown before the object landed (V2)
        self.areas = deque()        # (stamp, largest region area) within LAND_WINDOW_S
        self.reason = ""

    # Notes of a view in which the pipeline follows one object leaving the arm.
    SPLIT_NOTES = ("separation pending", "separating view", "detached tag",
                   "continuing tag", "rim tag")

    def update_frame(self, result, stamp, now):
        if any(m.marker_id in self.valid_ids for m in result.markers):
            self.saw_marker = True
        if self.direct and result.markers:
            self.saw_marker = True
        duty = self._update_frame(result, stamp, now)
        if self.direct:
            return self._direct_output(result, stamp, duty)
        if (self.marked_only and self.held and self.active
                and self.state == "WAIT" and self.gate.phase == "WAIT" and self.gate.released_at is None
                and not self.output_expired(stamp)):
            tag = self.held.isolated_tag(result)
            if tag is not None:
                # This path never latches or carries a command through marker loss.
                self.hold_fans = None
                self.release_hold_on = False
                return self._guide_current("ACCEPT", (tag.cx, tag.cy), stamp)
        return self._held_output(result, stamp, duty)

    def _direct_output(self, result, stamp, duty):
        """Classify the current target, never carry a command over an ambiguous view."""
        self.held_on = False
        if not self.active:
            self.direct_tag = self.dropped = None
            self.areas.clear()
        if not self.active or self.state == "FAULT":
            return self.off
        tags, blobs = result.markers, result.blobs
        obs = result.observation
        if self.dropped is not None:
            self.state = "DROPPED"
            return self.off
        if self.landed(result, stamp):
            if self.last_guide in ("ACCEPT", "REJECT"):
                self.dropped = self.last_guide
                self.state = "DROPPED"
            return self.off
        if self.gate.released_at is not None:
            if (len(blobs) != 1 or len(tags) > 1 or obs.frame_filling
                    or obs.association_ambiguous or (self.state == "REJECT" and self.saw_marker)):
                return self.off
            return duty
        # Student decision 2026-12-15: before release, a visible marker means ACCEPT,
        # no marker means REJECT, decided on every frame. No wait, no time limit.
        # Once a valid marker was seen for this object it stays ACCEPT until the view
        # is empty, so a missed detection never flips it to REJECT.
        if not blobs:
            return self.off
        valid = [m for m in tags if m.marker_id in self.valid_ids]
        if valid:
            self.direct_tag = (valid[0].cx, valid[0].cy)
            return self._guide_current("ACCEPT", self.direct_tag, stamp)
        if self.direct_tag is not None:
            tx, ty = self.direct_tag
            body = min(blobs, key=lambda b: (b.cx - tx) ** 2 + (b.cy - ty) ** 2)
            return self._guide_current("ACCEPT", (body.cx, body.cy), stamp)
        held = self.held
        body = max(blobs, key=lambda b: b.area)
        point = (held._tip(body) if edge_count(body.bbox, held.roi) == 1 else None)
        if point is None:
            point = body.cx, body.cy
        return self._guide_current("REJECT", point, stamp)

    def landed(self, result, stamp):
        """The object fell toward the camera: the largest region at least doubled
        within LAND_WINDOW_S and now covers a quarter of the view."""
        _, _, width, height = self.held.roi
        area = max((b.area for b in result.blobs), default=0.)
        while self.areas and stamp - self.areas[0][0] > LAND_WINDOW_S:
            self.areas.popleft()
        before = [a for _, a in self.areas if a >= self.held.min_area]
        self.areas.append((stamp, area))
        return area >= width * height / 4 and bool(before) and area >= 2 * min(before)

    def _guide_current(self, decision, point, stamp):
        held = self.held
        try:
            fans = self.control.guidance(decision, *point)[0].fans
        except (ValueError, TypeError):
            return self.off
        if held.output_since is None:
            held.output_since = stamp
        self.held_on = True
        self.state = self.last_guide = decision
        return fans

    def _held_output(self, result, stamp, duty):
        """Guide from a decision taken while the object was still held.

        Never extends output past a lost track: each frame must still show one
        held body, the same object separating from the arm, or a drop that the
        release gate is following.
        """
        was_on = self.held_on or self.release_hold_on
        self.held_on = self.release_hold_on = False
        if not self.held or self.state == "FAULT":
            return duty
        if not self.active:
            return self._release_hold(result, stamp, duty, None, was_on)
        decision = self.held.observe(result, stamp, self.saw_marker or self.marked_only)
        if self.held.held:
            self.hold_since, self.hold_used = None, False
        if decision is None:
            self.hold_fans = None
            return duty
        obs = result.observation
        single = (obs.object_count == 1 and not obs.frame_filling
                  and obs.x is not None and obs.y is not None)
        point = None
        if self.gate.released_at is None:
            if self.output_expired(stamp):
                return duty
            if self.held.held:
                point = self.held.point
            elif (single and result.note in self.SPLIT_NOTES
                  and self.held.last_held_at is not None
                  and stamp - self.held.last_held_at <= .4):
                point = (obs.x, obs.y)
            else:
                point = self.held.follow(result, stamp)
        elif (self.gate.phase in ("RELEASE", "TRACK") and single
              and stamp - self.gate.released_at < GUIDE_WINDOW):
            point = (obs.x, obs.y)
            if decision == "ACCEPT" and len(result.markers) == 1:
                point = (result.markers[0].cx, result.markers[0].cy)
        if point is None:
            return self._release_hold(result, stamp, duty, decision, was_on)
        raw = point
        if self.gate.released_at is None:
            point = self.held.smooth(stamp, point)
        try:
            fans = self.control.guidance(decision, *point)[0].fans
        except (ValueError, TypeError):
            return duty
        if self.held.output_since is None:
            self.held.output_since = stamp
        self.held.guided(stamp, raw)
        self.held_on = True
        self.hold_since = None
        self.hold_fans = (decision, self.held.marker_id, fans)
        self.state = self.last_guide = decision
        return fans

    def _release_hold(self, result, stamp, duty, decision, was_on):
        """Keep the last held command for at most RELEASE_HOLD_S while the view
        breaks up as the object leaves the hand (three or more sides, a filled
        frame, or several regions). Once per return to a held view; an empty
        view, a conflicting marker or the time limit end it at once."""
        if self.hold_fans is None or self.state == "FAULT":
            return duty
        held_decision, marker_id, fans = self.hold_fans
        if self.hold_since is None:
            if not was_on or self.hold_used:
                return duty
            self.hold_since, self.hold_used = stamp, True
        blobs = result.blobs
        roi = self.held.roi
        broken = (result.observation.frame_filling or len(blobs) >= 2
                  or any(edge_count(b.bbox, roi) >= 3 for b in blobs))
        valid = [m for m in result.markers if m.marker_id in self.valid_ids]
        conflict = (len(result.markers) > 1
                    or (held_decision == "REJECT" and valid)
                    or (held_decision == "ACCEPT" and valid
                        and valid[0].marker_id != marker_id))
        if (not blobs or not broken or conflict
                or decision not in (None, held_decision)
                or stamp - self.hold_since > RELEASE_HOLD_S + 1e-6
                or self.output_expired(stamp)):
            self.hold_fans = None
            return duty
        self.release_hold_on = True
        return fans

    def output_expired(self, stamp):
        since = self.held.output_since
        return since is not None and stamp - since >= HELD_OUTPUT_LIMIT_S

    def _update_frame(self, result, stamp, now):
        obs = result.observation
        if self.gate and (self.active or self.state == "READY"):
            if not self.gate.observe(result, stamp, allow_pause=(
                    self.guide_since is None and not self.saw_marker)):
                if self.gate.gap_at is not None:
                    self.window.append(False)
                    return self.update(obs, stamp, now, check_identity=True, collect=False)
                # Never transfer pre-separation negative evidence across a merge.
                # saw_marker remains sticky until a confirmed empty scene.
                if self.gate.phase == "WAIT" and not self.control.engine.fault:
                    self.control.engine.reset()
                self.window.clear()
                self.identity = None
                return self.update(obs, stamp, now, check_identity=True, collect=False)
        hit = (obs.marker_valid_now and not obs.association_ambiguous
               and not obs.frame_filling and obs.object_count == 1)
        if hit:
            identity = (obs.track_id, result.marker_id)
            if identity != self.identity:
                self.window.clear()
                self.identity = identity
        self.window.append(hit)
        return self.update(obs, stamp, now, check_identity=True)

    def update(self, obs, stamp, now, check_identity=False, collect=True):
        self.reason = ""
        if (not math.isfinite(now) or not math.isfinite(stamp)
                or not -0.05 <= now - stamp <= self.control.frame_stale_s
                or (self.previous is not None and
                    not 0 < stamp - self.previous <= self.control.frame_stale_s)):
            self.state = "FAULT"
        self.previous = stamp
        if self.state == "FAULT":
            return self.off
        if not obs.object_count:
            if self.empty_since is None:
                self.empty_since = stamp
            if stamp - self.empty_since > self.control.engine.missing_grace_seconds:
                if self.state != "READY":
                    if self.gate:
                        self.gate.reset()
                        if self.held:
                            self.held.reset()
                    self.control.reset()
                    self.control.engine.update(obs, now)  # First observation is confirmed empty.
                    self.window.clear()
                    self.identity = None
                    self.saw_marker = False
                    self.active = False
                    self.guide_since = self.last_guide = None
                self.state = "READY"
            elif self.active:
                self.state = "CLEAR"
            return self.off
        self.empty_since = None
        if not self.active:
            if self.state != "READY":
                return self.off
            self.active = True
            self.number += 1
        if self.gate and (not collect or not check_identity):
            self.state = self.gate.phase
            return self.off
        step = self.control.step(obs, stamp, now)
        mode = step.decision.mode
        self.reason = step.decision.reason
        if mode == Mode.FAIL_SAFE:
            self.state = "FAULT"
        elif self.gate and self.gate.phase == "WAIT":
            self.state = "WAIT"
        elif self.guide_since is not None and now - self.guide_since >= GUIDE_WINDOW:
            self.state = "REMOVE"
        elif obs.frame_filling or obs.association_ambiguous or obs.object_count != 1:
            self.state = "HOLD"
        elif (self.gate and mode == Mode.REJECT and
              (self.gate.clean_since is None or
               stamp - self.gate.clean_since < self.control.engine.verify_seconds)):
            # Processing jitter must not shorten the observed verification interval.
            self.state, self.reason = "VERIFY", "capture interval"
        elif self.marked_only and mode == Mode.REJECT:
            self.state, self.reason = "HOLD", "marked only"
        elif check_identity and mode == Mode.REJECT and self.saw_marker:
            self.state, self.reason = "HOLD", "valid marker seen"
        elif check_identity and mode == Mode.ACCEPT and (
                sum(self.window) < self.control.engine.hits_required
                or self.identity is None or obs.track_id != self.identity[0]
                or not obs.marker_valid_now):
            self.state, self.reason = "HOLD", "reconfirm marker"
        elif mode in (Mode.ACCEPT, Mode.REJECT):
            if self.guide_since is None:
                self.guide_since = now
            self.state = self.last_guide = mode.name
            return step.fans
        else:
            self.state = "VERIFY" if mode == Mode.VERIFY else "HOLD"
        return self.off


MESSAGES = {
    "WAIT": "낙하 대기 · 팬 OFF",
    "CLEAR": "시야를 비우세요", "READY": "다음 물체를 보여 주세요",
    "VERIFY": "마커 확인 중", "HOLD": "판정 보류 · 팬 OFF",
    "ACCEPT": "중앙 유도", "REJECT": "외곽 유도",
    "REMOVE": "출력 시간 종료 · 물체를 치우세요", "FAULT": "이상 감지 · 중단",
    "DROPPED": "낙하 감지 · 팬 OFF · 물체를 치우세요",
}


REASONS = {
    "capture interval": "촬영 시각 기준 확인 시간 대기",
    "separating view": "분리 물체 사전 평가 · 팬 OFF",
    "separation pending": "분리 거리 확인 중",
    "tag gap": "마커 재확인 대기 · 팬 OFF",
    "rim tag": "마커 위치 확인 중 · 팬 OFF",
    "continuing tag": "동일 마커 추적 중",
    "detached tag": "분리된 마커 물체 추적",
    "multiple edges": "화면 두 면 이상에 걸림 · 물체만 중앙에 놓으세요",
    "off-center marker": "마커와 물체 중심 불일치",
    "multiple markers": "복수 마커", "marker location ambiguous": "마커 위치 불명확",
    "marker outside contour": "마커 경계 불일치", "target size or edge": "크기·가장자리",
    "irregular contour": "윤곽 겹침 의심", "additional large foreground": "다른 큰 영역 · 손과 지지대를 시야 밖으로",
    "nearby foreground": "인접 영역", "isolated marker": "분리된 작은 영역 제외",
    "target clipped": "목표 잘림", "unlisted marker": "미허용 ID와 복수 영역",
    "valid marker seen": "허용 마커 관측 이력", "reconfirm marker": "동일 마커 재확인",
    "Overlapping or multiple objects": "복수 영역", "Track identity changed": "추적 변경",
    "Identity continuity uncertain": "추적 확인 중", "Track unstable": "추적 불안정",
    "Partial positive marker evidence": "허용 마커 횟수 부족",
    "Insufficient negative evidence": "마커 평가 횟수 부족",
}


class GeometryLog:
    """Rows of [t, blobs, markers] in the format of the release preview capture."""
    def __init__(self, stream, limit=GEOMETRY_LIMIT_BYTES):
        self.stream, self.limit = stream, limit
        self.start = None
        self.full = False

    def write(self, stamp, result):
        if self.full:
            return
        if self.start is None:
            self.start = stamp
        blobs = [[b.cx, b.cy, b.area, list(b.bbox),
                  [] if b.contour is None else b.contour.reshape(-1, 2).tolist()]
                 for b in result.blobs]
        tags = [[m.marker_id, m.cx, m.cy, [list(c) for c in m.corners]] for m in result.markers]
        line = json.dumps([round(stamp - self.start, 5), blobs, tags],
                          separators=(",", ":"), default=float) + "\n"
        if self.stream.tell() + len(line) > self.limit:
            self.full = True
            print("좌표 기록 용량 도달 · 이후 좌표는 저장하지 않음", flush=True)
            return
        self.stream.write(line)
        self.stream.flush()


WARMUP_TIMEOUT_S = 5.0
WARMUP_GOOD_FRAMES = 3


def _timing(start, stamp, processed, now, previous):
    gap = "-" if previous is None else f"{(stamp - previous)*1000:.1f}"
    return (f"수신={(stamp-start)*1000:.1f}ms 영상={(processed-stamp)*1000:.1f}ms "
            f"좌표={(now-processed)*1000:.1f}ms 경과={(now-stamp)*1000:.1f}ms "
            f"프레임간격(ms)={gap}")


def _warmup(cfg, source, release, report):
    # Discard all warmup state, including the temporary one-frame background.
    report("영상 처리 준비 중 · 팬 OFF · 시야를 비워 두세요", flush=True)
    deadline = None  # started at the first frame: camera start-up (~4.6 s) is not counted
    pipeline = VisionPipeline(replace(cfg.vision, background_frames=1),
                              demo_association=True, release_association=release)
    limit = cfg.camera.frame_stale_s
    previous = sensor = None
    good = 0
    while True:
        start = time.monotonic()
        frame, stamp, meta = source.read()
        result = pipeline.process(frame, stamp)
        now = time.monotonic()
        current = meta.get("sensor_ts_ns")
        timing = _timing(start, stamp, now, now, previous)
        sensor_ok = (current is None or sensor is None or 0 < current - sensor <= limit * 1e9)
        if deadline is None:
            deadline = stamp + WARMUP_TIMEOUT_S
        if (result is not None and previous is not None and 0 < stamp - previous <= limit
                and 0 <= now - stamp <= limit and sensor_ok):
            good += 1
        else:
            good = 0
            if result is not None:
                report(f"영상 준비 대기 · {timing} 센서정상={sensor_ok}", flush=True)
        if good >= WARMUP_GOOD_FRAMES:
            report(f"영상 준비 완료 · 연속 {good}프레임 · {timing}", flush=True)
            return
        if now >= deadline:
            raise RuntimeError(f"영상 준비 시간 초과 · 팬 OFF · {timing} 센서정상={sensor_ok}")
        previous, sensor = stamp, current


def wait_hint(demo, result, stamp):
    held = demo.held
    if result.observation.frame_filling:
        return "화면 덮임 · 물체를 잡은 채 카메라에서 멀리"
    if len(result.markers) > 1:
        return "마커 여러 개 · 하나만 보여 주세요"
    if not result.blobs:
        return "물체를 한쪽 가장자리에서 넣으세요"
    if held.decision:
        return "판정 완료 · 윤곽을 다시 확인 중"
    if held.last is None:
        if len(result.blobs) > 1:
            return "윤곽 분리 · 물체를 잡은 채 마커 면을 렌즈 쪽으로"
        blob = result.blobs[0]
        if blob.area < held.min_area:
            return "윤곽이 작아요 · 물체를 더 보여 주세요"
        if edge_count(blob.bbox, held.roi) > 1:
            return "모서리에서 벗어나 한쪽 변으로 이동"
        return "팔이 화면 한쪽 변에 이어지도록 이동"
    if not held.held:
        return "작은 윤곽 분리 · 손과 물체를 겹쳐 주세요"
    if result.markers and result.markers[0].marker_id not in held.valid_ids:
        return "허용 목록에 없는 ID · 마커 확인"
    if demo.saw_marker or demo.marked_only:
        if not result.markers:
            return "마커가 안 보여요 · 렌즈 쪽으로 돌려 주세요"
        if not held.window or not held.window[-1]:
            return "마커와 윤곽 불일치 · 물체 중앙에 마커를 보여 주세요"
        return f"마커 확인 {sum(held.window)}/{held.hits_required} · 그대로 유지"
    elapsed = stamp - held.empty_since if held.empty_since is not None else 0.
    return (f"마커 미검출 · 무마커 확인 {held.empty_frames}/{REJECT_FRAMES}장 "
            f"{elapsed:.1f}/{REJECT_SECONDS:.1f}초 · 마커가 있다면 즉시 빼세요")


def run(cfg, source, actuator=None, report=print, *, release=False, geometry=None, marked_only=False, direct=False):
    if actuator is not None:
        _warmup(cfg, source, release, report)
    pipeline = VisionPipeline(cfg.vision, demo_association=True, release_association=release)
    demo = Demo(cfg, release=release, marked_only=marked_only, direct=direct)
    previous = None
    last_print = 0.0
    last_guide = None
    peak = max_hits = max_views = 0
    released = False
    armed = False
    sensor = None
    print("빈 배경 학습 중 · READY 이후 물체를 하나씩 보여 주세요 · Ctrl+C 종료", flush=True)
    while True:
        start = time.monotonic()
        frame, stamp, meta = source.read()
        result = pipeline.process(frame, stamp)
        if result is None:
            continue
        processed = time.monotonic()
        if geometry is not None:
            geometry.write(stamp, result)
        now = time.monotonic()
        current = meta.get("sensor_ts_ns")
        if current is not None and sensor is not None:
            if not 0 < current - sensor <= cfg.camera.frame_stale_s * 1e9:
                raise RuntimeError(f"카메라 센서 시각 이상 · 간격={(current-sensor)/1e6:.1f}ms · "
                                   + _timing(start, stamp, processed, now, demo.previous))
        sensor = current
        previous_stamp = demo.previous
        prior_state = demo.state
        duty = demo.update_frame(result, stamp, now)
        if demo.state == "FAULT":
            timing = _timing(start, stamp, processed, now, previous_stamp)
            reason = demo.reason or "프레임 시각 이상"
            raise RuntimeError(f"프레임 지연 또는 제어 오류 · {reason} · {timing}")
        if marked_only and demo.state != "ACCEPT":
            duty = demo.off
        if actuator:
            if not armed and demo.state == "READY":
                actuator.enable()
                armed = True
            applied = actuator.command(duty)
            if applied != duty or (armed and not actuator.status()["armed"]):
                raise RuntimeError("팬 출력 불일치 또는 watchdog 중단")
        label = "출력" if actuator else "예상 출력"
        if demo.state == "READY" and prior_state != "READY" and demo.number:
            summary = ""
            if release:
                summary = (f" · 낙하 {'확인' if released else '미확정'}"
                           f" · 최대 마커 {max_hits}장 · 최대 평가 {max_views}장")
            report(f"#{demo.number} 종료 · 마지막 유도 {last_guide or '없음 (판정 보류)'} "
                   f"· 최대 {label} {peak}%{summary}", flush=True)
            peak = max_hits = max_views = 0
            released = False
        if release and demo.active:
            released |= demo.gate.released_at is not None
            max_hits = max(max_hits, sum(demo.window))
            max_views = max(max_views, demo.control.engine.evaluable_count)
        last_guide = demo.last_guide
        peak = max(peak, *duty.values())
        obs = result.observation
        detail = REASONS.get(result.note, REASONS.get(demo.reason, ""))
        if obs.frame_filling:
            detail = "화면 덮임"
        if demo.last_guide == demo.state and not any(duty.values()):
            detail = "목표 근처 또는 출력 제한"
        ids = tuple(m.marker_id for m in result.markers)
        phase = demo.gate.phase if release and demo.active else ""
        if demo.held_on and demo.gate.released_at is None:
            phase = "HELD"
        if phase == "REMOVE" and demo.state == "REMOVE":
            detail = ("화면 덮임 · 물체를 치우고 READY를 기다리세요" if obs.frame_filling
                      else "추적 종료 · 시야를 비우세요")
        if phase == "HOLD" and demo.gate.recovery_area is not None:
            detail = "윤곽 면적 재확인 · 평가 제외"
        if phase == "HELD":
            detail = ("손에 든 상태 판정 · 이제 놓으세요" if any(duty.values())
                      else "목표 근처 또는 출력 제한 · 팬 OFF")
        elif (release and demo.held and demo.active and demo.held.decision
              and demo.gate.released_at is None and demo.output_expired(stamp)):
            detail = "들고 있는 시간 초과 · 팬 OFF · 놓으면 다시 유도"
        if demo.state == "DROPPED":
            phase, detail = "DROP", f"마지막 판정 {demo.dropped}"
        if demo.release_hold_on and any(duty.values()):
            phase = "KEEP"
            detail = "직전 출력 유지 중"
        elif phase == "WAIT" and demo.state == "WAIT" and demo.held and not demo.held.decision:
            detail = demo.reason if demo.direct else wait_hint(demo, result, stamp)
            if demo.direct and len(ids) == 1 and ids[0] in demo.valid_ids:
                detail = "마커 인식 · " + detail
        if phase == "WAIT" and not detail:
            detail = "가장자리 진입 대기" if demo.gate.edge_at is None else "분리와 크기 증가 확인 중"
        key = (phase, demo.state, demo.number, any(duty.values()), detail, ids, peak)
        # Throttle changing countdown text only. Decisions and output changes print immediately.
        waiting = phase == "WAIT" and demo.state == "WAIT" and not any(duty.values())
        updating = waiting and previous and previous[:4] == key[:4]
        if (previous != key and (not updating or now - last_print >= .2)) or (demo.active and now - last_print >= 1):
            engine = demo.control.engine
            prefix = f"[{phase}] " if phase else ""
            if release and result.tag_path_length:
                detail += f" · 마커 이력 {result.tag_path_length}장"
            message = "팬 OFF" if release and demo.state == "REMOVE" else MESSAGES[demo.state]
            if phase == "KEEP":
                message = "팬 출력 유지"
            if waiting:
                status = "WAIT"
                report(f"[{status}] #{demo.number} {status} · 팬 OFF · {detail} | "
                       f"영역={len(result.blobs)} ID={ids or '-'}", flush=True)
                last_print, previous = now, key
                continue
            report(f"{prefix}#{demo.number} {demo.state:<7} {message} {detail} | "
                   f"영역={len(result.blobs)} 가장자리 제외={result.edge_ignored} 추적={obs.track_id} ID={ids or '-'} "
                   f"허용={sum(demo.window)}/{engine.hits_required} 평가={engine.evaluable_count}/{engine.negative_frames} "
                   f"{label} N/S/E/W={duty.values()} 최대={peak}%", flush=True)
            last_print, previous = now, key


def shutdown(actuator):
    try:
        actuator.close()
        if any(actuator.read_outputs().values()):
            raise RuntimeError("출력 0 확인 실패")
    except Exception as exc:
        raise RuntimeError("팬 OFF 확인 실패 · 즉시 팬 전원을 차단하세요") from exc


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", action="store_true", help="낙하 감지 후에만 유도")
    parser.add_argument("--enable-output", action="store_true")
    parser.add_argument("--marked-only", action="store_true", help="마커 ACCEPT만 허용하고 외곽 유도 차단")
    parser.add_argument("--direct", action="store_true", help="단일 물체에서 마커 유무 즉시 판정")
    args = parser.parse_args(argv)
    if args.direct and (not args.release or args.marked_only):
        parser.error("--direct requires --release without --marked-only")
    if args.marked_only and not args.release:
        parser.error("--marked-only requires --release")
    args.fake = False
    cfg = hw_config.load(CONFIG)
    if cfg.bench_only or not cfg.actuator.four_fan_bench:
        parser.error("4팬 제어 설정 확인 필요")
    raise_on_sigterm()
    lockpath = ROOT / ".workflow-local" / "continuous.lock"
    lockpath.parent.mkdir(exist_ok=True)
    with lockpath.open("a") as lock, ExitStack() as cleanup:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        actuator = None
        if args.direct:
            print("즉시 판정 · 마커를 처음에 못 읽으면 즉시 REJECT됩니다")
        if args.enable_output:
            print("실물 팬 사용 · 전원 차단 수단을 손 닿는 곳에 두세요. 무인 운전 금지.")
            if not confirm_live(args, "continuous demonstration, up to 2 seconds of guidance per object"):
                raise RuntimeError("ENABLE 확인 필요")
        else:
            print("미리보기 · 카메라만 사용, 팬 제어 장치 연결 안 함")
        handler = RotatingFileHandler(lockpath.with_name("demo-status.log"),
                                      maxBytes=131072, backupCount=1, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
        logger = logging.Logger("demo", logging.INFO)
        logger.addHandler(handler)
        cleanup.callback(handler.close)

        def report(message, flush=True):
            print(message, flush=flush)
            logger.info(message)

        camera = cfg.camera
        source = open_source("picamera", camera.width, camera.height, camera.fps_target,
                             exposure_us=3000, gain=8)
        cleanup.callback(source.close)
        # Opened before the actuator so that fans are switched off first on exit.
        geometry = path = None
        if args.release:
            path = lockpath.with_name(datetime.now().strftime("live-geometry-%Y%m%d-%H%M%S.jsonl"))
            geometry = GeometryLog(cleanup.enter_context(path.open("w", encoding="utf-8")))
        if args.enable_output:
            actuator, bus = build_actuator(args, cfg)
            cleanup.callback(bus.close)
            cleanup.callback(shutdown, actuator)
            actuator.open()
            actuator.start_watchdog_thread()
        report("START " + ("LIVE" if actuator else "PREVIEW"))
        if args.marked_only:
            report("마커 전용 · REJECT 출력 차단")
        if args.release:
            report("낙하 모드 · READY 후 물체를 잡은 채 판정을 확인하세요")
            report(f"좌표 기록 {path.name} · 시각은 첫 프레임 기준 초")
        run(cfg, source, actuator, report, release=args.release, geometry=geometry,
            marked_only=args.marked_only, direct=args.direct)


def cli():
    try:
        main()
    except KeyboardInterrupt:
        print("시연 종료")
    except Exception as exc:
        traceback.print_exc()
        sys.exit(f"시연 중단 · {exc}")


if __name__ == "__main__":
    cli()
