"""Held-object decisions in the release demo, with real foreground and ArUco detection."""
import cv2
import numpy as np
import pytest

from core.camera import SyntheticSource
from core.held import HELD_OUTPUT_LIMIT_S, REJECT_FRAMES
from tools import continuous_demo as app

BLANK = np.full((240, 320, 3), 90, np.uint8)
WHITE = (235,) * 3


def held(tag=1, radius=25, x=100, arm=True, second_tag=None, top=False, gap=0):
    """Object hanging from an arm that enters from the right edge only.

    With gap > 0 the arm and the object appear as two separate regions.
    """
    image = SyntheticSource(empty_frames=0, marker_id=tag, radius=radius,
                            start=(x, 100), velocity=(0, 0)).read()[0]
    if arm:
        cv2.rectangle(image, (x + radius - 3 + gap, 91), (319, 109), WHITE, -1)
    if top:
        cv2.rectangle(image, (200, 0), (215, 100), WHITE, -1)
    if second_tag is not None:
        dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
        draw = getattr(cv2.aruco, "generateImageMarker", None) or cv2.aruco.drawMarker
        cv2.rectangle(image, (230, 85), (262, 115), (255,) * 3, -1)
        image[88:112, 234:258] = draw(dictionary, second_tag, 24)[:, :, None]
    return image


class Run:
    def __init__(self):
        cfg = app.hw_config.load(app.CONFIG)
        self.pipe = app.VisionPipeline(cfg.vision, demo_association=True, release_association=True)
        self.demo = app.Demo(cfg, release=True)
        self.t = 0.
        self.feed(BLANK, 32)
        assert self.demo.state == "READY"

    def feed(self, image, count=1):
        out = []
        for _ in range(count):
            self.t += .05
            r = self.pipe.process(image, self.t)
            if r is None:
                continue
            duty = self.demo.update_frame(r, self.t, self.t + .015)
            out.append((self.demo.state, self.demo.held_on, duty))
        return out


def on(frames):
    return [any(d.values()) for _, _, d in frames]


HOLD_FRAMES = round(app.RELEASE_HOLD_S / .05) + 1   # frames inside the release hold


def held_then_off(frames, last):
    """A broken view keeps the last held command for at most RELEASE_HOLD_S, then OFF."""
    lit = on(frames)
    count = lit.index(False) if False in lit else len(lit)
    return (count <= HOLD_FRAMES and not any(lit[count:]) and len(lit) - count >= 3
            and all(d == last for _, _, d in frames[:count]))


def test_marked_object_accepts_while_held_toward_centre():
    run = Run()
    frames = run.feed(held(), 8)
    assert not any(on(frames[:2]))
    assert all(on(frames[3:])) and all(s == "ACCEPT" and h for s, h, _ in frames[3:])
    # Direction comes from the marker, not the arm-biased silhouette centroid.
    px, py = run.demo.held.point
    assert abs(px - 100) <= 2 and abs(py - 100) <= 2
    tx, ty = run.demo.control.targets["ACCEPT"]
    control = run.demo.control.control
    assert frames[-1][2] == app.compute_fans(px, py, tx, ty, control).fans
    blob = run.pipe.process(held(), run.t + .05).blobs[0]
    assert blob.cx > 140  # the arm pulls the silhouette centroid away from the object


def test_unmarked_object_rejects_only_after_twenty_held_frames():
    run = Run()
    frames = run.feed(held(tag=None), REJECT_FRAMES + 4)
    first = on(frames).index(True)
    assert first >= REJECT_FRAMES - 1 and all(on(frames[first:]))
    assert frames[-1][0] == "REJECT"


def test_late_marker_read_never_rejects():
    run = Run()
    frames = run.feed(held(tag=None), 9) + run.feed(held(), 30)
    assert all(s != "REJECT" for s, _, _ in frames)
    assert frames[-1][0] == "ACCEPT"


def test_marker_cancels_a_held_reject():
    run = Run()
    frames = run.feed(held(tag=None), REJECT_FRAMES + 2)
    assert frames[-1][0] == "REJECT"
    frames = run.feed(held(), 6)
    assert frames[0][0] != "REJECT" and frames[-1][0] == "ACCEPT"
    assert all(s != "REJECT" for s, _, _ in run.feed(held(tag=None), REJECT_FRAMES + 5))


@pytest.mark.parametrize("image", [
    held(tag=9),                       # unlisted ID
    held(second_tag=2),                # two tags in view
    held(top=True),                    # arm touching two edges
    held(arm=False),                   # resting object, not held
], ids=["unlisted", "two_tags", "two_edges", "not_held"])
def test_no_held_accept_without_clear_association(image):
    run = Run()
    assert all(s != "ACCEPT" for s, _, _ in run.feed(image, 15))


