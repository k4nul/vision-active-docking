"""Inward PUSH vectors, nonnegative allocation and empirical force curves.

Angles are camera-space movement directions (+x right, +y down), not mounting
azimuths. Candidate linear response is a model, not measured physics.
"""
from dataclasses import dataclass, field
from math import atan2, cos, sin, radians, hypot, isfinite, degrees
from itertools import combinations
from typing import ClassVar

from core.protocol import FanDuty, OFF, ThreeFanDuty, THREE_OFF

FAN_NAMES = ("F1", "F2", "F3")
FAN_FIELDS = dict(zip(FAN_NAMES, ("f1", "f2", "f3")))


@dataclass(frozen=True)
class FanGeometry:
    direction_deg: float
    force_coefficient: float = 1.0
    start_duty_percent: int | None = None
    hold_duty_percent: int | None = None
    calibration_curve: tuple | None = None

    def __post_init__(self):
        if not isfinite(self.direction_deg) or not isfinite(self.force_coefficient) or self.force_coefficient <= 0:
            raise ValueError("Invalid fan direction or force coefficient")
        for x in (self.start_duty_percent, self.hold_duty_percent):
            if x is not None and (type(x) is not int or not 0 <= x <= 100):
                raise ValueError("Invalid minimum duty")
        if (self.start_duty_percent is not None and self.hold_duty_percent is not None
                and self.hold_duty_percent > self.start_duty_percent):
            raise ValueError("Hold duty exceeds start duty")
        if self.calibration_curve is not None:
            pts = self.calibration_curve
            if len(pts) < 2 or tuple(pts[0]) != (0, 0) or not 0 < pts[-1][0] <= 100:
                raise ValueError("Curve must start at (0,0) and end within duty 1..100")
            if any(len(p) != 2 or not all(isfinite(x) for x in p) for p in pts):
                raise ValueError("Invalid curve point")
            if any(b[0] <= a[0] or b[1] < a[1] for a,b in zip(pts,pts[1:])):
                raise ValueError("Curve duty must increase; force must be nondecreasing")

    @property
    def vector(self):
        a = radians(self.direction_deg % 360)
        return cos(a), sin(a)

    def force(self, duty):
        if not isfinite(duty) or not 0 <= duty <= 100:
            raise ValueError("Invalid duty")
        if self.calibration_curve is None:
            return duty * self.force_coefficient
        for (x0,y0),(x1,y1) in zip(self.calibration_curve,self.calibration_curve[1:]):
            if duty <= x1:
                return self.force_coefficient * (y0+(duty-x0)*(y1-y0)/(x1-x0))
        raise ValueError("Duty outside calibration")

    def inverse(self, force):
        if not isfinite(force) or force < 0:
            raise ValueError("Invalid force")
        if self.calibration_curve is None:
            return force / self.force_coefficient
        v = force / self.force_coefficient
        for (x0,y0),(x1,y1) in zip(self.calibration_curve,self.calibration_curve[1:]):
            if v <= y1 + 1e-10:
                if y1 == y0:
                    return x0
                return max(x0,min(x1,x0+(v-y0)*(x1-x0)/(y1-y0)))
        raise ValueError("Force outside calibration")


def default_geometry():
    return tuple(FanGeometry(a) for a in (0,120,240))


@dataclass(frozen=True)
class VectorControlConfig:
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
    max_duty: int = 85
    geometry: tuple = ()
    allow_full_duty: bool = False  # four-fan closed loop up to 100% (student decision, session 2026-12-14-1947)
    off: ClassVar[FanDuty | ThreeFanDuty]

    def __post_init__(self):
        if len(self.geometry) != len(self.off.values()) or any(
                not isinstance(g, FanGeometry) for g in self.geometry):
            raise ValueError("Geometry must match the fan command layout")
        angles = sorted(g.direction_deg % 360 for g in self.geometry)
        gaps = [b - a for a, b in zip(angles, angles[1:] + [angles[0] + 360])]
        if min(gaps) < 1e-6 or max(gaps) >= 180-1e-6:
            raise ValueError("Fan directions must positively span 360 degrees")
        if self.width <= 0 or self.height <= 0 or not all(isfinite(v) for v in (self.dead_x,self.dead_y,self.near_norm,self.far_norm,self.fine_norm)):
            raise ValueError("Invalid image/control parameters")
        if min(self.dead_x,self.dead_y) < 0 or not 0 < self.near_norm < self.far_norm or self.fine_norm <= 0:
            raise ValueError("Invalid thresholds")
        cap = 100 if self.allow_full_duty and self.off is OFF else 85
        if self.allow_full_duty and self.off is not OFF:
            raise ValueError("Full duty is only approved for the four-fan layout")
        if type(self.max_duty) is not int or not 0 < self.max_duty <= cap:
            raise ValueError("Maximum duty exceeds approved limit")
        if any(type(v) is not int or not 0 <= v <= cap for v in (self.near_duty,self.mid_duty,self.far_duty,self.fine_limit)):
            raise ValueError("Invalid candidate duty")
        if any((g.start_duty_percent or 0) > self.max_duty or (g.hold_duty_percent or 0) > self.max_duty for g in self.geometry):
            raise ValueError("Fan minimum exceeds approved maximum")
        if any(g.calibration_curve is not None and (g.calibration_curve[-1][0]<self.max_duty or g.force(self.max_duty)<=0) for g in self.geometry):
            raise ValueError("Calibration must cover the configured maximum and provide positive force")


