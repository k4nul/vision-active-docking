"""Compare four-fan commands from the ROS demo path with the Python demo.

The Python reference gets the same detections and the same (frame time, now)
pair that the ROS decision node used for every frame, so any difference comes
from transport or from the node calling the decision code differently.

    python3 -m tools.demo_replay_compare GEOMETRY.jsonl COMMANDS.jsonl
"""
import argparse
import json
import sys

from core import hw_config
from core.geometry import InjectedPipeline, to_detections
from tools.continuous_demo import CONFIG, Demo

FIELDS = ("north", "south", "east", "west", "state")


def load_rows(path):
    with open(path) as stream:
        return [json.loads(line) for line in stream if line.strip()]


def reference(rows, timing, cfg):
    """Python demo output per row index, using the node's (frame_s, received_s)."""
    pipeline = InjectedPipeline(cfg.vision)
    demo = Demo(cfg, release=True)
    out = {}
    for index, (t, blobs, tags) in enumerate(rows):
        if index not in timing:
            continue
        stamp, now = timing[index]
        result = pipeline.process(*to_detections(blobs, tags), stamp)
        if result is None:
            continue
        duty = demo.update_frame(result, stamp, now)
        out[index] = dict(zip(FIELDS, (*duty.values(), demo.state)))
    return out


def compare(rows, commands, cfg):
    frames = [c for c in commands if c["state"] != "STALE"]
    timing = {c["sequence"]: (c["frame_s"], c["received_s"]) for c in frames}
    expected = reference(rows, timing, cfg)
    mismatches = []
    for c in frames:
        want = expected.get(c["sequence"])
        if want is None:
            mismatches.append((c["sequence"], "no reference frame"))
            continue
        for name in FIELDS:
            if c[name] != want[name]:
                mismatches.append((c["sequence"], name, c[name], want[name]))
    return {
        "rows": len(rows),
        "frames": len(frames),
        "missing": len(rows) - len(timing),
        "fields": len(frames) * len(FIELDS),
        "mismatches": mismatches,
        "output_frames": sum(any(c[n] for n in FIELDS[:4]) for c in frames),
        "stale_off": sum(c["state"] == "STALE" and c["force_off"] for c in commands),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("geometry")
    parser.add_argument("commands")
    parser.add_argument("--config", default=str(CONFIG))
    args = parser.parse_args(argv)
    cfg = hw_config.load(args.config)
    stats = compare(load_rows(args.geometry), load_rows(args.commands), cfg)
    print(json.dumps({k: (len(v) if k == "mismatches" else v) for k, v in stats.items()}))
    for item in stats["mismatches"][:10]:
        print("mismatch", item)
    if not stats["frames"]:
        print("no command frames compared", file=sys.stderr)
        return 1
    return 1 if stats["mismatches"] else 0


if __name__ == "__main__":
    sys.exit(main())
