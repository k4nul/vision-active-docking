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
