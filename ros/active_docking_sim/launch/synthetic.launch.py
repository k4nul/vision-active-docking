from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    config = LaunchConfiguration("config")
    marker_id = ParameterValue(LaunchConfiguration("marker_id"), value_type=int)

    return LaunchDescription([
        DeclareLaunchArgument(
            "config",
            default_value=PathJoinSubstitution([
                FindPackageShare("active_docking_sim"), "config",
                "hardware-rpi-pca9685.yaml",
            ]),
        ),
        DeclareLaunchArgument("marker_id", default_value="1",
                              description="Synthetic marker ID, or -1 for no marker"),
        Node(package="active_docking_sim", executable="synthetic_vision",
             parameters=[{"config": config, "marker_id": marker_id}], output="screen"),
        Node(package="active_docking_sim", executable="decision_control",
             parameters=[{"config": config}], output="screen"),
        Node(package="active_docking_sim", executable="command_sink", parameters=[{"config": config}], output="screen"),
    ])
