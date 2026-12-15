import json
from dataclasses import replace

import pytest

from core.camera import SyntheticSource
from core.decision import Observation
from tools import continuous_demo as app


EMPTY = Observation(None, 0)
U = Observation(1, 1, 100, 100, marker_roi_evaluable=True)
M = replace(U, marker_valid_now=True)


class Stream:
    def __init__(self):
        self.demo = app.Demo(app.hw_config.load(app.CONFIG))
        self.t = 0

    def send(self, obs, count=1):
        states = []
        for _ in range(count):
            self.t += 0.05
            duty = self.demo.update(obs, self.t, self.t + .02)
            if self.demo.state not in ("ACCEPT", "REJECT"):
                assert duty == self.demo.off
            states.append(self.demo.state)
        return states


@pytest.mark.parametrize("objects", [(M, U, M), (U, M)])
def test_independent_objects(objects):
    s = Stream()
    assert set(s.send(U, 30)) == {"CLEAR"}
    for obj in objects:
        assert s.send(EMPTY, 13)[-1] == "READY"
        expected = "ACCEPT" if obj == M else "REJECT"
        states = s.send(obj, 20)
        assert states[-1] == expected
        assert s.demo.last_guide == expected
        assert not ({"ACCEPT", "REJECT"} - {expected}).intersection(states)
        assert s.demo.control.engine.fault is False
    assert s.demo.number == len(objects)


def test_hold_and_removal():
    s = Stream()
    s.send(EMPTY, 15)
    assert s.send(M, 5)[-1] == "ACCEPT"
    assert s.send(replace(M, frame_filling=True)) == ["HOLD"]
    assert s.send(replace(M, object_count=2)) == ["HOLD"]
    s.send(EMPTY, 5)
    assert "REJECT" not in s.send(replace(U, track_id=2), 20)
    assert s.demo.number == 1
    assert s.send(M, 60)[-1] == "REMOVE"
    assert set(s.send(M, 40)) == {"REMOVE"}
    s.send(EMPTY, 14)
    assert s.send(U, 10)[-1] == "REJECT"
    assert s.demo.number == 2


def test_stale_never_rearms():
    s = Stream()
    s.send(EMPTY, 15)
    s.send(M, 5)
    s.t += .3
    assert s.send(U) == ["FAULT"]
    assert set(s.send(EMPTY, 20) + s.send(M, 10)) == {"FAULT"}


def test_recorded_series_without_restart():
    s = Stream()
    seen = []
    for label in ("m1", "u1", "m2", "u2r", "m3", "u3"):
        s.send(EMPTY, 15)
        path = app.ROOT / f"logs/raw/final-1m-mu-{label}.jsonl"
        frames = [r for r in map(json.loads, path.read_text().splitlines()) if r["type"] == "frame"]
        guided = set()
        start = s.t + .05
        for r in frames:
            s.t = start + r["t"] - frames[0]["t"]
            obs = Observation(r["track_id"], r["object_count"], r["cx"], r["cy"],
                              r["marker_valid"], r["evaluable"], r["ambiguous"],
                              r["stable"], r["frame_filling"])
            duty = s.demo.update(obs, s.t, s.t + r["latency_ms"] / 1000)
            assert s.demo.state != "FAULT"
            if any(duty.values()):
                guided.add(s.demo.state)
        seen.append(guided)
    assert seen == [{"ACCEPT"}, {"REJECT"}] * 3


