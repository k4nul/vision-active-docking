from core.control import ControlConfig, compute_fans
from core.decision import Mode, Observation
from core.protocol import FanDuty, OFF
from core.runtime import DockingController


def controller(**kw):
    return DockingController(ControlConfig(), (160, 120), (290, 120), 0.2, **kw)


def obs(valid=True, count=1, stable=True, x=60.0):
    return Observation(1, count, x, 120, marker_valid_now=valid,
                       marker_roi_evaluable=True, tracking_stable=stable,
                       association_ambiguous=count > 1)


def test_accept_latch_drives_toward_accept_target():
    ctl = controller()
    for i in range(3):
        step = ctl.step(obs(), i * 0.05, i * 0.05 + 0.01)
    assert step.decision.mode == Mode.ACCEPT
    assert step.push == "PUSH_RIGHT" and step.fans == FanDuty(west=85)


def test_stale_frame_latches_fail_safe_and_off():
    ctl = controller()
    step = ctl.step(obs(), 0.0, 0.5)
    assert step.decision.mode == Mode.FAIL_SAFE and step.fans == OFF
    assert "stale" in step.note
    assert ctl.step(obs(), 1.0, 1.01).decision.mode == Mode.FAIL_SAFE
    ctl.reset()
    assert ctl.step(obs(), 2.0, 2.01).decision.mode != Mode.FAIL_SAFE


def test_ambiguity_keeps_fans_off():
    ctl = controller()
    step = ctl.step(obs(count=2), 0.0, 0.01)
    assert step.decision.mode == Mode.SAFE_ACCEPT and step.fans == OFF


def test_force_target_guides_single_stable_track_only():
    ctl = controller(force_target="ACCEPT")
    step = ctl.step(obs(valid=False), 0.0, 0.01)
    assert step.fans != OFF and step.target == (160, 120)
    assert ctl.step(obs(valid=False, count=2), 0.05, 0.06).fans == OFF
    assert ctl.step(obs(valid=False, stable=False), 0.1, 0.11).fans == OFF


def test_push_mapping_is_configurable():
    cfg = ControlConfig(push_mapping={"PUSH_RIGHT": "E", "PUSH_LEFT": "W",
                                      "PUSH_DOWN": "S", "PUSH_UP": "N"})
    assert compute_fans(60, 120, 160, 120, cfg).fans == FanDuty(east=85)
