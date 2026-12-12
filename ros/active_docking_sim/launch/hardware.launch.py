"""IPC launch. Does not power fans or open host devices."""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration,PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare

def generate_launch_description():
    config=LaunchConfiguration("config")
    path=LaunchConfiguration("socket_dir")
    return LaunchDescription([
        DeclareLaunchArgument("config",default_value=PathJoinSubstitution([FindPackageShare("active_docking_sim"),"config","hardware-rpi-pca9685.yaml"])),
        DeclareLaunchArgument("socket_dir",default_value="/tmp/active-docking-ipc"),
        Node(package="active_docking_sim",executable="vision_bridge",parameters=[{"config":config,"socket_dir":path}],output="screen"),
        Node(package="active_docking_sim",executable="decision_control",parameters=[{"config":config}],
            remappings=[("dock/sim/observation","dock/observation"),("dock/sim/state","dock/state"),("dock/sim/fan_command","dock/fan_command")],output="screen"),
        Node(package="active_docking_sim",executable="command_sink",parameters=[{"config":config,"socket_dir":path,"backend":"ipc"}],
            remappings=[("dock/sim/fan_command","dock/fan_command"),("dock/sim/actuator_status","dock/actuator_status")],output="screen"),
    ])
