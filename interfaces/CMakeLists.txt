cmake_minimum_required(VERSION 3.8)
project(active_docking_interfaces)

find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)
find_package(std_msgs REQUIRED)

rosidl_generate_interfaces(${PROJECT_NAME}
  "msg/ActuatorStatus.msg"
  "msg/BlobGeometry.msg"
  "msg/TagGeometry.msg"
  "msg/FrameGeometry.msg"
  "msg/FourFanCommand.msg"
  "msg/DockDecision.msg"
  "msg/DockObservation.msg"
  "msg/FanCommand.msg"
  "msg/ThreeFanCommand.msg"
  "msg/ThreeFanStatus.msg"
  DEPENDENCIES std_msgs
)

ament_export_dependencies(rosidl_default_runtime)
ament_package()
