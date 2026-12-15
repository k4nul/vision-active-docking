"""Release hold: the last held command survives a breaking view for at most 0.6 s."""
import cv2

from tests.test_held import BLANK, HOLD_FRAMES, REJECT_FRAMES, WHITE, Run, held, on, three_regions
from tools import continuous_demo as app


def filling():
    image = BLANK.copy()
    cv2.rectangle(image, (0, 0), (319, 200), WHITE, -1)
    return image


def lit_count(frames):
    lit = on(frames)
    return lit.index(False) if False in lit else len(lit)


def test_hold_constant_is_the_agreed_limit():
    assert app.RELEASE_HOLD_S == 0.6 and HOLD_FRAMES == 13


def test_accept_hold_keeps_last_command_then_stops():
    run = Run()
    last = run.feed(held(), 6)[-1][2]
    frames = run.feed(filling(), HOLD_FRAMES + 5)
    count = lit_count(frames)
    assert HOLD_FRAMES - 1 <= count <= HOLD_FRAMES
    assert all(d == last for _, _, d in frames[:count]) and not any(on(frames[count:]))
    assert run.demo.release_hold_on is False


def test_reject_hold_keeps_last_command_then_stops():
    run = Run()
    last = run.feed(held(tag=None), REJECT_FRAMES + 4)[-1][2]
    assert any(last.values())
    broken = held(tag=None, gap=25)          # same view as three_regions(), no marker
    cv2.circle(broken, (240, 200), 20, WHITE, -1)
    frames = run.feed(broken, HOLD_FRAMES + 5)
    count = lit_count(frames)
    assert HOLD_FRAMES - 1 <= count <= HOLD_FRAMES
    assert all(d == last for _, _, d in frames[:count])


def test_empty_view_stops_at_once():
    run = Run()
    run.feed(held(), 6)
    assert not any(on(run.feed(BLANK, 2)))


def test_hold_stops_when_view_is_empty_mid_hold():
    run = Run()
    run.feed(held(), 6)
    assert all(on(run.feed(filling(), 3)))
    assert not any(on(run.feed(BLANK, 2)))


def test_other_marker_stops_accept_hold():
    run = Run()
    run.feed(held(), 6)
    other = three_regions()
    dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
    draw = getattr(cv2.aruco, "generateImageMarker", None) or cv2.aruco.drawMarker
    cv2.rectangle(other, (226, 186), (254, 214), (255,) * 3, -1)
    other[188:212, 228:252] = draw(dictionary, 2, 24)[:, :, None]
    assert not any(on(run.feed(other, 2)))


def test_hold_is_used_once_per_held_view():
    run = Run()
    run.feed(held(), 6)
    run.feed(filling(), HOLD_FRAMES + 2)
    assert not any(on(run.feed(filling(), 3)))
    # Back to a held view re-arms the hold.
    assert all(on(run.feed(held(), 4)[1:]))
    assert all(on(run.feed(filling(), 3)))


def test_no_hold_without_held_output():
    run = Run()
    run.feed(held(), 2)                      # not yet decided
    assert not any(on(run.feed(filling(), 3)))
