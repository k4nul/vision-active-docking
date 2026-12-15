"""Single dominant-axis piecewise fan control (P6 dry-run reference)."""
from dataclasses import dataclass, field
from math import isfinite

from core.protocol import FanDuty, OFF, ThreeFanDuty
from core.three_fan import VectorControlConfig, compute_vector

FAN_FIELDS = {"N": "north", "S": "south", "E": "east", "W": "west"}
PUSHES = ("PUSH_RIGHT", "PUSH_LEFT", "PUSH_DOWN", "PUSH_UP")


def _default_push_mapping():
    # Candidate map for four inward-facing fans; measure actual sign on hardware.
    return {"PUSH_RIGHT": "W", "PUSH_LEFT": "E", "PUSH_DOWN": "N", "PUSH_UP": "S"}


@dataclass(frozen=True)
class ControlConfig:
    width: int = 320
    height: int = 240
    dead_x: float = 15.0
    dead_y: float = 15.0
    near_norm: float = 0.12
    far_norm: float = 0.25
    near_duty: int = 50
    mid_duty: int = 65
    far_duty: int = 85
    fine_limit: int = 55
    fine_norm: float = 0.20
    push_mapping: dict = field(default_factory=_default_push_mapping)

    def __post_init__(self):
        if sorted(self.push_mapping) != sorted(PUSHES) or not all(
                fan in FAN_FIELDS for fan in self.push_mapping.values()):
            raise ValueError("push_mapping must map each PUSH_* to one of N, S, E, W")


@dataclass(frozen=True)
class ControlResult:
    push: str
    duty: int
    fans: FanDuty | ThreeFanDuty
    ex: float
    ey: float
    note: str = ""


def reject_away_target(px, py, accept, cfg):
    """Frame border point on the ray from the ACCEPT target through the object.

    Pushes a rejected object away from the ACCEPT landing point whichever side
    it is on. Returns None inside the dead zone around the ACCEPT target, where
    the direction is undefined.
    """
    ax, ay = accept
    dx, dy = px - ax, py - ay
    if abs(dx) <= cfg.dead_x and abs(dy) <= cfg.dead_y:
        return None
    limits = []
    if dx:
        limits.append(((cfg.width - 1 if dx > 0 else 0) - ax) / dx)
    if dy:
        limits.append(((cfg.height - 1 if dy > 0 else 0) - ay) / dy)
    t = min(limits)
    x = min(max(ax + t * dx, 0.0), cfg.width - 1.0)
    y = min(max(ay + t * dy, 0.0), cfg.height - 1.0)
    return x, y


def compute_fans(px, py, tx, ty, cfg=None, fine=False):
    cfg = cfg or ControlConfig()
    if isinstance(cfg, VectorControlConfig):
        return compute_vector(px, py, tx, ty, cfg, fine)
    if cfg.width <= 0 or cfg.height <= 0 or not all(
        isfinite(v) for v in (px, py, tx, ty)
    ):
        raise ValueError("Invalid frame dimensions or coordinates")
    if not (0 <= px < cfg.width and 0 <= tx < cfg.width
            and 0 <= py < cfg.height and 0 <= ty < cfg.height):
        raise ValueError("Coordinates outside image frame")
    ex, ey = tx - px, ty - py
    if abs(ex) <= cfg.dead_x and abs(ey) <= cfg.dead_y:
        return ControlResult("OFF", 0, OFF, ex, ey)
    nx = abs(ex) / cfg.width if abs(ex) > cfg.dead_x else 0.0
    ny = abs(ey) / cfg.height if abs(ey) > cfg.dead_y else 0.0
    magnitude = max(nx, ny)
    duty = (cfg.near_duty if magnitude < cfg.near_norm else
            cfg.mid_duty if magnitude < cfg.far_norm else cfg.far_duty)
    if fine or magnitude < cfg.fine_norm:
        duty = min(duty, cfg.fine_limit)
    if nx >= ny:
        push = "PUSH_RIGHT" if ex > 0 else "PUSH_LEFT"
    else:
        push = "PUSH_DOWN" if ey > 0 else "PUSH_UP"
    output = FanDuty(**{FAN_FIELDS[cfg.push_mapping[push]]: duty})
    return ControlResult(push, duty, output, ex, ey)
