"""Check a ROS host run: commands against the Python demo, and what the host applied.

    python3 -m tools.ros_live_compare ros-geometry-*.jsonl ros-commands-*.jsonl

The decision check is tools.demo_replay_compare on the frames the host sent. The
host check counts commands whose applied duty differs from the command (only when
fans were driven) and reports the delay from frame time to application.
"""
import argparse
import json
import statistics
import sys

from core import hw_config
from tools.continuous_demo import CONFIG
from tools.demo_replay_compare import FIELDS, compare, load_rows


def host_check(commands):
    applied = [c for c in commands if c.get("applied") is not None]
    differ = [c["sequence"] for c in applied
              if c["applied"] != [c[name] for name in FIELDS[:4]]]
    delay = sorted(1000 * (c["applied_s"] - c["frame_s"]) for c in commands)
    return {
        "applied": len(applied),
        "applied_differs": len(differ),
        "delay_ms_p50": round(statistics.median(delay), 2) if delay else None,
        "delay_ms_max": round(delay[-1], 2) if delay else None,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("geometry")
    parser.add_argument("commands")
    parser.add_argument("--config", default=str(CONFIG))
    args = parser.parse_args(argv)
    cfg = hw_config.load(args.config)
    rows, commands = load_rows(args.geometry), load_rows(args.commands)
    stats = compare(rows, commands, cfg)
    stats.update(host_check(commands))
    print(json.dumps({k: (len(v) if k == "mismatches" else v) for k, v in stats.items()}))
    for item in stats["mismatches"][:10]:
        print("mismatch", item)
    if not stats["frames"]:
        print("no command frames compared", file=sys.stderr)
        return 1
    return 1 if stats["mismatches"] or stats["applied_differs"] or stats["missing"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
