"""Check sampled CSV or hardware JSONL before analysis. PASS is not a hardware pass."""
import argparse
import csv
import json
import math
from pathlib import Path

def inspect(path, rate, time_col="t", tick_col="tick", count_tol=0.01, gap_factor=1.5):
    if not all(math.isfinite(x) for x in (rate, count_tol, gap_factor)) or rate <= 0 or not 0 <= count_tol < 1 or gap_factor <= 0:
        raise ValueError("invalid rate or tolerances")
    path = Path(path)
    problems = []
    with path.open(encoding="utf-8", newline="") as f:
        if path.suffix.lower() == ".jsonl":
            records = [json.loads(line) for line in f if line.strip()]
            if not records or any(not isinstance(r, dict) for r in records):
                raise ValueError("missing or malformed records")
            headers = [r for r in records if r.get("type") == "header"]
            if len(headers) == 1 and headers[0].get("tool") == "pca-fan-sweep":
                return _inspect_sweep(records, headers[0], rate, count_tol, gap_factor)
            camera = len(headers) == 1 and headers[0].get("tool") == "camera-check"
            if camera and headers[0].get("startup_window_s", 0) > 0:
                return _inspect_camera(records, headers[0], rate, count_tol, gap_factor)
            watchdog = len(headers) == 1 and headers[0].get("tool") == "actuator-watchdog-check"
            summaries = [r for r in records if r.get("type") == "summary"]
            if len(headers) != 1 or records[0].get("type") != "header" or not headers[0].get("revision") or headers[0].get("revision") == "unknown":
                problems.append("missing or invalid revision header")
            if len(summaries) != 1 or records[-1].get("type") != "summary" or summaries[0].get("exit_code") != 0:
                problems.append("missing or unsuccessful final summary")
            if any(r.get("type") == "fault" for r in records):
                problems.append("fault record")
            has_tick = True
            if watchdog:
                rows = [r for r in records if r.get("type") == "refresh"]
                if headers[0].get("rate_hz") != rate:
                    problems.append("watchdog refresh rate differs from requested rate")
                if len(rows) != 10 or rows[0].get("tick") != 0:
                    problems.append("missing watchdog refresh ticks")
                if len(summaries) == 1:
                    outputs = summaries[0].get("outputs")
                    if not isinstance(outputs, dict) or not outputs or any(outputs.values()):
                        problems.append("watchdog summary does not report all outputs OFF")
            else:
                rows = [r for r in records if r.get("type") == "frame"]
                tick_col = "i" if tick_col == "tick" else tick_col
                if rows and len(summaries) == 1 and summaries[0].get("frames") != rows[-1].get(tick_col):
                    problems.append("last frame does not match summary")
        else:
            reader = csv.DictReader(f)
            rows = list(reader)
            has_tick = tick_col in (reader.fieldnames or [])
    row_problems, summary = _inspect_samples(rows, rate, time_col, tick_col,
                                             has_tick, count_tol, gap_factor)
    return problems + row_problems, summary


def _inspect_samples(rows, rate, time_col, tick_col, has_tick, count_tol, gap_factor):
    problems = []
    times, ticks = [], []
    for row in rows:
        t = float(row[time_col])
        if not math.isfinite(t):
            raise ValueError("non-finite timestamp")
        times.append(t)
        if has_tick:
            raw = row[tick_col]
            tick = int(raw)
            if isinstance(raw, bool) or float(raw) != tick:
                raise ValueError("invalid tick")
            ticks.append(tick)
    if len(times) < 2:
        return problems + ["fewer than two samples"], {"n": len(times)}
    gaps = [b-a for a,b in zip(times, times[1:])]
    duration = times[-1]-times[0]
    expected = duration*rate+1
    if any(g <= 0 for g in gaps):
        problems.append("timestamps not strictly increasing")
    if expected <= 0 or abs(len(times)-expected)/expected > count_tol:
        problems.append("sample count differs from expected")
    if max(gaps) >= gap_factor/rate:
        problems.append("maximum gap exceeds limit")
    if has_tick and any(b-a != 1 for a,b in zip(ticks,ticks[1:])):
        problems.append("nonconsecutive ticks")
    return problems, {"n":len(times),"expected":round(expected,3),"duration_s":duration,"mean_rate_hz":(len(times)-1)/duration if duration>0 else None,"max_gap_s":max(gaps),"tick_checked":has_tick}

