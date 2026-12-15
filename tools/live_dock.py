"""HW-P3..HW-P5: camera -> tracking/marker -> decision -> control -> PCA9685.

Default is fully non-actuating: --actuator none only logs the commands it
would send. --actuator pca9685 without --enable-output opens the real board and
holds every channel OFF (wiring/I2C check under load of the vision loop).
--enable-output with a typed confirmation lets the controller drive fans.
The background is learned from the first frames: keep the drop area empty.

    python3 -m tools.live_dock --source synthetic                   # PC/Pi dry run
    python3 -m tools.live_dock --source picamera --seconds 20       # vision only
    python3 -m tools.live_dock --actuator pca9685 --seconds 20      # outputs held OFF
    python3 -m tools.live_dock --actuator pca9685 --enable-output   # live
    python3 -m tools.live_dock --actuator pca9685 --enable-output --force-target ACCEPT
"""
import traceback
import argparse
import collections
import time

from core.actuator import ActuatorFault
from core.camera import manual_exposure_controls, open_source
from core.control import FAN_FIELDS as FOUR_FIELDS
from core.decision import DecisionEngine, Mode
from core.runtime import DockingController
from core.three_fan import FAN_NAMES as THREE_NAMES
from core.vision import VisionPipeline
from tools._hw import (JsonlLog, add_common_args, build_actuator, confirm_live,
                       load_config, raise_on_sigterm)


def percentile(values, q):
    if not values:
        return None
    ordered = sorted(values)
    return ordered[int(q * (len(ordered) - 1))]


