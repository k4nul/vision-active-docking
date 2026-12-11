cmake_minimum_required(VERSION 3.8)
project(active_docking_sim)

find_package(ament_cmake REQUIRED)
find_package(ament_cmake_python REQUIRED)

ament_python_install_package(core PACKAGE_DIR ../../core)
install(PROGRAMS
  scripts/synthetic_vision
  scripts/decision_control
  scripts/command_sink
  DESTINATION lib/${PROJECT_NAME}
)
install(DIRECTORY launch DESTINATION share/${PROJECT_NAME})
install(FILES ../../config/hardware-rpi-pca9685.yaml
  DESTINATION share/${PROJECT_NAME}/config
)

ament_package()
