"""Four-fan ROS demo path: replay equals the Python demo, and faults latch OFF."""
import json
import tempfile
import unittest
from pathlib import Path
from time import monotonic

import cv2
import launch
import launch_testing
import rclpy
from active_docking_interfaces.msg import BlobGeometry, FourFanCommand, FrameGeometry
from ament_index_python.packages import get_package_share_path
from launch_ros.actions import Node

from core import hw_config
from core.camera import SyntheticSource
from core.vision import VisionPipeline
from tools.continuous_demo import GeometryLog
from tools.demo_replay_compare import compare, load_rows

CONFIG = get_package_share_path("active_docking_sim") / "config" / "hardware-rpi-pca9685-4fan.yaml"
WORK = Path(tempfile.mkdtemp(prefix="demo-replay-"))
GEOMETRY, COMMANDS = WORK / "geometry.jsonl", WORK / "commands.jsonl"


def held_frame(marker_id):
    """A marked object hanging from an arm that enters from the right edge."""
    image = SyntheticSource(empty_frames=0, marker_id=marker_id, radius=25,
                            start=(100, 100), velocity=(0, 0)).read()[0]
    cv2.rectangle(image, (122, 91), (319, 109), (235,) * 3, -1)
    return image


def write_fixture():
    """Geometry rows from real foreground and ArUco detection of synthetic frames."""
    cfg = hw_config.load(str(CONFIG))
    pipeline = VisionPipeline(cfg.vision, demo_association=True, release_association=True)
    blank = SyntheticSource(empty_frames=10, marker_id=None).read()[0]
    frames = [blank] * 60 + [held_frame(1)] * 30 + [blank] * 20
    with open(GEOMETRY, "w") as stream:
        log = GeometryLog(stream)
        for index, frame in enumerate(frames):
            result = pipeline.process(frame, index * .05)
            if result is not None:
                log.write(index * .05, result)


def generate_test_description():
    write_fixture()
    return launch.LaunchDescription([
        Node(package="active_docking_sim", executable="demo_control",
             namespace="replay", output="screen"),
        Node(package="active_docking_sim", executable="four_fan_sink", namespace="replay",
             output="screen", parameters=[{"output": str(COMMANDS)}]),
        Node(package="active_docking_sim", executable="geometry_replay", namespace="replay",
             output="screen", parameters=[{"file": str(GEOMETRY)}]),
        Node(package="active_docking_sim", executable="demo_control",
             namespace="malformed", output="screen"),
        launch_testing.actions.ReadyToTest(),
    ])


class TestDemoReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rclpy.init()

    @classmethod
    def tearDownClass(cls):
        rclpy.try_shutdown()

    def setUp(self):
        self.node = rclpy.create_node("demo_replay_test")
        self.addCleanup(self.node.destroy_node)

    def wait_until(self, predicate, failure, timeout=30):
        deadline = monotonic() + timeout
        while not predicate() and monotonic() < deadline:
            rclpy.spin_once(self.node, timeout_sec=0.05)
        self.assertTrue(predicate(), failure)

    def test_replay_matches_python_demo_then_stale_off(self, proc_output):
        commands = []
        self.node.create_subscription(FourFanCommand, "/replay/dock/demo/fan_command",
                                      commands.append, 100)
        proc_output.assertWaitFor("Replay finished", timeout=40)
        self.wait_until(lambda: any(c.state == "STALE" and c.force_off for c in commands),
                        "No OFF command after the replay stopped")
        rows = load_rows(GEOMETRY)
        recorded = load_rows(COMMANDS)
        stats = compare(rows, recorded, hw_config.load(str(CONFIG)))
        # Premises: the fixture reached READY and produced held ACCEPT output.
        self.assertGreater(stats["output_frames"], 5)
        self.assertIn("ACCEPT", {c["state"] for c in recorded})
        self.assertEqual(stats["missing"], 0)
        self.assertEqual(stats["frames"], len(rows))
        self.assertEqual(stats["mismatches"], [])
        # Positive control: one altered command must be reported.
        altered = [dict(c) for c in recorded]
        lit = next(c for c in altered if c["state"] == "ACCEPT" and c["east"] + c["west"])
        lit["west"] = (lit["west"] + 7) % 100
        self.assertEqual(len(compare(rows, altered, hw_config.load(str(CONFIG)))["mismatches"]), 1)

    def test_malformed_frame_latches_off(self, proc_output):
        commands = []
        self.node.create_subscription(FourFanCommand, "/malformed/dock/demo/fan_command",
                                      commands.append, 100)
        pub = self.node.create_publisher(FrameGeometry, "/malformed/dock/demo/geometry", 10)
        self.wait_until(lambda: pub.get_subscription_count() > 0, "demo_control not subscribed")
        bad = FrameGeometry()
        bad.stamp_s = monotonic()
        blob = BlobGeometry()
        blob.cx, blob.cy, blob.area, blob.bbox = 10., 10., 900., [0, 0, 30, 30]
        blob.contour = [0, 0, 30]            # odd count: not x, y pairs
        bad.blobs.append(blob)
        pub.publish(bad)
        self.wait_until(lambda: any(c.state == "FAULT" for c in commands),
                        "Malformed frame did not latch OFF")
        good = FrameGeometry()
        good.stamp_s = monotonic()
        pub.publish(good)
        self.wait_until(lambda: len(commands) >= 2, "No answer to the next frame")
        self.assertTrue(all(c.force_off and not (c.north or c.south or c.east or c.west)
                            for c in commands))
