"""Observation -> decision -> control -> fan command, one frame at a time.

Stale frames latch FAIL_SAFE (operator reset required). Any controller error
yields OFF. The caller sends the returned FanDuty to an actuator (or none).
"""
from dataclasses import dataclass
from typing import Optional

from core.control import ControlConfig, compute_fans
from core.decision import Decision, DecisionEngine, Mode, Observation
from core.protocol import FanDuty, OFF


@dataclass(frozen=True)
class StepResult:
    decision: Decision
    fans: FanDuty
    push: str
    target: Optional[tuple]
    frame_age_s: float
    note: str = ""


class DockingController:
    def __init__(self, control: ControlConfig, accept_target, reject_target,
                 frame_stale_s=0.2, engine: DecisionEngine = None, force_target=None):
        if force_target not in (None, "ACCEPT"):
            raise ValueError("force_target may only be ACCEPT (supervised P7 baseline)")
        self.control = control
        self.targets = {"ACCEPT": tuple(accept_target), "REJECT": tuple(reject_target)}
        self.frame_stale_s = frame_stale_s
        self.engine = engine or DecisionEngine()
        self.force_target = force_target

    def reset(self):
        """Explicit operator reset (clears a latched FAIL_SAFE)."""
        self.engine.reset()

    def step(self, obs: Observation, frame_time: float, now: float,
             healthy=True) -> StepResult:
        age = now - frame_time
        stale = age > self.frame_stale_s or age < -0.05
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
            return StepResult(decision, OFF, "OFF", None, age, note)
        tx, ty = self.targets[target_name]
        try:
            result = compute_fans(obs.x, obs.y, tx, ty, self.control)
        except ValueError as exc:
            return StepResult(decision, OFF, "OFF", (tx, ty), age, f"control error: {exc}")
        return StepResult(decision, result.fans, result.push, (tx, ty), age, note)
