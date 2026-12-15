"""Observation -> decision -> control -> fan command, one frame at a time.

Stale frames latch FAIL_SAFE (operator reset required). Any controller error
yields OFF. The caller sends the returned FanDuty to an actuator (or none).
"""
from dataclasses import dataclass
from typing import Optional
from math import isfinite
from core.three_fan import VectorControlConfig

from core.control import ControlConfig, compute_fans, reject_away_target
from core.decision import Decision, DecisionEngine, Mode, Observation
from core.protocol import FanDuty, OFF, ThreeFanDuty


@dataclass(frozen=True)
class StepResult:
    decision: Decision
    fans: FanDuty | ThreeFanDuty
    push: str
    target: Optional[tuple]
    frame_age_s: float
    note: str = ""


class DockingController:
    def __init__(self, control: ControlConfig | VectorControlConfig, accept_target, reject_target,
                 frame_stale_s=0.2, engine: DecisionEngine = None, force_target=None,
                 reject_policy="fixed"):
        if force_target not in (None, "ACCEPT"):
            raise ValueError("force_target may only be ACCEPT (supervised P7 baseline)")
        self.control = control
        self.off = control.off if isinstance(control, VectorControlConfig) else OFF
        self.targets = {"ACCEPT": tuple(accept_target), "REJECT": tuple(reject_target)}
        if reject_policy not in ("fixed", "away_from_accept"):
            raise ValueError("reject_policy must be fixed or away_from_accept")
        self.reject_policy = reject_policy
        self.frame_stale_s = frame_stale_s
        self.engine = engine or DecisionEngine()
        self.force_target = force_target

    def target(self, name, x, y):
        """Target point for a guidance mode at object position (x, y)."""
        if name == "REJECT" and self.reject_policy == "away_from_accept":
            away = reject_away_target(x, y, self.targets["ACCEPT"], self.control)
            if away is not None:
                return away
        return self.targets[name]

    def guidance(self, name, x, y):
        """(ControlResult, target) for a guidance mode at object position (x, y).

        An away-from-accept REJECT is sized from the ACCEPT target to the
        border point, so a rejected object near the border still gets the full
        push; the direction is the same ray.
        """
        tx, ty = self.target(name, x, y)
        if (name == "REJECT" and self.reject_policy == "away_from_accept"
                and (tx, ty) != self.targets["REJECT"]):
            return compute_fans(*self.targets["ACCEPT"], tx, ty, self.control), (tx, ty)
        return compute_fans(x, y, tx, ty, self.control), (tx, ty)

    def reset(self):
        """Explicit operator reset (clears a latched FAIL_SAFE)."""
        self.engine.reset()

    def step(self, obs: Observation, frame_time: float, now: float,
             healthy=True) -> StepResult:
        age = now - frame_time
        stale = not isfinite(age) or age > self.frame_stale_s or age < -0.05
        if isinstance(self.control, VectorControlConfig) and obs.object_count > 0:
            healthy = healthy and obs.x is not None and obs.y is not None and all(isfinite(v) for v in (obs.x, obs.y)) and 0 <= obs.x < self.control.width and 0 <= obs.y < self.control.height
        decision = self.engine.update(obs, now, healthy=healthy and not stale)
        if stale and decision.mode == Mode.FAIL_SAFE:
            note = f"stale frame {age * 1000:.0f} ms"
        else:
            note = ""
        target_name = decision.target if decision.permit_fans else "NONE"
        if (self.force_target and decision.mode != Mode.FAIL_SAFE
                and obs.object_count == 1 and not obs.association_ambiguous
                and obs.tracking_stable and obs.x is not None):
            target_name = self.force_target
            note = note or "supervised ACCEPT bypass"
        if target_name not in self.targets or obs.x is None or obs.y is None:
            return StepResult(decision, self.off, "OFF", None, age, note)
        tx, ty = self.target(target_name, obs.x, obs.y)
        try:
            result, (tx, ty) = self.guidance(target_name, obs.x, obs.y)
        except (ValueError, TypeError) as exc:
            decision = self.engine.update(obs, now, healthy=False)
            return StepResult(decision, self.off, "OFF", (tx, ty), age, f"control error: {exc}")
        return StepResult(decision, result.fans, result.push, (tx, ty), age, note or result.note)
