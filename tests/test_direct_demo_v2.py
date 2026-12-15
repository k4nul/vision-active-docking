# V2 copy of test_direct_demo.py plus the landing checks (session 2026-12-15-1607-direct-v2-drop-end).
# Direct mode (student decision 2026-12-15): before release a visible allowed
# marker is ACCEPT, otherwise REJECT, on every frame; no wait and no time limit.
from tests.test_held import Run, held, on, BLANK
from tools import continuous_demo_v2 as app


def direct():
    run = Run()
    run.demo = app.Demo(app.hw_config.load(app.CONFIG),
                        release=True, direct=True)
    run.feed(BLANK, 20)
    return run


def strip_view(tag=1):
    import cv2
    image = held(tag=tag)
    cv2.rectangle(image, (0, 5), (255, 46), (235,)*3, -1)
    return image


def test_first_frame_is_decided_and_a_marker_turns_it_to_accept():
    r = direct()
    state, active, duty = r.feed(held(tag=None))[0]
    assert state == "REJECT" and active and any(duty.values())
    assert r.feed(held())[0][0] == "ACCEPT"


def test_accept_aims_at_the_marker():
    r = direct()
    state, _, duty = r.feed(held())[0]
    assert state == "ACCEPT"
    assert duty == r.demo.control.guidance("ACCEPT", 99.5, 99.5)[0].fans


def test_marker_loss_keeps_accept_until_the_view_is_empty():
    r = direct()
    r.feed(held())
    frames = r.feed(held(tag=None), 30)
    assert all(s == "ACCEPT" for s, _, _ in frames) and all(on(frames))
    assert not any(on(r.feed(BLANK, 15)))
    assert r.demo.state == "READY"
    assert r.feed(held(tag=None))[0][0] == "REJECT"


def test_no_time_limit_and_no_wait():
    r = direct()
    frames = r.feed(held(tag=None), 110)
    assert all(s == "REJECT" for s, _, _ in frames) and all(on(frames))
    frames = r.feed(held(), 110)
    assert all(s == "ACCEPT" for s, _, _ in frames) and all(on(frames))


def test_extra_regions_do_not_block_the_decision():
    r = direct()
    assert all(s == "ACCEPT" for s, _, _ in r.feed(strip_view(), 5))
    r = direct()
    assert all(s == "REJECT" for s, _, _ in r.feed(strip_view(None), 5))


def test_unlisted_marker_is_reject():
    r = direct()
    assert r.feed(held(tag=9))[0][0] == "REJECT"


def test_frame_delay_is_still_a_fault():
    r = direct()
    assert any(on(r.feed(held(tag=None), 2)))
    r.t += .3
    assert r.feed(held(tag=None))[0][0] == "FAULT"


def landed_view():
    import cv2
    image = BLANK.copy()
    cv2.rectangle(image, (0, 60), (319, 239), (235,)*3, -1)   # three sides, over a quarter
    return image


def scattered_view():
    import cv2
    image = BLANK.copy()
    for box in [((0, 10), (80, 60)), ((150, 120), (200, 160)), ((260, 0), (319, 40))]:
        cv2.rectangle(image, *box, (235,)*3, -1)
    return image


def test_landing_ends_the_decision_until_the_view_is_empty():
    for tag, decision in [(1, "ACCEPT"), (None, "REJECT")]:
        r = direct()
        assert r.feed(held(tag=tag), 3)[-1][0] == decision
        frames = r.feed(landed_view(), 3)   # held ~2,000 px -> 42,000 px in 0.05 s + r.feed(scattered_view(), 40) + r.feed(held(tag=tag), 5)
        assert all(s == "DROPPED" for s, _, _ in frames) and not any(on(frames))
        assert r.demo.dropped == decision
        r.feed(BLANK, 15)
        assert r.demo.state == "READY"
        assert r.feed(held(tag=None))[0][0] == "REJECT"


def test_large_view_before_any_decision_is_not_a_drop():
    r = direct()
    r.feed(landed_view(), 5)
    assert r.demo.dropped is None


def test_full_width_strip_while_held_is_not_a_drop():
    import cv2
    r = direct()
    r.feed(held(), 3)
    image = held()
    cv2.rectangle(image, (0, 190), (319, 239), (235,)*3, -1)   # three sides, 16,000 px
    frames = r.feed(image, 20)
    assert r.demo.dropped is None and all(s == "ACCEPT" for s, _, _ in frames)


def test_slow_growth_is_not_a_drop():
    import cv2
    r = direct()
    r.feed(held(tag=None), 3)
    for bottom in range(10, 85):          # 3,500 -> 27,000 px over 3.7 s, above the arm
        image = held(tag=None)
        cv2.rectangle(image, (0, 0), (319, bottom), (235,)*3, -1)
        r.feed(image)
    assert r.demo.dropped is None
