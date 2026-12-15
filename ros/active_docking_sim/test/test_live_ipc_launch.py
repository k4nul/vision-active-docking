"""Host process to ROS and back: applied commands equal the Python demo; bad frames FAULT."""
import json
import os
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import launch
import launch_testing
from ament_index_python.packages import get_package_share_path
from launch_ros.actions import Node

from core import hw_config
from core.camera import SyntheticSource
from core.vision import VisionPipeline
from tools.continuous_demo import GeometryLog
from tools.demo_replay_compare import compare, load_rows
from tools.ros_live_compare import host_check

CONFIG = get_package_share_path("active_docking_sim") / "config" / "hardware-rpi-pca9685-4fan.yaml"
WORK = Path(tempfile.mkdtemp(prefix="live-ipc-"))
IPC, LOGS = WORK / "ipc", WORK / "logs"
GEOMETRY = WORK / "fixture.jsonl"


def write_fixture():
    """Held marked object entering from the right edge, as in the replay launch test."""
    import cv2
    cfg = hw_config.load(str(CONFIG))
    pipeline = VisionPipeline(cfg.vision, demo_association=True, release_association=True)
    blank = SyntheticSource(empty_frames=10, marker_id=None).read()[0]
    held = SyntheticSource(empty_frames=0, marker_id=1, radius=25,
                           start=(100, 100), velocity=(0, 0)).read()[0]
    cv2.rectangle(held, (122, 91), (319, 109), (235,) * 3, -1)
    with open(GEOMETRY, "w") as stream:
        log = GeometryLog(stream)
        for index, frame in enumerate([blank] * 60 + [held] * 30 + [blank] * 20):
            result = pipeline.process(frame, index * .05)
            if result is not None:
                log.write(index * .05, result)


def generate_test_description():
    write_fixture()
    IPC.mkdir(mode=0o700)
    return launch.LaunchDescription([
        Node(package="active_docking_sim", executable="demo_control", output="screen"),
        Node(package="active_docking_sim", executable="ipc_bridge", output="screen",
             parameters=[{"socket_dir": str(IPC)}]),
        launch_testing.actions.ReadyToTest(),
    ])


class TestLiveIpc(unittest.TestCase):
    def test_1_host_applies_python_equal_commands(self):
        for _ in range(100):
            if (IPC / "frames.sock").exists():
                break
            import time
            time.sleep(0.1)
        done = subprocess.run(
            [sys.executable, "-m", "tools.ros_live_host", "--source", f"geometry:{GEOMETRY}",
             "--socket-dir", str(IPC), "--log-dir", str(LOGS), "--config", str(CONFIG),
             "--fake", "--enable-output"],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        geometry, = LOGS.glob("ros-geometry-*.jsonl")
        commands, = LOGS.glob("ros-commands-*.jsonl")
        rows, records = load_rows(geometry), load_rows(commands)
        stats = compare(rows, records, hw_config.load(str(CONFIG)))
        host = host_check(records)
        self.assertGreater(stats["output_frames"], 0, "fixture never drove the fans")
        self.assertEqual((stats["missing"], stats["mismatches"]), (0, []))
        self.assertEqual(host["applied"], len(rows))
        self.assertEqual(host["applied_differs"], 0)
        # Positive control: the comparison sees one changed duty.
        changed = [dict(r) for r in records]
        lit = next(r for r in changed if any(r[k] for k in ("north", "south", "east", "west")))
        key = next(k for k in ("north", "south", "east", "west") if lit[k])
        lit[key] -= 1
        self.assertTrue(compare(rows, changed, hw_config.load(str(CONFIG)))["mismatches"])
        self.assertEqual(host_check(changed)["applied_differs"], 1)

    def test_2_unreadable_frame_is_answered_with_fault(self):
        rx = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        path = IPC / "command.sock"
        if path.exists():
            os.unlink(path)
        rx.bind(str(path))
        rx.settimeout(5)
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as tx:
                tx.sendto(b"{not json", str(IPC / "frames.sock"))
            data = json.loads(rx.recv(4096))
        finally:
            rx.close()
            os.unlink(path)
        self.assertEqual(data["state"], "FAULT")
