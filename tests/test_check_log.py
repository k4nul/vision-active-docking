import json
from tools.check_log import main

def test_csv_valid_and_missing(tmp_path):
    p=tmp_path/"run.csv"
    p.write_text("t,tick\n0,1\n0.05,2\n0.10,3\n",encoding="utf-8")
    assert main([str(p),"--rate","20"])==0
    p.write_text("t,tick\n0,1\n0.10,3\n",encoding="utf-8")
    assert main([str(p),"--rate","20"])==1

def test_jsonl_valid_and_truncated(tmp_path):
    p=tmp_path/"run.jsonl"
    r=[{"type":"header","revision":"abc1234"},{"type":"frame","i":16,"t":1.0},{"type":"frame","i":17,"t":1.05},{"type":"frame","i":18,"t":1.1},{"type":"summary","frames":18,"exit_code":0}]
    def write(rows):
        p.write_text("\n".join(json.dumps(x) for x in rows)+"\n",encoding="utf-8")
    write(r)
    assert main([str(p),"--rate","20"])==0
    write(r[:-1])
    assert main([str(p),"--rate","20"])==1
    write([r[0],r[1],r[3],r[4]])
    assert main([str(p),"--rate","20"])==1
    write(r[:-1]+[{"type":"summary","frames":19,"exit_code":0}])
    assert main([str(p),"--rate","20"])==1
    assert main([str(p),"--rate","0"])==1


def test_sweep_checks_each_step_and_detects_missing_tick(tmp_path, monkeypatch):
    from tools import _hw, pca_fan_sweep
    from tools.check_log import inspect

    monkeypatch.setattr(_hw, "CAPTURES", tmp_path)
    monkeypatch.setattr("builtins.input", lambda _: "stopped")
    assert pca_fan_sweep.main([
        "--config", "config/hardware-rpi-pca9685-4fan.yaml",
        "--channel", "N", "--levels", "0", "10", "0", "--seconds", "0.2",
        "--rate", "20", "--ask", "--fake", "--enable-output",
    ]) == 0
    log = next(tmp_path.glob("*.jsonl"))
    assert inspect(log, 20)[0] == []
    records = [json.loads(line) for line in log.read_text().splitlines()]
    steps = [record for record in records if record["type"] == "step"]
    assert len(steps) == 3
    for step in steps[1:]:
        for sample in step["samples"]:
            sample["t"] += 30 * step["index"]

    def write_log():
        log.write_text("".join(json.dumps(record) + "\n" for record in records))

    write_log()
    assert inspect(log, 20)[0] == []
    del steps[1]["samples"][1]
    write_log()
    problems, _ = inspect(log, 20)
    assert "step 1: expected 4 samples, found 3" in problems
    assert "step 1: nonconsecutive ticks" in problems


def test_camera_reports_startup_and_checks_both_retained_clocks(tmp_path):
    from tools.check_log import inspect

    path = tmp_path / "camera.jsonl"
    header = {"type": "header", "tool": "camera-check", "revision": "abc1234",
              "startup_window_s": 1.0, "requested_capture_s": 10}
    # The 400-ms initial gap ends inside the startup window. The interval
    # beginning at exactly 1.0 seconds is also part of startup.
    times_ms = [0, *range(400, 1501, 50)]
    frames = [{"type": "frame", "i": i, "t": t / 1000, "sensor_ts_ns": t * 1_000_000}
              for i, t in enumerate(times_ms, 1)]
    summary = {"type": "summary", "frames": len(frames), "exit_code": 0, "fps_target": 20}

    def write():
        path.write_text("".join(json.dumps(row) + "\n" for row in [header, *frames, summary]))

    write()
    problems, stats = inspect(path, 20)
    assert not problems
    assert stats["sensor"]["startup_intervals_ms"] == [400, *([50] * 13)]
    assert stats["host"]["n"] == 10

    for frame in frames[-3:]:
        frame["sensor_ts_ns"] += 250_000_000
    write()
    problems, stats = inspect(path, 20)
    assert "sensor: maximum gap exceeds limit" in problems
    assert stats["host"]["max_gap_s"] < 0.075

    frames.pop(2)
    summary["frames"] -= 1
    write()
    assert "nonconsecutive camera ticks" in inspect(path, 20)[0]
