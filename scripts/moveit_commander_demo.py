#!/usr/bin/env python3
"""
MoveIt2 Demo: Move UR5 to predefined poses via Isaac Sim.

Usage:
    ros2 run ur5_isaac_moveit moveit_commander_demo.py
"""

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Pose, PoseStamped
from moveit_msgs.action import MoveGroup
from moveit_msgs.msg import (
    Constraints,
    MoveItErrorCodes,
    MotionPlanRequest,
    PlanningOptions,
    RobotState,
)
from rclpy.action import ActionClient
import time
import sys


class MoveItDemo(Node):
    def __init__(self):
        super().__init__("moveit_demo")
        self._action_client = ActionClient(self, MoveGroup, "move_action")
        self.get_logger().info("Waiting for MoveGroup action server...")
        self._action_client.wait_for_server()
        self.get_logger().info("Connected to MoveGroup!")

    def send_goal_pose(self, x, y, z, qx=0.0, qy=0.707, qz=0.0, qw=0.707):
        """Send a target pose to MoveGroup."""
        goal_msg = MoveGroup.Goal()

        # Motion plan request
        request = MotionPlanRequest()
        request.group_name = "ur_manipulator"
        request.num_planning_attempts = 10
        request.allowed_planning_time = 5.0

        # Target pose constraint
        pose_stamped = PoseStamped()
        pose_stamped.header.frame_id = "base_link"
        pose_stamped.header.stamp = self.get_clock().now().to_msg()
        pose_stamped.pose.position.x = x
        pose_stamped.pose.position.y = y
        pose_stamped.pose.position.z = z
        pose_stamped.pose.orientation.x = qx
        pose_stamped.pose.orientation.y = qy
        pose_stamped.pose.orientation.z = qz
        pose_stamped.pose.orientation.w = qw

        from moveit_msgs.msg import PositionConstraint, OrientationConstraint
        from shape_msgs.msg import SolidPrimitive

        # Position constraint
        pos_constraint = PositionConstraint()
        pos_constraint.header = pose_stamped.header
        pos_constraint.link_name = "tool0"
        pos_constraint.target_point_offset.x = 0.0
        pos_constraint.target_point_offset.y = 0.0
        pos_constraint.target_point_offset.z = 0.0

        primitive = SolidPrimitive()
        primitive.type = SolidPrimitive.SPHERE
        primitive.dimensions = [0.01]  # tolerance
        pos_constraint.constraint_region.primitives.append(primitive)
        pos_constraint.constraint_region.primitive_poses.append(pose_stamped.pose)
        pos_constraint.weight = 1.0

        # Orientation constraint
        orient_constraint = OrientationConstraint()
        orient_constraint.header = pose_stamped.header
        orient_constraint.link_name = "tool0"
        orient_constraint.orientation = pose_stamped.pose.orientation
        orient_constraint.absolute_x_axis_tolerance = 0.01
        orient_constraint.absolute_y_axis_tolerance = 0.01
        orient_constraint.absolute_z_axis_tolerance = 0.01
        orient_constraint.weight = 1.0

        constraints = Constraints()
        constraints.position_constraints.append(pos_constraint)
        constraints.orientation_constraints.append(orient_constraint)
        request.goal_constraints.append(constraints)

        goal_msg.request = request
        goal_msg.planning_options.plan_only = False
        goal_msg.planning_options.replan = True
        goal_msg.planning_options.replan_attempts = 3

        self.get_logger().info(f"Sending goal: x={x}, y={y}, z={z}")
        future = self._action_client.send_goal_async(goal_msg)
        rclpy.spin_until_future_complete(self, future)

        goal_handle = future.result()
        if not goal_handle.accepted:
            self.get_logger().error("Goal was rejected!")
            return False

        self.get_logger().info("Goal accepted, executing...")
        result_future = goal_handle.get_result_async()
        rclpy.spin_until_future_complete(self, result_future)

        result = result_future.result().result
        if result.error_code.val == MoveItErrorCodes.SUCCESS:
            self.get_logger().info("Motion executed successfully!")
            return True
        else:
            self.get_logger().error(f"Motion failed with error code: {result.error_code.val}")
            return False


def main(args=None):
    rclpy.init(args=args)
    demo = MoveItDemo()

    # Define some target poses for UR5
    poses = [
        {"name": "Home", "x": 0.4, "y": 0.0, "z": 0.4},
        {"name": "Left", "x": 0.3, "y": 0.3, "z": 0.3},
        {"name": "Right", "x": 0.3, "y": -0.3, "z": 0.3},
        {"name": "Up", "x": 0.2, "y": 0.0, "z": 0.6},
    ]

    for pose in poses:
        demo.get_logger().info(f"\n--- Moving to: {pose['name']} ---")
        success = demo.send_goal_pose(pose["x"], pose["y"], pose["z"])
        if not success:
            demo.get_logger().warn(f"Failed to reach {pose['name']}, continuing...")
        time.sleep(1.0)

    demo.get_logger().info("\nDemo complete!")
    demo.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
