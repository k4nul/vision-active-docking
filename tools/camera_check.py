"""HW-P3: Camera Module 3 capture qualification on the Pi OS host.

Captures for --seconds and reports frame size, FPS and host/sensor interval
statistics. --save N writes the first N frames (PNG) to captures/hw/<stamp>-frames/
for offline replay with tools.live_dock --source folder:<dir>. --defer-save
writes the requested PNGs after the camera closes.
    python3 -m tools.camera_check --seconds 10 --save 40
    python3 -m tools.camera_check --source synthetic     # no camera
"""
import argparse
import json
from math import isfinite
import statistics

from core.camera import open_source
from tools._hw import CAPTURES, JsonlLog, load_config


def interval_stats(times):
    gaps = [b - a for a, b in zip(times, times[1:])]
    if not gaps:
        return {}
    ordered = sorted(gaps)
    return {"mean_ms": round(statistics.fmean(gaps) * 1000, 2),
            "p95_ms": round(ordered[int(0.95 * (len(ordered) - 1))] * 1000, 2),
            "max_ms": round(ordered[-1] * 1000, 2)}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--config")
    p.add_argument("--source", default="picamera")
    p.add_argument("--seconds", type=float, default=5.0)
    p.add_argument("--save", type=int, default=0, help="Save the first N frames as PNG")
    p.add_argument("--defer-save", action="store_true",
                   help="Buffer frames and write PNGs after capture; requires --save")
    p.add_argument("--startup-window", type=float, default=0.0,
                   help="Report intervals starting in this many seconds separately")
    p.add_argument("--no-log", action="store_true")
    p.add_argument("--exposure-us", type=int, help="Fixed exposure time in microseconds (picamera only)")
    p.add_argument("--gain", type=float, help="Fixed analogue gain (picamera only)")
    p.add_argument("--announce-ready", action="store_true",
                   help="Report the first valid frame to a synchronized capture caller")
    args = p.parse_args(argv)
    if not isfinite(args.startup_window) or not 0 <= args.startup_window < args.seconds:
        p.error("--startup-window must be nonnegative and shorter than --seconds")
    if args.save < 0 or (args.defer_save and not args.save):
        p.error("--save must be nonnegative and positive with --defer-save")
    cfg = load_config(args)
    cam = cfg.camera
    try:
        source = open_source(args.source, cam.width, cam.height, cam.fps_target, realtime=True,
                             exposure_us=args.exposure_us, gain=args.gain)
    except ValueError as exc:
        p.error(str(exc))
    log = JsonlLog("camera-check", {"config": cfg.source, "source": source.info,
                                    "startup_window_s": args.startup_window,
                                    "requested_capture_s": args.seconds,
                                    "defer_save": args.defer_save,
                                    "exposure_request_us": args.exposure_us,
                                    "gain_request": args.gain},
                   enabled=not args.no_log)
    save_dir = None
    if args.save:
        base = log.path.with_suffix("") if log.path else CAPTURES / "camera-check"
        save_dir = base.parent / f"{base.name}-frames"
        save_dir.mkdir(parents=True, exist_ok=True)
        import cv2
    def save_frame(index, frame):
        return cv2.imwrite(str(save_dir / f"frame-{index:05d}.png"), frame)

    host, sensor, shape = [], [], None
    pending = []
    saved = 0
    shape_ok = True
    try:
        first = None
        while True:
            try:
                frame, t, meta = source.read()
            except StopIteration:
                break
            first = t if first is None else first
            if t - first > args.seconds:
                break
            host.append(t)
            if meta.get("sensor_ts_ns"):
                sensor.append(meta["sensor_ts_ns"] / 1e9)
            shape = frame.shape
            shape_ok &= shape[:2] == (cam.height, cam.width)
            if save_dir and len(host) <= args.save:
                if args.defer_save:
                    pending.append(frame.copy())
                else:
                    saved += save_frame(len(host), frame)
            log.write({"type": "frame", "i": len(host), "t": round(t, 5), **meta})
            if len(host) == 1 and args.announce_ready:
                if not shape_ok:
                    raise ValueError("First camera frame has an unexpected shape")
                print("CAMERA_READY " + json.dumps({"first_t": t, "path": log.path.name if log.path else None}),
                      flush=True)
    finally:
        source.close()
    for index, frame in enumerate(pending, 1):
        saved += save_frame(index, frame)
    duration = host[-1] - host[0] if len(host) > 1 else 0.0
    ok = bool(host) and shape_ok and saved == min(args.save, len(host))
    summary = {"type": "summary", "frames": len(host), "shape": shape,
               "exit_code": 0 if ok else 1, "saved_frames": saved,
               "fps": round((len(host) - 1) / duration, 2) if duration else None,
               "host_interval": interval_stats(host),
               "sensor_interval": interval_stats(sensor),
               "fps_target": cam.fps_target, "camera": source.info.get("camera")}
    log.write(summary)
    log.close()
    for key, value in summary.items():
        if key != "type":
            print(f"{key}: {value}")
    if save_dir:
        print(f"frames: {save_dir}")
    print("CAMERA CHECK", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