def test_unlisted_marker_blocks_held_reject_count():
    run = Run()
    frames = run.feed(held(tag=None), REJECT_FRAMES - 5) + run.feed(held(tag=9), 1)
    frames += run.feed(held(tag=None), REJECT_FRAMES - 2)
    assert not any(on(frames))


def test_extra_region_or_filling_frame_is_off():
    run = Run()
    frames = run.feed(held(), 6)
    assert all(on(frames[3:]))
    extra = held()
    cv2.circle(extra, (220, 190), 22, WHITE, -1)
    assert held_then_off(run.feed(extra, HOLD_FRAMES + 4), frames[-1][2])
    filling = BLANK.copy()
    cv2.rectangle(filling, (0, 0), (319, 200), WHITE, -1)
    assert not any(on(run.feed(filling, 3)))   # the hold is used once per held view


def test_object_gone_turns_off_immediately():
    run = Run()
    assert all(on(run.feed(held(), 6)[3:]))
    assert not any(on(run.feed(BLANK, 3)))


def test_held_output_limited_while_still_held():
    run = Run()
    frames = run.feed(held(), int(HELD_OUTPUT_LIMIT_S / .05) + 15)
    lit = on(frames)
    first = lit.index(True)
    assert all(lit[first:first + int(HELD_OUTPUT_LIMIT_S / .05) - 1])
    assert not any(lit[-10:])


def test_held_decision_continues_through_tracked_drop():
    run = Run()
    assert all(on(run.feed(held(), 6)[3:]))
    run.feed(held(arm=False), 5)
    frames = sum((run.feed(held(radius=r, arm=False)) for r in (27, 30, 33)), [])
    assert run.demo.gate.released_at is not None and frames[-1][0] == "ACCEPT"
    assert on(frames)[-1]
    assert not any(on(run.feed(BLANK, 2)))


def test_status_line_shows_held_guidance(monkeypatch):
    frames = [BLANK] * 32 + [held()] * 8 + [BLANK] * 15
    tick = [0.]

    class Source:
        def read(self):
            if not frames:
                raise KeyboardInterrupt
            tick[0] += .05
            return frames.pop(0), tick[0], {"sensor_ts_ns": int(1e9 * tick[0])}
    monkeypatch.setattr(app, "time", type("Clock", (), {"monotonic": lambda: tick[0] + .015}))
    lines = []
    with pytest.raises(KeyboardInterrupt):
        app.run(app.hw_config.load(app.CONFIG), Source(), None,
                lambda m, **k: lines.append(m), release=True)
    held_lines = [l for l in lines if l.startswith("[HELD] #1 ACCEPT")]
    assert held_lines and "손에 든 상태 판정" in held_lines[0]
    assert any(l.startswith("#1 종료 · 마지막 유도 ACCEPT") for l in lines)


def test_decision_continues_with_arm_and_object_apart():
    run = Run()
    assert all(on(run.feed(held(), 6)[3:]))
    frames = run.feed(held(gap=25), 6)
    assert all(on(frames))
    assert all(s == "ACCEPT" for s, _, _ in frames)


def test_decision_continues_across_corner():
    run = Run()
    assert all(on(run.feed(held(tag=None), 24)[-3:]))
    assert all(on(run.feed(held(tag=None, top=True), 6)))


def test_two_regions_never_decide():
    run = Run()
    assert not any(on(run.feed(held(gap=25), 30)))
    assert run.demo.held.decision is None


def test_corner_view_never_decides():
    run = Run()
    assert not any(on(run.feed(held(tag=None, top=True), 30)))
    assert run.demo.held.decision is None


def far_region():
    image = BLANK.copy()
    cv2.rectangle(image, (170, 91), (319, 109), WHITE, -1)
    cv2.circle(image, (60, 200), 25, WHITE, -1)
    return image


def three_regions():
    image = held(gap=25)
    cv2.circle(image, (240, 200), 20, WHITE, -1)
    return image


@pytest.mark.parametrize("image", [far_region(), three_regions()], ids=["far", "three"])
def test_continuity_requires_nearby_single_object(image):
    run = Run()
    frames = run.feed(held(), 6)
    assert all(on(frames[3:]))
    assert held_then_off(run.feed(image, HOLD_FRAMES + 4), frames[-1][2])