def make_controller(cfg, force_target=None):
    v = cfg.vision
    engine = DecisionEngine(hits_required=v.positive_hits, history_size=v.marker_history,
                            negative_frames=v.negative_evaluable_frames,
                            verify_seconds=v.verify_s,
                            ambiguity_clear_frames=v.ambiguity_clear_frames,
                            block_reject_for_start_objects=True,
                            keep_negative_evidence=v.keep_negative_evidence,
                            reject_block_frame_filling=v.reject_block_frame_filling)
    return DockingController(cfg.control, cfg.accept_target, cfg.reject_target,
                             cfg.camera.frame_stale_s, engine, force_target,
                             reject_policy=cfg.reject_policy)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    add_common_args(p)
    p.add_argument("--source", default="picamera",
                   help="picamera | synthetic[:<id>|:none] | folder:<dir>")
    p.add_argument("--actuator", choices=["none", "pca9685"], default="none")
    p.add_argument("--enable-output", action="store_true")
    p.add_argument("--force-target", choices=["ACCEPT"],
                   help="Supervised P7 baseline: guide any single stable track to ACCEPT")
    p.add_argument("--seconds", type=float, default=30.0)
    p.add_argument("--no-markers", action="store_true", help="Skip ArUco detection")
    p.add_argument("--stop-on-reject", action="store_true",
                   help="Stop before applying a REJECT command during marked trials")
    p.add_argument("--stop-on-warning", action="store_true")
    p.add_argument("--quiet", action="store_true")
    p.add_argument("--exposure-us", type=int, help="Fixed exposure time in microseconds (picamera only)")
    p.add_argument("--gain", type=float, help="Fixed analogue gain (picamera only)")
    args = p.parse_args(argv)
    if args.enable_output and args.actuator == "none":
        p.error("--enable-output requires --actuator pca9685")
    if args.force_target and not args.enable_output:
        print("note: --force-target only changes logged commands without --enable-output")
    cfg = load_config(args)
    if args.exposure_us is not None or args.gain is not None:
        if args.source != "picamera":
            p.error("--exposure-us/--gain apply only to the picamera source")
        try:  # validate before any live confirmation or output
            manual_exposure_controls(cfg.camera.fps_target, args.exposure_us, args.gain)
        except ValueError as exc:
            p.error(str(exc))
    if cfg.bench_only:
        p.error("four-fan bench config is for pca9685_check/pca_fan_sweep only")
    v = cfg.vision
    controller = make_controller(cfg, args.force_target)
    names = tuple(FOUR_FIELDS) if cfg.actuator.four_fan_bench else THREE_NAMES
    pipeline = VisionPipeline(v, use_markers=not args.no_markers)

    live = False
    if args.actuator == "pca9685":
        what = "let the docking controller drive fans"
        if args.force_target:
            what += " with marker classification BYPASSED (supervised ACCEPT)"
        live = confirm_live(args, what)
    raise_on_sigterm()
    actuator = bus = None
    if args.actuator == "pca9685":
        actuator, bus = build_actuator(args, cfg)
    source = open_source(args.source, cfg.camera.width, cfg.camera.height,
                         cfg.camera.fps_target, realtime=True,
                         exposure_us=args.exposure_us, gain=args.gain)
    log = JsonlLog("live-dock", {"config": cfg.source, "source": source.info,
                                 "actuator": args.actuator, "live": live, "fake": args.fake,
                                 "force_target": args.force_target}, enabled=not args.no_log)
    modes = collections.Counter()
    latencies, frames, exit_code = [], 0, 0
    last_mode = None
    try:
        if actuator:
            actuator.open()
            actuator.start_watchdog_thread()
            if live:
                actuator.enable()
        start = time.monotonic()
        first_seen_checked = False
        while time.monotonic() - start < args.seconds:
            try:
                frame, t, meta = source.read()
            except StopIteration:
                break
            frames += 1
            result = pipeline.process(frame, t)
            if result is None:
                if actuator:
                    actuator.command(controller.off)
                if pipeline.detector.ready and not args.quiet:
                    print(f"background learned from {v.background_frames} frames")
                continue
            if not first_seen_checked:
                first_seen_checked = True
                if result.observation.object_count > 0:
                    print("WARNING object present at start: keep the area empty during "
                          "background learning", flush=True)
                    log.write({"type": "warning", "reason": "object_present_at_start"})
                    if args.stop_on_warning:
                        exit_code = 5
                        break
            now = time.monotonic()
            step = controller.step(result.observation, t, now)
            mode = step.decision.mode
            blocked = args.stop_on_reject and mode == Mode.REJECT
            requested = controller.off if blocked else step.fans
            applied = actuator.command(requested) if actuator else controller.off
            modes[mode.value] += 1
            latencies.append(now - t)
            obs = result.observation
            log.write({
                "type": "frame", "i": frames, "t": round(t, 5),
                "latency_ms": round((now - t) * 1000, 1), "track_id": obs.track_id,
                "object_count": obs.object_count,
                "cx": None if obs.x is None else round(obs.x, 1),
                "cy": None if obs.y is None else round(obs.y, 1),
                "vx": round(result.vx, 1), "vy": round(result.vy, 1),
                "marker_id": result.marker_id, "marker_valid": obs.marker_valid_now,
                "evaluable": obs.marker_roi_evaluable, "ambiguous": obs.association_ambiguous,
                "stable": obs.tracking_stable, "sharpness": round(result.sharpness, 1),
                "mode": mode.value, "reason": step.decision.reason, "push": step.push,
                "target": step.target, "command": dict(zip(names, step.fans.values())),
                "applied": dict(zip(names, applied.values())), "note": step.note,
                "edge_ignored": result.edge_ignored,
                "bbox": None if result.bbox is None else list(result.bbox),
                "area": None if result.area is None else round(result.area, 1),
                "fully_visible": result.fully_visible, "evaluable_raw": result.evaluable_raw,
                "edges_touched": result.edges_touched, "frame_filling": obs.frame_filling,
                **{k: val for k, val in meta.items() if k in ("truth", "sensor_ts_ns", "file")}})
            if not args.quiet and (mode != last_mode or frames % 20 == 0):
                pos = "-" if obs.x is None else f"({obs.x:.0f},{obs.y:.0f})"
                print(f"{t - start:6.2f}s {mode.value:<14} obj={obs.object_count} {pos:<11} "
                      f"marker={result.marker_id:>2} push={step.push:<10} "
                      f"fans={applied.values()} {step.decision.reason}")
            last_mode = mode
            if blocked:
                print("STOP: marked trial REJECT, outputs OFF")
                exit_code = 5
                break
            if mode == Mode.FAIL_SAFE:
                print(f"FAIL_SAFE latched ({step.note or step.decision.reason}); stopping")
                exit_code = 3
                break
    except ActuatorFault as exc:
        print(f"ACTUATOR FAULT: {exc}")
        log.write({"type": "fault", "error": str(exc)})
        exit_code = 2
    except KeyboardInterrupt:
        print("Interrupted; outputs OFF")
        exit_code = 130
    except Exception as exc:  # camera or other unexpected error: still end with outputs OFF
        traceback.print_exc()
        print(f"UNEXPECTED ERROR ({type(exc).__name__}: {exc}); outputs OFF")
        log.write({"type": "error", "stage": "loop", "error": f"{type(exc).__name__}: {exc}"})
        exit_code = 4
    finally:
        # Outputs OFF first: a failing camera close must never skip it
        # (session 2026-12-14-2139, camera hit during a drop).
        if actuator:
            try:
                actuator.close()
                log.write({"type": "close", "outputs": actuator.read_outputs()})
            except Exception as exc:
                print(f"ALL-OFF FAILED ({exc}); USE THE MANUAL FAN CUTOFF")
                exit_code = exit_code or 2
            try:
                bus.close()
            except Exception as exc:
                log.write({"type": "error", "stage": "bus_close", "error": f"{type(exc).__name__}: {exc}"})
        try:
            source.close()
        except Exception as exc:
            print(f"Camera close failed ({type(exc).__name__}: {exc})")
            log.write({"type": "error", "stage": "source_close", "error": f"{type(exc).__name__}: {exc}"})
            exit_code = exit_code or 4
        summary = {"type": "summary", "frames": frames, "modes": dict(modes),
                   "latency_p50_ms": None if not latencies else round(percentile(latencies, 0.5) * 1000, 1),
                   "latency_p95_ms": None if not latencies else round(percentile(latencies, 0.95) * 1000, 1),
                   "exit_code": exit_code}
        log.write(summary)
        log.close()
        print("summary:", {k: val for k, val in summary.items() if k != "type"})
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
