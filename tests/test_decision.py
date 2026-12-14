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
    for idx in range(30):
        decision = engine.update(obs(valid=False, evaluable=True), 0.1 + idx * 0.05)
    assert decision.mode == Mode.SAFE_ACCEPT and not decision.permit_fans