def test_continuity_needs_recent_guidance():
    run = Run()
    assert all(on(run.feed(held(), 6)[3:]))
    run.feed(three_regions(), HOLD_FRAMES + 2)   # release hold runs out
    assert not any(on(run.feed(held(gap=25), 3)))


def test_synthetic_views_have_the_intended_regions():
    from core.vision import edge_count
    run = Run()
    roi = run.demo.held.roi
    sides = lambda img: sorted(edge_count(b.bbox, roi) for b in run.pipe.process(img, run.t + .05).blobs)
    assert sides(held()) == [1]
    assert sides(held(gap=25)) == [0, 1]
    assert sides(held(tag=None, top=True)) == [2]
    assert sides(far_region()) == [0, 1]
    assert sides(three_regions()) == [0, 0, 1]


def with_pieces(*pieces, tag=None):
    image = held(tag=tag)
    for x, y, r in pieces:
        cv2.circle(image, (x, y), r, WHITE, -1)
    return image


SMALL = (100, 143, 12)      # under a quarter of the held body, next to it
LARGE = (100, 160, 26)      # a quarter of the body or more, also next to it
FAR = (40, 200, 12)         # outside the body's box plus margin


def test_fragment_views_have_the_intended_regions():
    from core.vision import edge_count
    run = Run()
    roi = run.demo.held.roi
    blobs = lambda img: run.pipe.process(img, run.t + .05).blobs
    body = max(blobs(held(tag=None)), key=lambda b: b.area).area
    for piece, ratio in ((SMALL, (0, .25)), (LARGE, (.25, 1)), (FAR, (0, .25))):
        found = blobs(with_pieces(piece))
        assert sorted(edge_count(b.bbox, roi) for b in found) == [0, 1]
        small = min(found, key=lambda b: b.area).area
        assert ratio[0] <= small / body < ratio[1]


def test_small_fragment_views_extend_untagged_run():
    run = Run()
    count = 0
    while run.demo.held.decision is None and count < 2 * REJECT_FRAMES:
        run.feed(held(tag=None) if count % 2 == 0 else with_pieces(SMALL))
        count += 1
    # Alternating views: a held-only run would never pass two frames.
    assert run.demo.held.decision == "REJECT" and count <= REJECT_FRAMES + 2
    assert any(on(run.feed(held(tag=None), 2)))


@pytest.mark.parametrize("piece", [LARGE, FAR], ids=["large", "far"])
def test_other_pieces_reset_untagged_run(piece):
    run = Run()
    for _ in range(REJECT_FRAMES):
        run.feed(held(tag=None), 3)
        run.feed(with_pieces(piece))
    assert run.demo.held.decision is None


def test_two_pieces_reset_untagged_run():
    run = Run()
    for _ in range(REJECT_FRAMES):
        run.feed(held(tag=None), 3)
        run.feed(with_pieces(SMALL, (160, 150, 12)))
    assert run.demo.held.decision is None


def test_fragment_views_never_reject_a_late_marker():
    run = Run()
    frames = run.feed(with_pieces(SMALL), 5) + run.feed(held(tag=None), 4)
    frames += run.feed(held(), 25)
    assert all(s != "REJECT" for s, _, _ in frames) and frames[-1][0] == "ACCEPT"


def test_fragment_views_add_no_accept_evidence():
    run = Run()
    frames = []
    for _ in range(10):
        frames += run.feed(with_pieces(SMALL, tag=1)) + run.feed(held(tag=None))
    assert all(s != "ACCEPT" for s, _, _ in frames)


def test_fragment_views_keep_held_output():
    run = Run()
    assert all(on(run.feed(held(), 6)[3:]))
    frames = []
    for _ in range(5):
        frames += run.feed(with_pieces(SMALL, tag=1)) + run.feed(held())
    assert all(on(frames))


def test_large_or_far_piece_still_turns_off():
    for piece in (LARGE, FAR):
        run = Run()
        frames = run.feed(held(), 6)
        assert all(on(frames[3:]))
        assert held_then_off(run.feed(with_pieces(piece, tag=1), HOLD_FRAMES + 4),
                             frames[-1][2])


def _steps(frames):
    lit = [d.values() for _, _, d in frames if any(d.values())]
    return max(sum(abs(a - b) for a, b in zip(u, v)) for u, v in zip(lit, lit[1:]))


