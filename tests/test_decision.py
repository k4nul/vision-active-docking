from core.decision import DecisionEngine, Mode, Observation


def obs(track=1, valid=False, evaluable=True, count=1, stable=True, ambiguous=False):
    return Observation(track, count, 100, 110, marker_valid_now=valid,
                       marker_roi_evaluable=evaluable,
                       tracking_stable=stable, association_ambiguous=ambiguous)


def test_positive_latch_survives_marker_dropout():
    engine = DecisionEngine()
    for idx in range(3):
        decision = engine.update(obs(valid=True), idx * 0.05)
    assert decision.mode == Mode.ACCEPT
    for idx in range(10):
        decision = engine.update(obs(), 0.2 + idx * 0.05)
    assert decision.mode == Mode.ACCEPT


def test_reject_requires_sufficient_evaluable_views():
    engine = DecisionEngine()
    for idx in range(7):
        decision = engine.update(obs(), idx * 0.05)
        assert not decision.permit_fans
    for idx in range(7, 10):
        decision = engine.update(obs(), idx * 0.05)
    assert decision.mode == Mode.REJECT


def test_partial_positive_evidence_blocks_rejection():
    engine = DecisionEngine()
    for idx in range(10):
        decision = engine.update(obs(valid=(idx == 1)), idx * 0.05)
    assert decision.mode == Mode.SAFE_ACCEPT and not decision.permit_fans


def test_overlap_blocks_fan():
    engine = DecisionEngine()
    for idx in range(3):
        engine.update(obs(valid=True), idx * 0.05)
    decision = engine.update(obs(count=2, ambiguous=True), 0.20)
    assert decision.mode == Mode.SAFE_ACCEPT and not decision.permit_fans


def test_track_id_swap_after_accept_blocks_rejection():
    engine = DecisionEngine()
    for idx in range(3):
        engine.update(obs(valid=True), idx * 0.05)
    decision = engine.update(obs(track=999), 0.3)
    assert decision.mode == Mode.SAFE_ACCEPT and not decision.permit_fans


def test_unstable_track_fan_off_even_when_accepted():
    engine = DecisionEngine()
    for idx in range(3):
        engine.update(obs(valid=True), idx * 0.05)
    decision = engine.update(obs(stable=False), 0.15)
    assert not decision.permit_fans


def test_temporary_track_loss_preserves_latch():
    engine = DecisionEngine()
    for idx in range(3):
        engine.update(obs(valid=True), idx * 0.05)
    absent = Observation(None, 0)
    assert engine.update(absent, 0.25).mode == Mode.SAFE_ACCEPT
    assert engine.update(obs(), 0.3).mode == Mode.ACCEPT


def test_fault_is_latched_until_manual_reset():
    engine = DecisionEngine()
    assert engine.update(obs(), 0, healthy=False).mode == Mode.FAIL_SAFE
    assert engine.update(obs(valid=True), 0.1).mode == Mode.FAIL_SAFE
    engine.reset()
    assert engine.update(obs(), 0.2).mode == Mode.VERIFY


def test_marker_hits_after_overlap_can_still_accept():
    engine = DecisionEngine()
    engine.update(obs(), 0.0)
    engine.update(obs(count=2, ambiguous=True), 0.05)
    decision = None
    for idx in range(3):
        decision = engine.update(obs(valid=True), 0.1 + idx * 0.05)
    assert decision.mode == Mode.ACCEPT and decision.permit_fans


def test_overlap_still_blocks_rejection():
    engine = DecisionEngine()
    engine.update(obs(), 0.0)
    engine.update(obs(count=2, ambiguous=True), 0.05)
    decision = None
    for idx in range(19):
        decision = engine.update(obs(valid=False, evaluable=True), 0.1 + idx * 0.05)
    assert decision.mode == Mode.SAFE_ACCEPT and not decision.permit_fans


def _overlap_then_clean(engine, frames, valid_before=False, track=1):
    engine.update(obs(valid=valid_before), 0.0)
    engine.update(obs(count=2, ambiguous=True), 0.05)
    modes = []
    for idx in range(frames):
        modes.append(engine.update(obs(track=track, valid=False, evaluable=True),
                                   0.1 + idx * 0.05).mode)
    return modes


