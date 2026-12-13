"""Show presentation decisions and an operator-confirmed release with simulated commands.

Live: press Enter in this terminal (or Space in the --show window) the moment the
object is let go. Replay: pass --release-frame N (1-based frame index).
"""
import argparse
import select
import sys
from collections import Counter
from math import isfinite
import time

from core.camera import open_source
from core.control import FAN_FIELDS, compute_fans
from core.presentation import PresentationTracker
from tools._hw import JsonlLog, load_config


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config/hardware-rpi-pca9685-4fan.yaml")
    parser.add_argument("--source", default="picamera", help="picamera or folder:<frames>")
    parser.add_argument("--seconds", type=float, default=30)
    parser.add_argument("--show", action="store_true", help="Show an annotated preview on this computer")
    parser.add_argument("--quiet", action="store_true")
    parser.add_argument("--no-log", action="store_true")
    parser.add_argument("--exposure-us", type=int, help="Fixed exposure time in microseconds (picamera only)")
    parser.add_argument("--gain", type=float, help="Fixed analogue gain (picamera only)")
    parser.add_argument("--release-frame", type=int, action="append", default=[],
                        help="Replay only: frame index (1-based) at which release is confirmed")
    args = parser.parse_args(argv)
    if not isfinite(args.seconds) or args.seconds <= 0:
        parser.error("--seconds must be positive and finite")

    import cv2

    cfg = load_config(args)
    if not cfg.actuator.four_fan_bench or cfg.bench_only:
        parser.error("use the four-fan vector configuration")
    camera = cfg.camera
    tracker = PresentationTracker(cfg.vision, camera.frame_stale_s)
    replay = args.source.startswith("folder:")
    if not replay and args.source != "picamera":
        parser.error("--source must be picamera or folder:<frames>")
    if args.release_frame and not replay:
        parser.error("--release-frame is for folder replay; press Enter live")
    release_frames = set(args.release_frame)
    terminal = not replay and sys.stdin.isatty()
    if not replay and not terminal and not args.show:
        parser.error("live release needs Enter from a terminal: run over 'ssh -t' or use --show")
    if terminal and not args.quiet:
        print("Press Enter the moment the object is let go.", flush=True)
    targets = {"ACCEPT": cfg.accept_target, "REJECT": cfg.reject_target}
    try:
        source = open_source(args.source, camera.width, camera.height, camera.fps_target,
                             realtime=not replay or args.show,
                             exposure_us=args.exposure_us, gain=args.gain)
    except ValueError as exc:
        parser.error(str(exc))
    log = JsonlLog("presentation-dry-run", {"config": cfg.source, "source": source.info,
                                             "actuator": "none",
                                             "exposure_request_us": args.exposure_us,
                                             "gain_request": args.gain}, enabled=not args.no_log)
    phases = Counter()
    frames = guided = 0
    pending_release = None
    last_state = first_t = None
    exit_code = 0
    try:
        while True:
            try:
                frame, t, metadata = source.read()
            except StopIteration:
                break
            if first_t is None:
                first_t = t
            if t - first_t >= args.seconds:
                break
            healthy = frame.shape[:2] == (camera.height, camera.width)
            if frames + 1 in release_frames:
                pending_release = "replay"
            if terminal and select.select([sys.stdin], [], [], 0)[0]:
                sys.stdin.readline()
                pending_release = "enter"
            if pending_release:
                accepted = tracker.release(t)
                log.write({"type": "release", "i": frames + 1, "t": round(t, 5),
                           "input": pending_release, "accepted": accepted})
                if not args.quiet:
                    print(f"{t - first_t:6.2f}s  release ({pending_release}) "
                          f"{'accepted' if accepted else 'ignored: no locked tag'}", flush=True)
                pending_release = None
            result = tracker.step(frame, t, healthy=healthy)
            current = replay or 0 <= time.monotonic() - t <= camera.frame_stale_s
            command = cfg.control.off
            if not current:
                tracker.step(frame, t, healthy=False)
            elif result.phase == "FALLING" and result.center is not None:
                command = compute_fans(*result.center, *targets[result.target], cfg.control).fans
            phase = result.phase if current else "STALE"
            phases[phase] += 1
            frames += 1
            guided += int(any(command.values()))
            state = (phase, result.marker_id, result.target)
            message = f"{phase} | ID {result.marker_id} | target {result.target or 'pending'}"
            if state != last_state and not args.quiet:
                print(f"{t - first_t:6.2f}s  {message}", flush=True)
            last_state = state
            log.write({"type": "frame", "i": frames, "t": round(t, 5), "phase": phase,
                       "marker_id": result.marker_id, "target": result.target,
                       "center": result.center, "position_source": result.position_source,
                       "command": dict(zip(FAN_FIELDS, command.values())),
                       "applied": dict(zip(FAN_FIELDS, cfg.control.off.values())),
                       "file": metadata.get("file")})
            if args.show:
                if result.center is not None:
                    cv2.circle(frame, tuple(round(v) for v in result.center), 4, (0, 230, 255), 2)
                cv2.putText(frame, message, (5, 16), cv2.FONT_HERSHEY_SIMPLEX, .40, (0, 255, 255), 1)
                cv2.imshow("Vision dry run", frame)
                key = cv2.waitKey(1) & 0xFF
                if key in (27, ord("q")):
                    break
                if key == ord(" "):
                    pending_release = "space"
    except KeyboardInterrupt:
        exit_code = 130
    except (OSError, RuntimeError, ValueError, cv2.error) as exc:
        log.write({"type": "fault", "error": str(exc)})
        print(f"Vision error: {exc}")
        exit_code = 2
    finally:
        source.close()
        if args.show:
            cv2.destroyAllWindows()
        summary = {"type": "summary", "frames": frames, "phases": dict(phases),
                   "simulated_nonzero": guided, "exit_code": exit_code if frames else exit_code or 2}
        log.write(summary)
        log.close()
        print("summary:", summary)
    return summary["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
