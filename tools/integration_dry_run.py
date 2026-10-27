"""P6/P8/P9: deterministic simulated classification-to-packet trace."""
from core.control import compute_fans
from core.decision import DecisionEngine, Observation
from core.protocol import OFF, fan_frame


def main():
    engine = DecisionEngine()
    for seq in range(12):
        t = 0.05 * seq
        valid = seq in (1, 2, 3)
        count = 2 if seq >= 9 else 1
        observation = Observation(1, count, 65 + seq * 5, 100,
                                  marker_valid_now=valid,
                                  marker_roi_evaluable=True,
                                  association_ambiguous=count > 1)
        result = engine.update(observation, t)
        fans = OFF
        if result.permit_fans and result.target != "NONE":
            tx = 160 if result.target == "ACCEPT" else 290
            fans = compute_fans(observation.x, observation.y, tx, 120).fans
        print(f"{t:.2f}s {result.mode.value:<14} fans={fans.values()} "
              f"{fan_frame(seq, fans).decode().strip()}")


if __name__ == "__main__":
    main()
