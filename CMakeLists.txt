cmake_minimum_required(VERSION 3.8)
project(ur5_isaac_moveit)

find_package(ament_cmake REQUIRED)

install(DIRECTORY config launch scripts
  DESTINATION share/${PROJECT_NAME}
)

install(PROGRAMS
  scripts/trajectory_bridge.py
  scripts/moveit_commander_demo.py
  DESTINATION lib/${PROJECT_NAME}
)

ament_package()
