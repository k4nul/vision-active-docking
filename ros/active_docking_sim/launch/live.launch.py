"""Four-fan demo decisions for frames from the Pi host process (no devices here)."""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    socket_dir = LaunchConfiguration("socket_dir")
    output = LaunchConfiguration("output")
    return LaunchDescription([
        DeclareLaunchArgument("socket_dir", default_value="/ipc",
                              description="private directory shared with the host process"),
        DeclareLaunchArgument("output", default_value="", description="command record (jsonl)"),
        Node(package="active_docking_sim", executable="demo_control", output="screen"),
        Node(package="active_docking_sim", executable="ipc_bridge", output="screen",
             parameters=[{"socket_dir": socket_dir}]),
        Node(package="active_docking_sim", executable="four_fan_sink", output="screen",
             parameters=[{"output": output}]),
    ])
