"""Load config/hardware-rpi-pca9685.yaml into typed runtime settings.

PyYAML (python3-yaml on Raspberry Pi OS) is required to read the file. Without
it the built-in defaults below are used; tests keep them equal to the file.
"""
from dataclasses import dataclass, field
from pathlib import Path
from math import isfinite

from core.actuator import ActuatorConfig, FOUR_BENCH_MAP
from core.three_fan import (FourFanControlConfig, ThreeFanControlConfig,
                            FanGeometry, FAN_NAMES, default_geometry)

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "config" / "hardware-rpi-pca9685.yaml"


@dataclass(frozen=True)
class CameraConfig:
    width: int = 320
    height: int = 240
    fps_target: float = 20.0
    frame_stale_s: float = 0.2


@dataclass(frozen=True)
class VisionConfig:
    roi: tuple = (0, 0, 320, 240)
    background_frames: int = 15
    diff_threshold: int = 30
    min_contour_area: float = 300.0
    max_track_jump_px: float = 60.0
    max_missing_frames: int = 5
    aruco_dictionary: str = "DICT_4X4_50"
    valid_marker_ids: tuple = (1, 2, 3)
    marker_bbox_margin_px: int = 10
    min_evaluable_area: float = 600.0
    min_sharpness: float = 0.0
    marker_history: int = 5
    positive_hits: int = 3
    negative_evaluable_frames: int = 8
    verify_s: float = 0.35
    ambiguity_clear_frames: int = 20
    # Upward camera: a held object touches one edge through the stick, so
    # one-edge blobs with an inner centre may count as evaluable (session
    # 2026-12-14-2032). Off by default.
    one_edge_evaluable: bool = False
    keep_negative_evidence: bool = False
    reject_block_frame_filling: bool = False
    one_edge_center_margin_px: float = 40.0


@dataclass(frozen=True)
class TargetConfig:
    camera: CameraConfig = field(default_factory=CameraConfig)
    actuator: ActuatorConfig = field(default_factory=lambda: ActuatorConfig(channel_map={"F1":0,"F2":1,"F3":2}))
    vision: VisionConfig = field(default_factory=VisionConfig)
    control: ThreeFanControlConfig | FourFanControlConfig | None = field(default_factory=ThreeFanControlConfig)
    accept_target: tuple = (160, 120)
    reject_target: tuple = (290, 120)
    # "fixed": push toward reject_target; "away_from_accept": push toward the
    # frame border on the ray from accept_target through the object.
    reject_policy: str = "fixed"
    source: str = "built-in defaults"
    bench_only: bool = False  # four-fan bench config: HW tools only, no closed loop