@pytest.mark.parametrize("interrupt", ["end", "camera", "ctrl_c", "sensor"])
def test_pipeline_with_fake_board(monkeypatch, capsys, tmp_path, interrupt):
    from tools import _hw
    import numpy as np
    blank = np.full((240, 320, 3), 90, np.uint8)
    frames = [blank] * 35
    for tag in (1, None, 2, 9, 3):
        source = SyntheticSource(empty_frames=0, marker_id=tag, start=(100, 100), velocity=(0, 0))
        frames.extend([source.read()[0]] * 18 + [blank] * 16)
    tick = [0.]
    closed = []

    class Source:
        def read(self):
            if commands and any(commands[-1].values()):
                if interrupt == "camera":
                    raise RuntimeError("simulated read error")
                if interrupt == "ctrl_c":
                    raise KeyboardInterrupt
                if interrupt == "sensor":
                    return frames.pop(0), tick[0]+.05, {"sensor_ts_ns": 0}
            if not frames:
                raise KeyboardInterrupt
            tick[0] += .05
            return frames.pop(0), tick[0], {"sensor_ts_ns": int(1e9*tick[0])}

        def close(self):
            closed.append("camera")

    monkeypatch.setattr(app, "time", type("Clock", (), {"monotonic": lambda: tick[0]}))
    monkeypatch.setattr(app, "open_source", lambda *a, **kw: Source())
    monkeypatch.setattr(app, "confirm_live", lambda *a: True)
    monkeypatch.setattr(app, "raise_on_sigterm", lambda: None)
    monkeypatch.setattr(app, "ROOT", tmp_path)
    commands = []

    def fake(args, cfg):
        args.fake = True
        actuator, bus = _hw.build_actuator(args, cfg)
        actuator.clock = lambda: tick[0]
        actuator.start_watchdog_thread = lambda: None
        command = actuator.command

        def record(duty):
            commands.append(command(duty))
            return commands[-1]
        actuator.command = record

        def close():
            assert not any(actuator.read_outputs().values())
            closed.append("bus")
        bus.close = close
        return actuator, bus
    monkeypatch.setattr(app, "build_actuator", fake)
    with pytest.raises(KeyboardInterrupt if interrupt in ("end", "ctrl_c") else RuntimeError):
        app.main(["--enable-output"])
    assert closed == ["bus", "camera"]
    assert any(any(d.values()) for d in commands)
    if interrupt != "end":
        assert any(commands[-1].values())
        return
    out = capsys.readouterr().out
    for i, name in enumerate(["ACCEPT", "REJECT", "ACCEPT", "REJECT", "ACCEPT"], 1):
        assert f"#{i} {name}" in out


def _geometry_rows(tmp_path, monkeypatch, limit=app.GEOMETRY_LIMIT_BYTES):
    import io
    import numpy as np
    from core.vision import Blob, MarkerHit, VisionPipeline
    cfg = app.hw_config.load(app.CONFIG)
    blank = np.full((240, 320, 3), 90, np.uint8)
    source = SyntheticSource(empty_frames=0, marker_id=1, start=(160, 120), velocity=(0, 0))
    frames = [blank] * 20 + [source.read()[0]] * 10 + [blank] * 5
    tick = [0.]

    class Source:
        def read(self):
            if not frames:
                raise KeyboardInterrupt
            tick[0] += .05
            return frames.pop(0), tick[0], {"sensor_ts_ns": int(1e9 * tick[0])}
    monkeypatch.setattr(app, "time", type("Clock", (), {"monotonic": lambda: tick[0]}))
    stream = io.StringIO()
    log = app.GeometryLog(stream, limit)
    with pytest.raises(KeyboardInterrupt):
        app.run(cfg, Source(), None, lambda *a, **k: None, release=True, geometry=log)
    rows = [json.loads(line) for line in stream.getvalue().splitlines()]
    # Rows must rebuild the vision inputs exactly as the preview replay does.
    for t, blobs, tags in rows:
        [Blob(x, y, a, tuple(b), np.int32(c).reshape(-1, 1, 2)) for x, y, a, b, c in blobs]
        [MarkerHit(i, x, y, tuple(map(tuple, c))) for i, x, y, c in tags]
    return rows, log


def test_geometry_log_records_live_frames(tmp_path, monkeypatch):
    rows, log = _geometry_rows(tmp_path, monkeypatch)
    assert rows and not log.full
    assert rows[0][0] == 0
    assert all(b - a > 0 for a, b in zip([r[0] for r in rows], [r[0] for r in rows][1:]))
    seen = [r for r in rows if r[2]]
    assert seen and all(tag[0] == 1 and len(tag[3]) == 4 for r in seen for tag in r[2])
    assert any(r[1] and r[1][0][4] for r in seen)  # contours retained
    assert not rows[-1][1]  # the empty scene after the object is also kept


def test_geometry_log_stops_at_limit(tmp_path, monkeypatch):
    full, _ = _geometry_rows(tmp_path, monkeypatch)
    rows, log = _geometry_rows(tmp_path, monkeypatch, limit=600)
    assert log.full and 0 < len(rows) < len(full)


def test_release_main_writes_geometry_file(tmp_path, monkeypatch):
    import numpy as np
    blank = np.full((240, 320, 3), 90, np.uint8)
    frames = [blank] * 25
    tick = [0.]

    class Source:
        def read(self):
            if not frames:
                raise KeyboardInterrupt
            tick[0] += .05
            return frames.pop(0), tick[0], {"sensor_ts_ns": int(1e9 * tick[0])}

        def close(self):
            pass
    monkeypatch.setattr(app, "time", type("Clock", (), {"monotonic": lambda: tick[0]}))
    monkeypatch.setattr(app, "open_source", lambda *a, **kw: Source())
    monkeypatch.setattr(app, "raise_on_sigterm", lambda: None)
    monkeypatch.setattr(app, "ROOT", tmp_path)
    with pytest.raises(KeyboardInterrupt):
        app.main(["--release"])
    [path] = (tmp_path / ".workflow-local").glob("live-geometry-*.jsonl")
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    assert len(rows) == 25 - 15  # background learning frames are not results