def test_swinging_hold_changes_duty_gradually():
    from core import held as held_module
    images = [held(x=x) for x in (80, 120) * 6]

    def swing(smooth):
        run = Run()
        run.feed(held(x=80), 4)
        if not smooth:
            run.demo.held.smooth = lambda stamp, point: point
        return _steps(run.feed(images[0]) + sum((run.feed(i) for i in images[1:]), []))
    raw, averaged = swing(False), swing(True)
    assert raw > 0 and averaged <= raw / 2, (raw, averaged)
    assert held_module.SMOOTH_FRAMES == 4


def test_average_restarts_after_output_gap():
    run = Run()
    run.feed(held(x=80), 8)
    run.feed(three_regions(), 3)            # 0.15 s without output
    run.feed(held(x=120), 1)
    assert len(run.demo.held.recent) == 1


def spanning(tag=None, also_top=False):
    """Held object whose silhouette also reaches the side opposite the arm."""
    image = held(tag=tag)
    cv2.rectangle(image, (0, 95), (78, 105), WHITE, -1)
    if also_top:
        cv2.rectangle(image, (200, 0), (215, 100), WHITE, -1)
    return image


def test_spanning_views_have_the_intended_sides():
    run = Run()
    sides = lambda img: run.demo.held._sides(run.pipe.process(img, run.t + .05).blobs[0].bbox)
    assert sides(held(tag=None)) == {"right"}
    assert sides(spanning()) == {"left", "right"}
    assert sides(held(tag=None, top=True)) == {"top", "right"}
    assert sides(spanning(also_top=True)) == {"left", "right", "top"}
    assert all(len(run.pipe.process(i, run.t + .05).blobs) == 1
               for i in (spanning(), spanning(also_top=True), held(tag=None, top=True)))


def test_spanning_unmarked_hold_rejects_after_entry_seen():
    run = Run()
    run.feed(held(tag=None), 2)
    frames = run.feed(spanning(), REJECT_FRAMES + 4)
    assert run.demo.held.decision == "REJECT" and frames[-1][1]
    assert any(on(frames)) and not any(on(frames[:REJECT_FRAMES - 3]))


def test_spanning_view_without_entry_is_not_held():
    run = Run()
    run.feed(spanning(), REJECT_FRAMES + 4)
    assert run.demo.held.decision is None and not run.demo.held.held


@pytest.mark.parametrize("image", [lambda: held(tag=None, top=True),
                                   lambda: spanning(also_top=True)],
                         ids=["adjacent-sides", "three-sides"])
def test_other_multi_side_views_are_not_held(image):
    run = Run()
    run.feed(held(tag=None), 2)
    run.feed(image(), REJECT_FRAMES + 4)
    assert run.demo.held.decision is None


def test_spanning_marked_hold_never_rejects_before_marker():
    run = Run()
    run.feed(held(tag=None), 2)
    frames = run.feed(spanning(), 7) + run.feed(spanning(tag=1), 10)
    assert all(s != "REJECT" for s, _, _ in frames) and frames[-1][0] == "ACCEPT"


def test_one_frame_edge_gap_with_same_tag_keeps_confirmation():
    run = Run()
    gap = held(x=260)
    gap[:, -5:] = BLANK[:, -5:]
    run.feed(held(x=260), 1)
    run.feed(gap, 1)
    assert sum(run.demo.held.window) == 2
    assert run.feed(held(x=260))[0][0] == "ACCEPT"


def test_detached_tag_cannot_extend_gap_or_transfer_identity():
    for tag in (1, 2, None):
        run = Run()
        run.feed(held(x=260))
        gap = held(tag=tag, x=260)
        gap[:, -5:] = BLANK[:, -5:]
        assert not any(on(run.feed(gap, 25)))
        assert run.demo.held.decision is None


def test_marked_only_blocks_late_id_reject_then_accepts():
    run = Run()
    run.demo.marked_only = True
    frames = run.feed(held(tag=None), 45)
    assert not any(on(frames)) and run.demo.held.decision is None
    assert run.feed(held(), 4)[-1][0] == "ACCEPT"


def test_wait_hints_distinguish_counter_from_lost_tag():
    run = Run()
    def hint(frame):
        run.t += .05
        r = run.pipe.process(frame, run.t)
        run.demo.update_frame(r, run.t, run.t+.01)
        return app.wait_hint(run.demo, r, run.t)
    assert "1/20" in hint(held(tag=None))
    assert "1/3" in hint(held())
    assert "안 보여요" in hint(held(tag=None))
    assert "윤곽 분리" in hint(held(gap=25))

def test_ambiguous_edge_gap_does_not_add_a_hit():
    run = Run()
    run.feed(held())
    gap = held()
    gap[:, -5:] = BLANK[:, -5:]
    run.feed(gap)
    assert not run.demo.held.window