def from_dict(data: dict, source="dict") -> TargetConfig:
    cam = data.get("camera", {})
    pwm = data.get("pwm", {})
    act = data.get("actuators", {})
    vis = data.get("vision", {})
    ctl = data.get("control", {})
    four = act.get("fan_count", 3) == 4
    if four:
        if pwm.get("unused_channels", []) != []:
            raise ValueError("Four-fan config requires CH0–CH3 mapped to fans")
    elif act.get("fan_count", 3) != 3 or pwm.get("unused_channels",[3]) != [3]:
        raise ValueError("Active configuration requires three fans and CH3 unused")
    camera = CameraConfig(
        width=int(cam.get("width", 320)), height=int(cam.get("height", 240)),
        fps_target=float(cam.get("fps_target", 20)),
        frame_stale_s=float(cam.get("frame_stale_ms", 200)) / 1000)
    if (camera.width <= 0 or camera.height <= 0 or not isfinite(camera.fps_target)
            or camera.fps_target <= 0 or not isfinite(camera.frame_stale_s)
            or not 0 < camera.frame_stale_s <= .2):
        raise ValueError("Invalid active camera rate, frame size or stale limit")
    address = pwm.get("address", "0x40")
    actuator = ActuatorConfig(
        bus=int(pwm.get("bus", 1)),
        address=int(address, 0) if isinstance(address, str) else int(address),
        pwm_frequency_hz=float(pwm.get("pwm_frequency_hz") or 200),
        channel_map={k: int(v) for k, v in pwm.get("channel_map", {"F1": 0, "F2": 1, "F3": 2}).items()},
        max_duty=int(act.get("max_duty_percent", 85)),
        command_timeout_s=float(act.get("command_timeout_ms", 300)) / 1000,
        verify_readback=bool(act.get("verify_readback", True)),
        oe_gpio=pwm.get("oe_gpio"),
        four_fan_bench=four,
        closed_loop_full_duty=bool(act.get("closed_loop_full_duty", False)))
    vision = VisionConfig(
        roi=tuple(vis.get("roi", (0, 0, camera.width, camera.height))),
        background_frames=int(vis.get("background_frames", 15)),
        diff_threshold=int(vis.get("diff_threshold", 30)),
        min_contour_area=float(vis.get("min_contour_area", 300)),
        max_track_jump_px=float(vis.get("max_track_jump_px", 60)),
        max_missing_frames=int(vis.get("max_missing_frames", 5)),
        aruco_dictionary=str(vis.get("aruco_dictionary", "DICT_4X4_50")),
        valid_marker_ids=tuple(vis.get("valid_marker_ids", (1, 2, 3))),
        marker_bbox_margin_px=int(vis.get("marker_bbox_margin_px", 10)),
        min_evaluable_area=float(vis.get("min_evaluable_area", 600)),
        min_sharpness=float(vis.get("min_sharpness", 0.0)),
        marker_history=int(vis.get("marker_history", 5)),
        positive_hits=int(vis.get("positive_hits", 3)),
        negative_evaluable_frames=int(vis.get("negative_evaluable_frames", 8)),
        verify_s=float(vis.get("verify_ms", 350)) / 1000,
        ambiguity_clear_frames=int(vis.get("ambiguity_clear_frames", 20)),
        one_edge_evaluable=bool(vis.get("one_edge_evaluable", False)),
        keep_negative_evidence=bool(vis.get("keep_negative_evidence", False)),
        reject_block_frame_filling=bool(vis.get("reject_block_frame_filling", False)),
        one_edge_center_margin_px=float(vis.get("one_edge_center_margin_px", 40)))
    dead = ctl.get("deadzone_xy", (15, 15))
    thresholds = ctl.get("thresholds_normalized", (0.12, 0.25))
    duties = ctl.get("candidate_duty", (50, 65, 85))
    if four and actuator.channel_map != FOUR_BENCH_MAP:
        raise ValueError("Four-fan bench config requires N=0,S=1,E=2,W=3")
    if not four and actuator.channel_map != {"F1":0,"F2":1,"F3":2}:
        raise ValueError("Legacy channel mapping forbidden in active configuration")
    raw = data.get("fan_geometry")
    bench_only = four and raw is None
    names = tuple(FOUR_BENCH_MAP) if four else FAN_NAMES
    if raw is not None and (not isinstance(raw, dict) or set(raw) != set(names)):
        raise ValueError("Missing or unknown fan geometry")
    geometry = default_geometry() if raw is None else tuple(
        FanGeometry(float(raw[name]["direction_deg"]), float(raw[name].get("force_coefficient",1)),
                    raw[name].get("start_duty_percent"),raw[name].get("hold_duty_percent"),
                    tuple(tuple(p) for p in raw[name]["calibration_curve"]) if raw[name].get("calibration_curve") is not None else None)
        for name in names)
    control_type = FourFanControlConfig if four else ThreeFanControlConfig
    control = None if bench_only else control_type(
        width=camera.width, height=camera.height,
        dead_x=float(dead[0]), dead_y=float(dead[1]),
        near_norm=float(thresholds[0]), far_norm=float(thresholds[1]),
        near_duty=int(duties[0]), mid_duty=int(duties[1]), far_duty=int(duties[2]),
        fine_limit=int(ctl.get("fine_limit", 55)),
        max_duty=actuator.max_duty, geometry=geometry,
        allow_full_duty=actuator.closed_loop_full_duty)
    accept=tuple(ctl.get("accept_target",(160,120)))
    reject=tuple(ctl.get("reject_target",(290,120)))
    for target in (accept,reject):
        if len(target)!=2 or not all(isfinite(v) for v in target) or not (0<=target[0]<camera.width and 0<=target[1]<camera.height):
            raise ValueError("Invalid target coordinates")
    policy=str(ctl.get("reject_policy","fixed"))
    if policy not in ("fixed","away_from_accept"):
        raise ValueError("reject_policy must be fixed or away_from_accept")
    return TargetConfig(camera=camera,actuator=actuator,vision=vision,control=control,
                        accept_target=accept,reject_target=reject,reject_policy=policy,source=source,
                        bench_only=bench_only)


def load(path=None, warn=print) -> TargetConfig:
    path = Path(path) if path else DEFAULT_PATH
    try:
        import yaml
    except ImportError:
        if path != DEFAULT_PATH:
            raise RuntimeError("PyYAML is required to read a custom config "
                               "(sudo apt install python3-yaml)")
        warn("PyYAML not installed; using built-in defaults that mirror "
             f"{DEFAULT_PATH.name}. Install python3-yaml to load edits.")
        return TargetConfig()
    with open(path, encoding="utf-8") as handle:
        return from_dict(yaml.safe_load(handle) or {}, source=str(path))
