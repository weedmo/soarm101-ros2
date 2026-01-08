cmake_minimum_required(VERSION 3.14)
project(so-arm-101_bridge)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

# find dependencies
find_package(ament_cmake REQUIRED)
find_package(ament_cmake_python REQUIRED)
find_package(rclcpp REQUIRED)
find_package(rclpy REQUIRED)
find_package(sensor_msgs REQUIRED)
find_package(trajectory_msgs REQUIRED)
find_package(urdf REQUIRED)
find_package(urdfdom REQUIRED)

# Add executable
add_executable(so101_bridge_node src/so101_bridge_node.cpp)

ament_target_dependencies(so101_bridge_node
  rclcpp
  sensor_msgs
  trajectory_msgs
  urdf
  urdfdom
)

# Install executables
install(TARGETS
  so101_bridge_node
  DESTINATION lib/${PROJECT_NAME}
)

# Install launch files
install(DIRECTORY
  launch
  DESTINATION share/${PROJECT_NAME}/
)

# Install URDF files
install(DIRECTORY
  urdf
  DESTINATION share/${PROJECT_NAME}/
)

# Install Python modules
ament_python_install_package(so_arm_bridge)

# Install Python executables
install(PROGRAMS
  so_arm_bridge/python_bridge_node.py
  so_arm_bridge/zmq_relay_node.py
  DESTINATION lib/${PROJECT_NAME}
)

# Install Python scripts
install(PROGRAMS
  scripts/conda_publisher.py
  DESTINATION lib/${PROJECT_NAME}
)

# Install test scripts
install(DIRECTORY
  test
  DESTINATION share/${PROJECT_NAME}/
  FILES_MATCHING PATTERN "*.py"
)

if(BUILD_TESTING)
  find_package(ament_lint_auto REQUIRED)
  set(ament_cmake_copyright_FOUND TRUE)
  set(ament_cmake_cpplint_FOUND TRUE)
  ament_lint_auto_find_test_dependencies()
endif()

ament_package()
