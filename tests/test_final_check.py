import json
import pytest

from tools import final_check as fc


def sample(label):
    live = label[0] != "h"
    cmd = dict(fc.OFF, W=85)
    header = dict(type="header", tool="live-dock", argv=fc.arguments(label), live=live,
                  fake=False, force_target=None, config=fc.CONFIG, t_mono=10, revision="fixture",
                  actuator="pca9685" if live else "none",
                  source=dict(camera="imx708", fps_request=20, size=[320, 240],
                              exposure_request_us=3000, gain_request=8))
    reject = label[0] == "u"
    rows = [header]
    for i in range(16, 401):
        rows.append(dict(type="frame", i=i, t=10 + i/20, object_count=1, command=cmd,
                         applied=cmd if live else fc.OFF, marker_valid=not reject,
                         mode="REJECT_GUIDE" if reject else "ACCEPT_GUIDE",
                         target=[290, 120] if reject else [189, 91], frame_filling=False))
    if live:
        rows.append(dict(type="close", outputs=fc.OFF))
    return rows + [dict(type="summary", exit_code=0, frames=400)]


@pytest.mark.parametrize("label", ["m1", "u1", "h1"])
def test_checks(label):
    rows = sample(label)
    assert not fc.analyse(rows, label)["problems"]
    rows[1]["applied"] = dict(fc.OFF, N=20)
    assert fc.analyse(rows, label)["problems"]


def test_misclassification_and_warning():
    for label, other in [("m1", "u1"), ("u1", "m1")]:
        rows = sample(label)
        rows[1:-2] = sample(other)[1:-2]
        assert fc.analyse(rows, label)["problems"]
    rows = sample("m1")
    rows.insert(1, {"type": "warning"})
    assert fc.analyse(rows, "m1")["problems"]
    rows = sample("m1")
    rows[-2]["outputs"] = dict(fc.OFF, W=1)
    assert fc.analyse(rows, "m1")["problems"]


def test_reject_is_blocked_before_output(tmp_path, monkeypatch):
    from tools import _hw, live_dock
    from core.runtime import StepResult, Decision, Mode, FanDuty
    monkeypatch.setattr(_hw, "CAPTURES", tmp_path)
    decision = Decision(Mode.REJECT, "REJECT", True, "fixture")
    step = StepResult(decision, FanDuty(0, 0, 80, 0), "VECTOR", (290, 120), 0)
    monkeypatch.setattr(live_dock.DockingController, "step", lambda *args: step)
    code = live_dock.main(["--config", fc.CONFIG, "--source", "synthetic", "--actuator",
                           "pca9685", "--enable-output", "--fake", "--stop-on-reject", "--quiet"])
    assert code == 5
    rows = [json.loads(line) for line in next(tmp_path.glob("*.jsonl")).read_text().splitlines()]
    frame, = [r for r in rows if r["type"] == "frame"]
    assert frame["command"]["E"] == 80
    assert frame["applied"] == rows[-2]["outputs"] == fc.OFF


def test_complete_series_in_sandbox(tmp_path, monkeypatch):
    h = fc.harness
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(h, "ROOT", tmp_path)
    monkeypatch.setattr("builtins.input", lambda _: "OK fixture")
    (tmp_path / "logs/raw").mkdir(parents=True)
    sid = "2026-12-14-2248-final-check"
    h.save(h.session_path(sid), {"events": [{"kind": k} for k in h.PHASES[:2]]})
    for eid in [fc.LOW, fc.HIGH]:
        plan = dict(baseline="M", comparison="U")
        h.save_exp(dict(id=eid, plan=plan, session=sid, runs=[]))
        h.save(fc.LOCAL / (eid + ".json"), dict(plan=plan, registration="fixture"))
    def read():
        return {e: h.load(h.experiment_path(e)) for e in (fc.LOW, fc.HIGH)}
    for i, (eid, label) in enumerate(fc.ORDER):
        assert fc.progress(read())[:2] == (i, False)
        fc.PENDING.write_text(label)
        capture = tmp_path / "mock.jsonl"
        capture.write_text("".join(json.dumps(r)+"\n" for r in sample(label)))
        fc.collect(eid, label, capture, 0, read()[eid])
    n, stopped, report = fc.progress(read())
    assert n == 11 and not stopped and "|U|3|0|0|0|" in report
    (tmp_path / read()[fc.LOW]["runs"][0]["log"]).write_text("changed")
    assert fc.progress(read())[1]