@dataclass(frozen=True)
class ThreeFanControlConfig(VectorControlConfig):
    geometry: tuple = field(default_factory=default_geometry)
    off: ClassVar[ThreeFanDuty] = THREE_OFF


@dataclass(frozen=True)
class FourFanControlConfig(VectorControlConfig):
    off: ClassVar[FanDuty] = OFF


@dataclass(frozen=True)
class Allocation:
    fans: FanDuty | ThreeFanDuty
    continuous: tuple
    scale: float
    reason: str = ""


def reconstruct(geometry, duties):
    forces = [g.force(d) for g,d in zip(geometry,duties)]
    return tuple(sum(f*g.vector[k] for f,g in zip(forces,geometry)) for k in (0,1))


def angle_error(target, actual):
    if hypot(*target) == 0 or hypot(*actual) == 0:
        raise ValueError("Zero vector has no direction")
    return abs(degrees(atan2(target[0]*actual[1]-target[1]*actual[0],
                            target[0]*actual[0]+target[1]*actual[1])))


def allocate(x,y,cfg,limit=None):
    if not all(isfinite(v) for v in (x,y)):
        raise ValueError("Nonfinite target vector")
    cap = cfg.max_duty if limit is None else min(cfg.max_duty,limit)
    if type(cap) is not int or not 0 <= cap <= cfg.max_duty:
        raise ValueError("Invalid output cap")
    if hypot(x,y) < 1e-10 or cap == 0:
        return Allocation(cfg.off, (0.,) * len(cfg.geometry), 1., "zero")
    vs = [g.vector for g in cfg.geometry]
    candidates = []
    for i, j in combinations(range(len(vs)), 2):
        a,b=vs[i],vs[j]
        det=a[0]*b[1]-a[1]*b[0]
        if abs(det)<1e-12:
            continue
        u=(x*b[1]-y*b[0])/det
        v=(a[0]*y-a[1]*x)/det
        tol=1e-9*max(1.,hypot(x,y))
        if min(u,v)<-tol:
            continue
        weights = [0.] * len(vs)
        weights[i],weights[j]=max(0.,u),max(0.,v)
        scale=min([1.]+[g.force(cap)/w for g,w in zip(cfg.geometry,weights) if w>1e-10])
        continuous=tuple(g.inverse(w*scale) if w>1e-10 else 0. for g,w in zip(cfg.geometry,weights))
        candidates.append((scale,-sum(continuous),continuous))
    if not candidates:
        raise ValueError("Target is not in feasible positive cone")
    scale,_,continuous=max(candidates)
    duties=tuple(max(0,min(cap,round(d))) for d in continuous)
    # No measured rotor state: conservatively require start AND hold minima.
    for d,g in zip(duties,cfg.geometry):
        if d and d < max(g.start_duty_percent or 0,g.hold_duty_percent or 0):
            return Allocation(cfg.off,continuous,scale,"below measured minimum; inhibited")
    if not any(duties):
        return Allocation(cfg.off,continuous,scale,"quantized to zero")
    if angle_error((x,y),reconstruct(cfg.geometry,duties))>3.0:
        return Allocation(cfg.off,continuous,scale,"direction not realizable within 3 degrees")
    return Allocation(type(cfg.off)(*duties),continuous,scale,"saturated" if scale<1 else "")


def compute_vector(px,py,tx,ty,cfg,fine=False):
    from core.control import ControlResult
    if not all(isfinite(v) for v in (px,py,tx,ty)) or not (0<=px<cfg.width and 0<=tx<cfg.width and 0<=py<cfg.height and 0<=ty<cfg.height):
        raise ValueError("Invalid coordinates")
    ex,ey=tx-px,ty-py
    if abs(ex)<=cfg.dead_x and abs(ey)<=cfg.dead_y:
        return ControlResult("OFF",0,cfg.off,ex,ey)
    m=max(abs(ex)/cfg.width,abs(ey)/cfg.height)
    strength=cfg.near_duty if m<cfg.near_norm else cfg.mid_duty if m<cfg.far_norm else cfg.far_duty
    limit=min(cfg.max_duty,cfg.fine_limit) if fine or m<cfg.fine_norm else cfg.max_duty
    strength=min(strength,limit)
    norm=hypot(ex,ey)
    a=allocate(strength*ex/norm,strength*ey/norm,cfg,limit)
    return ControlResult("VECTOR" if any(a.fans.values()) else "OFF",max(a.fans.values()),a.fans,ex,ey,a.reason)


compute_three = compute_vector