def _inspect_camera(records, header, rate, count_tol, gap_factor):
    problems = []
    frames = [row for row in records if row.get("type") == "frame"]
    window = float(header["startup_window_s"])
    requested = float(header["requested_capture_s"])
    if not (math.isfinite(requested) and 0 < window < requested):
        raise ValueError("invalid camera startup window or capture duration")
    if records[0] is not header or header.get("revision") in (None, "", "unknown"):
        problems.append("missing or invalid revision header")
    summaries = [row for row in records if row.get("type") == "summary"]
    final = records[-1]
    if (len(summaries) != 1 or final.get("type") != "summary"
            or final.get("exit_code") != 0 or final.get("frames") != len(frames)
            or final.get("fps_target") != rate):
        problems.append("missing or inconsistent successful camera summary")
    if any(row.get("type") == "fault" for row in records):
        problems.append("fault record")
    if [row.get("i") for row in frames] != list(range(1, len(frames) + 1)):
        problems.append("nonconsecutive camera ticks")
    summary = {"n": len(frames), "startup_window_s": window, "tick_checked": bool(frames)}
    for name, field, units in (("host", "t", 1), ("sensor", "sensor_ts_ns", 1_000_000_000)):
        if len(frames) < 2:
            problems.append(f"{name}: fewer than two samples")
            continue
        times = [row[field] for row in frames]
        if not all(type(t) in (int, float) and math.isfinite(t) for t in times):
            raise ValueError(f"{name}: missing or invalid timestamp")
        if any(a >= b for a, b in zip(times, times[1:])):
            problems.append(f"{name}: timestamps not strictly increasing")
        relative = [(t - times[0]) / units for t in times]
        offset = next((i for i, t in enumerate(relative) if t > window), len(frames))
        startup_gaps = [round((b - a) * 1000, 3)
                        for a, b in zip(relative[:offset], relative[1:offset + 1])]
        retained = [{"t": t, "i": row["i"]} for t, row in zip(relative[offset:], frames[offset:])]
        issues, stats = _inspect_samples(retained, rate, "t", "i", True, count_tol, gap_factor)
        problems.extend(f"{name}: {issue}" for issue in issues)
        summary[name] = {**stats, "startup_intervals_ms": startup_gaps,
                         "full_duration_s": relative[-1]}
    return problems, summary


def _inspect_sweep(records, header, rate, count_tol, gap_factor):
    problems = []
    if records[0] is not header or header.get("revision") in (None, "", "unknown"):
        problems.append("missing or invalid revision header")
    if header.get("rate_hz") != rate:
        problems.append("sweep rate differs from requested rate")
    steps = [record for record in records if record.get("type") == "step"]
    if not steps or header.get("steps") != len(steps):
        problems.append("missing sweep steps")
    if any(record.get("type") in ("fault", "interrupted") for record in records):
        problems.append("fault or interrupted sweep")
    close = records[-1]
    outputs = close.get("outputs")
    if close.get("type") != "close" or not isinstance(outputs, dict) or not outputs or any(outputs.values()):
        problems.append("missing successful all-OFF close")
    total, gaps = 0, []
    tick_checked = bool(steps)
    for index, step in enumerate(steps):
        samples = step.get("samples", [])
        if step.get("index") != index:
            problems.append(f"step {index}: invalid step index")
        expected = math.ceil(step["seconds"] * rate)
        if len(samples) != expected:
            problems.append(f"step {index}: expected {expected} samples, found {len(samples)}")
        if samples and samples[0].get("tick") != 0:
            problems.append(f"step {index}: invalid first tick")
        issues, summary = _inspect_samples(samples, rate, "t", "tick", True,
                                            count_tol, gap_factor)
        problems.extend(f"step {index}: {issue}" for issue in issues)
        total += summary["n"]
        tick_checked &= summary.get("tick_checked", False)
        if "max_gap_s" in summary:
            gaps.append(summary["max_gap_s"])
    return problems, {"n": total, "steps": len(steps),
                      "max_gap_s": max(gaps, default=None), "tick_checked": tick_checked}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("log")
    p.add_argument("--rate",type=float,required=True)
    p.add_argument("--time-col",default="t")
    p.add_argument("--tick-col",default="tick")
    p.add_argument("--count-tol",type=float,default=0.01)
    p.add_argument("--gap-factor",type=float,default=1.5)
    a=p.parse_args(argv)
    try:
        problems, summary=inspect(a.log,a.rate,a.time_col,a.tick_col,a.count_tol,a.gap_factor)
    except (OSError, ValueError, KeyError, TypeError, OverflowError) as exc:
        problems, summary=[str(exc)],{}
    print("VOID" if problems else "PASS", a.log, json.dumps(summary))
    for problem in problems:
        print("-",problem)
    return int(bool(problems))

if __name__=="__main__":
    raise SystemExit(main())