def test_ambiguity_clears_after_clean_frames_then_rejects():
    modes = _overlap_then_clean(DecisionEngine(), 40)
    assert Mode.REJECT not in modes[:19]
    assert modes[-1] == Mode.REJECT


def test_reject_evidence_restarts_after_clearing():
    modes = _overlap_then_clean(DecisionEngine(), 26)
    # cleared at frame 20; 350 ms verify + 8 evaluable frames are counted again
    assert Mode.REJECT not in modes


def test_marker_seen_before_overlap_still_blocks_rejection():
    modes = _overlap_then_clean(DecisionEngine(), 60, valid_before=True)
    assert Mode.REJECT not in modes


def test_new_track_id_is_adopted_after_clean_frames():
    engine = DecisionEngine()
    engine.update(obs(track=1), 0.0)
    modes = [engine.update(obs(track=2, evaluable=True), 0.05 + idx * 0.05).mode
             for idx in range(40)]
    assert all(m == Mode.SAFE_ACCEPT for m in modes[:19])
    assert engine.track_id == 2 and modes[-1] == Mode.REJECT


def test_repeated_overlap_resets_the_clean_count():
    engine = DecisionEngine()
    engine.update(obs(), 0.0)
    t = 0.05
    for _ in range(5):
        engine.update(obs(count=2, ambiguous=True), t); t += 0.05
        for _ in range(15):
            decision = engine.update(obs(evaluable=True), t); t += 0.05
            assert decision.mode != Mode.REJECT


def _accept_then_new_track(engine, frames, valid_new=False, track_new=2):
    for idx in range(3):
        engine.update(obs(track=1, valid=True), idx * 0.05)
    assert engine.update(obs(track=1), 0.15).mode == Mode.ACCEPT
    return [engine.update(obs(track=track_new, valid=valid_new, evaluable=True),
                          0.2 + idx * 0.05) for idx in range(frames)]


def test_new_track_without_markers_does_not_inherit_accept():
    # A leftover object (ghost, stick, static edge blob) replacing an accepted
    # box must not drive fans: session 1738 logs l-off1, l-off3.
    decisions = _accept_then_new_track(DecisionEngine(), 600)
    assert not any(d.permit_fans for d in decisions)
    assert Mode.ACCEPT not in [d.mode for d in decisions]


def test_new_track_without_markers_still_never_rejects():
    # Marker evidence seen before keeps blocking REJECT (session 1408 decision).
    decisions = _accept_then_new_track(DecisionEngine(), 600)
    assert Mode.REJECT not in [d.mode for d in decisions]


def test_new_track_showing_markers_regains_accept():
    decisions = _accept_then_new_track(DecisionEngine(), 30, valid_new=True)
    assert decisions[-1].mode == Mode.ACCEPT and decisions[-1].permit_fans


def test_same_track_keeps_accept_after_overlap():
    engine = DecisionEngine()
    for idx in range(3):
        engine.update(obs(valid=True), idx * 0.05)
    engine.update(obs(count=2, ambiguous=True), 0.15)
    decision = engine.update(obs(), 0.2)
    assert decision.mode == Mode.ACCEPT and decision.permit_fans


def test_object_present_at_start_is_never_rejected():
    # Session 1425 run 143745: a marker box in view from the first frame after
    # background learning was rejected before its marker became readable.
    engine = DecisionEngine(block_reject_for_start_objects=True)
    modes = [engine.update(obs(evaluable=True), idx * 0.05).mode for idx in range(60)]
    assert Mode.REJECT not in modes
    assert modes[-1] == Mode.SAFE_ACCEPT


def test_object_present_at_start_can_still_accept():
    engine = DecisionEngine(block_reject_for_start_objects=True)
    for idx in range(20):
        engine.update(obs(evaluable=True), idx * 0.05)
    for idx in range(3):
        decision = engine.update(obs(valid=True), 1.0 + idx * 0.05)
    assert decision.mode == Mode.ACCEPT and decision.permit_fans


def test_object_entering_after_empty_start_is_still_rejected():
    engine = DecisionEngine(block_reject_for_start_objects=True)
    engine.update(Observation(None, 0), 0.0)
    modes = [engine.update(obs(evaluable=True), 0.05 + idx * 0.05).mode
             for idx in range(20)]
    assert modes[-1] == Mode.REJECT
