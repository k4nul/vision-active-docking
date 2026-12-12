cmake_minimum_required(VERSION 3.8)
project(active_docking_sim)

find_package(ament_cmake REQUIRED)
find_package(ament_cmake_python REQUIRED)

ament_python_install_package(core PACKAGE_DIR ../../core)
install(PROGRAMS
  scripts/synthetic_vision
  scripts/decision_control
  scripts/command_sink
  scripts/vision_bridge
  DESTINATION lib/${PROJECT_NAME}
)
install(DIRECTORY launch DESTINATION share/${PROJECT_NAME})
install(FILES ../../config/hardware-rpi-pca9685.yaml
  DESTINATION share/${PROJECT_NAME}/config
)

if(BUILD_TESTING)
  find_package(launch_testing_ament_cmake REQUIRED)
  add_launch_test(test/test_synthetic_launch.py TIMEOUT 60)
  add_launch_test(test/test_hardware_ipc_launch.py TIMEOUT 60)
endif()

ament_package()