def test_cli_reports_original_failure_after_cleanup(monkeypatch, capsys):
    def failed_run():
        try:
            raise OSError(5, "Input/output error")
        finally:
            raise RuntimeError("shutdown failed")

    monkeypatch.setattr(app, "main", failed_run)
    with pytest.raises(SystemExit, match="시연 중단 · shutdown failed"):
        app.cli()
    trace = capsys.readouterr().err
    assert "in failed_run" in trace and "continuous_demo.py" in trace
    assert "[Errno 5]" in trace and "RuntimeError: shutdown failed" in trace


@pytest.mark.parametrize("delay", ["initial", "persistent", "vision", "geometry", "sensor"])
def test_live_warmup_and_runtime_limits(monkeypatch, delay):
    import numpy as np
    from types import SimpleNamespace

    cfg = app.hw_config.load(app.CONFIG)
    assert cfg.camera.frame_stale_s == .2
    blank = np.full((240, 320, 3), 90, np.uint8)
    clock = SimpleNamespace(now=0., frames=0)
    monkeypatch.setattr(app, "time", SimpleNamespace(monotonic=lambda: clock.now))
    pipelines = []
    events = []
    messages = []
    real_pipeline = app.VisionPipeline

    def pipeline(*args, **kwargs):
        vision = real_pipeline(*args, **kwargs)
        warming = not pipelines
        pipelines.append(vision)
        process = vision.process

        def timed(frame, stamp):
            result = process(frame, stamp)
            if result is not None:
                if warming and (delay == "persistent" or (delay == "initial" and clock.frames == 2)):
                    clock.now += .25
                if not warming and delay == "vision":
                    clock.now += .201
            return result
        return SimpleNamespace(process=timed)

    monkeypatch.setattr(app, "VisionPipeline", pipeline)

    class Source:
        def read(self):
            clock.frames += 1
            if clock.frames > 80:
                raise KeyboardInterrupt
            clock.now += .05
            sensor = int(clock.now * 1e9)
            if delay == "sensor" and events:
                sensor = 0
            return blank, clock.now, {"sensor_ts_ns": sensor}

    class Board:
        def enable(self):
            events.append(("enable", clock.frames))

        def command(self, duty):
            assert not any(duty.values())
            events.append(("off", clock.frames))
            return duty

        def status(self):
            return {"armed": True}

    class Geometry:
        def write(self, stamp, result):
            if delay == "geometry":
                clock.now += .201

    with pytest.raises(KeyboardInterrupt if delay == "initial" else RuntimeError) as error:
        app.run(cfg, Source(), Board(), lambda m, **kw: messages.append(m),
                release=True, geometry=Geometry())
    if delay == "persistent":
        assert "영상 준비 시간 초과" in str(error.value)
        assert len(pipelines) == 1 and not events
        return
    assert len(pipelines) == 2
    if delay == "initial":
        assert any("영상=250.0ms" in m for m in messages)
        assert events[0] == ("off", 6 + cfg.vision.background_frames + 1)
        enabled = [i for name, i in events if name == "enable"]
        assert len(enabled) == 1 and enabled[0] > events[0][1]
        assert any("#0 READY" in m for m in messages)
    elif delay == "sensor":
        assert "카메라 센서 시각 이상" in str(error.value)
        assert [name for name, _ in events] == ["off"]
    else:
        stage = "영상" if delay == "vision" else "좌표"
        assert f"{stage}=201.0ms" in str(error.value)
        assert not events


def test_warmup_timer_starts_at_first_frame(monkeypatch):
    # Camera start-up took ~4.6 s on the Pi, which used up the whole 5 s warm-up budget.
    import numpy as np
    from types import SimpleNamespace

    cfg = app.hw_config.load(app.CONFIG)
    blank = np.full((240, 320, 3), 90, np.uint8)
    clock = SimpleNamespace(now=0., frames=0)
    monkeypatch.setattr(app, "time", SimpleNamespace(monotonic=lambda: clock.now))

    class Source:
        def read(self):
            clock.frames += 1
            clock.now += 6.0 if clock.frames == 1 else .05
            return blank, clock.now, {"sensor_ts_ns": int(clock.now * 1e9)}

    messages = []
    app._warmup(cfg, Source(), True, lambda m, flush=True: messages.append(m))
    assert messages[-1].startswith("영상 준비 완료")
