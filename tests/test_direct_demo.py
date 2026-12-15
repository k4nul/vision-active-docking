from tests.test_held import Run, held, on, BLANK, three_regions
from tools import continuous_demo as app


def direct():
    run = Run()
    run.demo = app.Demo(app.hw_config.load(app.CONFIG),
                        release=True, direct=True)
    run.feed(BLANK, 20)
    return run


def test_direct_first_frame_and_late_marker():
    r = direct()
    assert r.feed(held(tag=None))[0][0] == "REJECT"
    assert r.feed(held())[0][0] == "ACCEPT"
    assert not any(on(r.feed(held(tag=None), 30)))
    r.feed(BLANK, 15)
    assert r.feed(held(tag=None))[0][0] == "REJECT"


def test_direct_uses_marker_and_stops_at_conflict():
    r = direct()
    state, active, duty = r.feed(held())[0]
    assert state == "ACCEPT" and active and any(duty.values())
    assert duty == r.demo.control.guidance("ACCEPT", 99.5, 99.5)[0].fans
    for frame in [held(second_tag=2), held(tag=9), three_regions(), BLANK]:
        assert not any(on(r.feed(frame)))


def test_direct_stops_on_timeout():
    r = direct()
    frames = r.feed(held(tag=None), 110)
    assert on(frames)[0] and not any(on(frames)[-8:])
    assert not any(on(r.feed(held(), 5)))


def strip_view(tag=1):
    import cv2
    image = held(tag=tag)
    cv2.rectangle(image, (0, 5), (255, 46), (235,)*3, -1)
    return image


def test_isolated_tag_beside_edge_strip_needs_continuity():
    r = direct()
    frames = r.feed(strip_view(), 5)
    assert not any(on(frames[:2]))
    assert all(s == "ACCEPT" and active for s, active, _ in frames[2:])
    assert frames[-1][2] == r.demo.control.guidance("ACCEPT", 99.5, 99.5)[0].fans
    assert not any(on(r.feed(strip_view(None), 3)))
    assert not any(on(r.feed(strip_view(2), 2)))
    assert not any(on(r.feed(BLANK, 2)))


def test_isolated_tag_blocks_peer_extra_id_and_nearby_region():
    import cv2
    for box in [((0, 141), (90, 231)), ((150, 157), (193, 190)), ((0, 46), (255, 66))]:
        r = direct()
        image = held()
        cv2.rectangle(image, *box, (235,)*3, -1)
        assert len(r.pipe.process(image, r.t).blobs) == 2
        assert not any(on(r.feed(image, 8)))
    r = direct()
    assert not any(on(r.feed(held(second_tag=2), 8)))


def test_edge_strip_does_not_restart_timer_or_override_fault():
    r = direct()
    assert any(on(r.feed(held(tag=None), 2)))
    frames = r.feed(strip_view(), 110)
    assert any(on(frames[:6])) and not any(on(frames[-10:]))
    r.t += .3
    assert r.feed(strip_view())[0][0] == "FAULT"
