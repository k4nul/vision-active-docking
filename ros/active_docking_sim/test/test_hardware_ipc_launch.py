"""Full same-host ROS launch with synthetic camera and fake PCA9685 only."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from time import monotonic
import launch
import launch_testing
import rclpy
from active_docking_interfaces.msg import DockObservation,DockDecision,ThreeFanCommand,ThreeFanStatus
from ament_index_python.packages import get_package_share_path

def generate_test_description():
    root=Path(__file__).resolve().parents[3]
    share=get_package_share_path("active_docking_sim")
    directory=tempfile.mkdtemp(prefix="docking-ipc-")
    config=str(share/"config"/"hardware-rpi-pca9685.yaml")
    host=launch.actions.ExecuteProcess(cmd=[sys.executable,"-m","tools.ros_host_bridge","actuator",
        "--socket-dir",directory,"--config",config,"--enable-output","--no-log"],
        cwd=str(root),output="screen")
    # Wait for the ROS receiving socket before synthetic frames start.
    camera=launch.actions.ExecuteProcess(cmd=[sys.executable,"-c",
        "import os,time,subprocess,sys; p=sys.argv[1]; d=time.monotonic()+12; "
        "exec('while not os.path.exists(os.path.join(p,\"observation.sock\")) and time.monotonic()<d:\\n time.sleep(.05)'); "
        "os.execv(sys.executable,[sys.executable,'-m','tools.ros_host_bridge','vision','--socket-dir',p,'--config',sys.argv[2],'--source','synthetic'])",
        directory,config],cwd=str(root),output="screen")
    inc=launch.actions.IncludeLaunchDescription(launch.launch_description_sources.PythonLaunchDescriptionSource(str(share/"launch"/"hardware.launch.py")),
        launch_arguments={"config":config,"socket_dir":directory}.items())
    return launch.LaunchDescription([inc,host,launch.actions.TimerAction(period=1.5,actions=[camera]),launch_testing.actions.ReadyToTest()]),{"directory":directory}

class TestIpcPipeline(unittest.TestCase):
    def test_host_camera_and_actuator(self):
        rclpy.init()
        node=rclpy.create_node("ipc_pipeline_test")
        try:
            obs=[];states=[];commands=[];statuses=[]
            for typ,topic,buf in ((DockObservation,"/dock/observation",obs),(DockDecision,"/dock/state",states),(ThreeFanCommand,"/dock/fan_command",commands),(ThreeFanStatus,"/dock/actuator_status",statuses)):
                node.create_subscription(typ,topic,buf.append,20)
            deadline=monotonic()+20
            while monotonic()<deadline:
                rclpy.spin_once(node,timeout_sec=.05)
                if (states and states[-1].state==DockDecision.FAIL_SAFE and statuses
                    and statuses[-1].link_ready and statuses[-1].unused_channels_off
                    and not (statuses[-1].applied_f1 or statuses[-1].applied_f2 or statuses[-1].applied_f3)):
                    break
            self.assertGreater(len(obs),10)
            self.assertTrue(any(s.state==DockDecision.ACCEPT_GUIDE for s in states))
            self.assertTrue(any(c.f1 or c.f2 or c.f3 for c in commands))
            live=[s for s in statuses if s.backend=="fake-host" and (s.applied_f1 or s.applied_f2 or s.applied_f3)]
            self.assertTrue(live,"Fake host did not actually apply any nonzero output")
            self.assertTrue(all(s.unused_channels_off for s in live))
            self.assertEqual(states[-1].state,DockDecision.FAIL_SAFE)
            self.assertTrue(commands[-1].force_off)
            self.assertTrue(statuses[-1].link_ready and statuses[-1].unused_channels_off)
            self.assertEqual((statuses[-1].applied_f1,statuses[-1].applied_f2,statuses[-1].applied_f3),(0,0,0))
        finally:
            node.destroy_node()
            rclpy.try_shutdown()

@launch_testing.post_shutdown_test()
class TestShutdown(unittest.TestCase):
    def test_exit(self,proc_info,directory):
        launch_testing.asserts.assertExitCodes(proc_info,allowable_exit_codes=[0,130])
        os.rmdir(directory)
