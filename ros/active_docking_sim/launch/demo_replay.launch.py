"""Replay a geometry log through the four-fan ROS demo path (no devices)."""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    geometry = LaunchConfiguration("geometry")
    output = LaunchConfiguration("output")
    return LaunchDescription([
        DeclareLaunchArgument("geometry", description="geometry log (jsonl) to replay"),
        DeclareLaunchArgument("output", default_value="", description="command record (jsonl)"),
        Node(package="active_docking_sim", executable="demo_control", output="screen"),
        Node(package="active_docking_sim", executable="four_fan_sink", output="screen",
             parameters=[{"output": output}]),
        Node(package="active_docking_sim", executable="geometry_replay", output="screen",
             parameters=[{"file": geometry}]),
    ])
