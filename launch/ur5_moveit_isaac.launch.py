"""Launch MoveIt2 for UR5 with Isaac Sim ROS2 Bridge.

Uses the existing ur_moveit_config launch file and adds:
- FastRTPS profile for cross-container DDS communication
- Trajectory bridge node for Isaac Sim joint command conversion
- Configured for simulation time

Usage:
    # First set the FastRTPS profile:
    export FASTRTPS_DEFAULT_PROFILES_FILE=$(ros2 pkg prefix ur5_isaac_moveit)/share/ur5_isaac_moveit/config/fastrtps_profile.xml
    export RMW_IMPLEMENTATION=rmw_fastrtps_cpp

    # Then launch:
    ros2 launch ur5_isaac_moveit ur5_moveit_isaac.launch.py
"""

import os

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, SetEnvironmentVariable
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    # Package paths
    ur5_isaac_share = get_package_share_directory("ur5_isaac_moveit")
    ur_moveit_config_share = get_package_share_directory("ur_moveit_config")

    # FastRTPS profile for UDP-only transport (required for Isaac Sim Docker)
    fastrtps_profile = os.path.join(ur5_isaac_share, "config", "fastrtps_profile.xml")

    # Include the standard ur_moveit_config launch
    ur_moveit_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(ur_moveit_config_share, "launch", "ur_moveit.launch.py")
        ),
        launch_arguments={
            "ur_type": "ur5",
            "use_sim_time": "false",
            "launch_rviz": "true",
            "launch_servo": "false",
        }.items(),
    )

    # Trajectory bridge: FollowJointTrajectory action -> /joint_commands topic
    trajectory_bridge_node = Node(
        package="ur5_isaac_moveit",
        executable="trajectory_bridge.py",
        name="trajectory_bridge",
        output="screen",
    )

    return LaunchDescription([
        # Set FastRTPS profile for DDS communication with Isaac Sim Docker
        SetEnvironmentVariable("FASTRTPS_DEFAULT_PROFILES_FILE", fastrtps_profile),
        SetEnvironmentVariable("RMW_IMPLEMENTATION", "rmw_fastrtps_cpp"),

        ur_moveit_launch,
        trajectory_bridge_node,
    ])
