cmake_minimum_required(VERSION 3.8)
project(active_docking_sim)

find_package(ament_cmake REQUIRED)
find_package(ament_cmake_python REQUIRED)

ament_python_install_package(core PACKAGE_DIR ../../core)
ament_python_install_package(tools PACKAGE_DIR ../../tools)
install(PROGRAMS
  scripts/synthetic_vision
  scripts/decision_control
  scripts/command_sink
  scripts/vision_bridge
  scripts/demo_control
  scripts/geometry_replay
  scripts/four_fan_sink
  scripts/ipc_bridge
  DESTINATION lib/${PROJECT_NAME}
)
install(DIRECTORY launch DESTINATION share/${PROJECT_NAME})
install(FILES ../../config/hardware-rpi-pca9685.yaml
  ../../config/hardware-rpi-pca9685-4fan.yaml
  DESTINATION share/${PROJECT_NAME}/config
)

if(BUILD_TESTING)
  find_package(launch_testing_ament_cmake REQUIRED)
  add_launch_test(test/test_synthetic_launch.py TIMEOUT 60)
  add_launch_test(test/test_hardware_ipc_launch.py TIMEOUT 60)
  add_launch_test(test/test_demo_replay_launch.py TIMEOUT 120)
  add_launch_test(test/test_live_ipc_launch.py TIMEOUT 120)
endif()

ament_package()
