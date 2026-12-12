import unittest
from time import monotonic

import launch
import launch_testing
import rclpy
from active_docking_interfaces.msg import DockDecision, DockObservation, ThreeFanCommand, ThreeFanStatus
from ament_index_python.packages import get_package_share_path
from launch_ros.actions import Node, PushRosNamespace
from rclpy.duration import Duration


def generate_test_description():
    installed_launch = get_package_share_path("active_docking_sim") / "launch" / "synthetic.launch.py"
    return launch.LaunchDescription([
        launch.actions.GroupAction([
            PushRosNamespace("pipeline"),
            launch.actions.IncludeLaunchDescription(
                launch.launch_description_sources.PythonLaunchDescriptionSource(str(installed_launch)),
            ),
        ]),
        Node(package="active_docking_sim", executable="decision_control",
             namespace="injection", output="screen"),
        Node(package="active_docking_sim", executable="decision_control",
             namespace="stale_input", output="screen"),
        launch_testing.actions.ReadyToTest(),
    ])


def duties(command):
    return command.f1, command.f2, command.f3


class TestSyntheticLaunch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rclpy.init()

    @classmethod
    def tearDownClass(cls):
        rclpy.try_shutdown()

    def setUp(self):
        self.node = rclpy.create_node("sim_test")
        self.addCleanup(self.node.destroy_node)

    def wait_until(self, predicate, failure, timeout=12):
        deadline = monotonic() + timeout
        while not predicate() and monotonic() < deadline:
            rclpy.spin_once(self.node, timeout_sec=0.05)
        self.assertTrue(predicate(), failure)

    def subscribe(self, message_type, topic, depth=20):
        messages = []
        self.node.create_subscription(message_type, topic, messages.append, depth)
        return messages

    def test_full_pipeline_moves_then_times_out(self, proc_output):
        obs = self.subscribe(DockObservation, "/pipeline/dock/sim/observation")
        states = self.subscribe(DockDecision, "/pipeline/dock/sim/state")
        commands = self.subscribe(ThreeFanCommand, "/pipeline/dock/sim/fan_command")
        statuses = self.subscribe(ThreeFanStatus, "/pipeline/dock/sim/actuator_status")

        self.wait_until(
            lambda: any(state.state == DockDecision.FAIL_SAFE for state in states),
            "The launched controller never reported observation loss",
        )
        self.wait_until(
            lambda: commands and commands[-1].force_off
            and commands[-1].header.stamp == states[-1].header.stamp,
            "The final command was not OFF",
        )
        proc_output.assertWaitFor("Loaded camera configuration", timeout=10)
        proc_output.assertWaitFor("Loaded control configuration", timeout=10)

        self.wait_until(lambda: statuses and statuses[-1].applied_f1 == 0 and statuses[-1].applied_f2 == 0 and statuses[-1].applied_f3 == 0, "Fake actuator did not stop")
        self.assertTrue(any(s.applied_f1 or s.applied_f2 or s.applied_f3 for s in statuses))
        self.assertTrue(all(s.unused_channels_off for s in statuses))
        self.assertGreater(len(obs), 10)
        self.assertGreater(len(commands), 10)
        self.assertTrue(any(msg.marker_visible and msg.marker_valid_now and msg.marker_id == 1
                            for msg in obs))
        self.assertTrue(any(state.state == DockDecision.ACCEPT_GUIDE and state.accepted_latched
                            for state in states))
        self.assertTrue(any(any(duties(command)) and not command.force_off
                            for command in commands))
        self.assertEqual(states[-1].reason, "Observation stream timed out")
        self.assertEqual(duties(commands[-1]), (0, 0, 0))
        self.assertTrue(all(msg.force_off == (not any(duties(msg))) for msg in commands))
        self.assertTrue(all(first.sequence < second.sequence
                            for first, second in zip(commands, commands[1:])))

    def injector(self, namespace):
        base = f"/{namespace}/dock/sim/"
        states = self.subscribe(DockDecision, base + "state")
        commands = self.subscribe(ThreeFanCommand, base + "fan_command")
        publisher = self.node.create_publisher(DockObservation, base + "observation", 1)
        self.wait_until(
            lambda: publisher.get_subscription_count() and
            self.node.count_publishers(base + "state") and
            self.node.count_publishers(base + "fan_command"),
            "Could not discover the injected observation graph",
        )

        def send(*, ambiguous=False, stale=False):
            n_states, n_commands = len(states), len(commands)
            sample = DockObservation(
                track_id=1, object_present=True, object_count=2 if ambiguous else 1,
                cx=60.0, cy=120.0, marker_visible=not ambiguous, marker_id=1,
                marker_valid_now=not ambiguous, marker_roi_evaluable=not ambiguous,
                tracking_stable=True, association_ambiguous=ambiguous,
            )
            stamp = self.node.get_clock().now()
            if stale:
                stamp -= Duration(seconds=1)
            sample.header.stamp = stamp.to_msg()
            publisher.publish(sample)
            self.wait_until(
                lambda: len(states) > n_states and len(commands) > n_commands,
                "An injected observation did not produce a decision and command",
                timeout=5,
            )
            return states[-1], commands[-1]

        return send

    def test_injected_ambiguity_and_replay_turn_output_off(self):
        send = self.injector("injection")
        for _ in range(3):
            state, command = send()
        self.assertEqual(state.state, DockDecision.ACCEPT_GUIDE)
        self.assertEqual(duties(command), (85, 0, 0))

        state, command = send(ambiguous=True)
        self.assertEqual(state.state, DockDecision.SAFE_ACCEPT)
        self.assertTrue(command.force_off)
        self.assertEqual(duties(command), (0, 0, 0))

        state, command = send()
        self.assertEqual(state.state, DockDecision.ACCEPT_GUIDE)
        self.assertGreater(command.f1, 0)

        state, command = send(stale=True)
        self.assertEqual(state.state, DockDecision.FAIL_SAFE)
        self.assertEqual(state.reason, "Invalid or non-increasing observation")
        self.assertTrue(command.force_off)
        self.assertEqual(duties(command), (0, 0, 0))

        state, command = send()
        self.assertEqual(state.state, DockDecision.FAIL_SAFE)
        self.assertTrue(command.force_off)
        self.assertEqual(duties(command), (0, 0, 0))


    def test_old_first_observation_latches_fail_safe(self):
        send = self.injector("stale_input")
        state, command = send(stale=True)
        self.assertEqual(state.state, DockDecision.FAIL_SAFE)
        self.assertIn("stale frame", state.reason)
        self.assertTrue(command.force_off)
        self.assertEqual(duties(command), (0, 0, 0))


@launch_testing.post_shutdown_test()
class TestCleanShutdown(unittest.TestCase):
    def test_exit_codes(self, proc_info):
        launch_testing.asserts.assertExitCodes(proc_info)
