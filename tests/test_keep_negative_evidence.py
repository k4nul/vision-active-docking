"""Keep no-marker evidence across overlaps on the same track, never REJECT a
frame-filling blob (session 2026-12-14-2220)."""
from core import hw_config
from core.decision import DecisionEngine, Mode, Observation


def engine(**kw):
    base = dict(hits_required=3, history_size=5, negative_frames=8, verify_seconds=0.35,
                ambiguity_clear_frames=3)
    base.update(kw)
    return DecisionEngine(**base)


def obs(track=1, count=1, marker=False, evaluable=True, filling=False):
    return Observation(track, count, 150.0, 100.0, marker, evaluable, count > 1, True, filling)


def run(e, seq, dt=0.05):
    return [e.update(o, i * dt).mode for i, o in enumerate(seq)]


def hand_interrupted(track=1):
    # 3 clean frames, then a hand frame, repeated: never 8 clean frames in a row
    seq = []
    for _ in range(12):
        seq += [obs(track)] * 4 + [obs(track, count=2)]
    return seq


def test_default_restarts_evidence_and_never_rejects():
    assert Mode.REJECT not in run(engine(), hand_interrupted())


def test_keep_evidence_reaches_reject_on_same_track():
    assert Mode.REJECT in run(engine(keep_negative_evidence=True), hand_interrupted())


def test_id_change_restarts_evidence():
    seq = []
    for k in range(12):
        seq += [obs(track=k + 1)] * 4 + [obs(track=k + 1, count=2)]
    assert Mode.REJECT not in run(engine(keep_negative_evidence=True), seq)


def test_marker_seen_once_blocks_reject():
    seq = [obs(marker=True)] + hand_interrupted()
    assert Mode.REJECT not in run(engine(keep_negative_evidence=True), seq)


def test_frame_filling_never_rejects_but_accept_still_latches():
    e = engine(keep_negative_evidence=True, reject_block_frame_filling=True)
    modes = run(e, [obs(filling=True)] * 60)
    assert Mode.REJECT not in modes
    e = engine(keep_negative_evidence=True, reject_block_frame_filling=True)
    assert Mode.ACCEPT in run(e, [obs(marker=True, filling=True)] * 20)


def test_frame_filling_after_reject_holds_reject_off():
    e = engine(reject_block_frame_filling=True)
    modes = run(e, [obs()] * 20 + [obs(filling=True)] * 20)
    assert modes[19] == Mode.REJECT and Mode.REJECT not in modes[20:]


def test_config_flags():
    assert hw_config.load().vision.keep_negative_evidence is False
    v = hw_config.load("config/hardware-rpi-pca9685-4fan.yaml").vision
    assert v.keep_negative_evidence and v.reject_block_frame_filling and v.ambiguity_clear_frames == 3
