#!/usr/bin/env python3
"""
Trajectory Bridge Node for Isaac Sim.

Provides a FollowJointTrajectory action server that MoveIt2 can send plans to,
then interpolates and publishes joint commands to /joint_commands for Isaac Sim.
"""

import rclpy
from rclpy.action import ActionServer
from rclpy.node import Node
from rclpy.callback_groups import ReentrantCallbackGroup

from control_msgs.action import FollowJointTrajectory
from sensor_msgs.msg import JointState
from trajectory_msgs.msg import JointTrajectoryPoint

import time
import threading


class TrajectoryBridge(Node):
    def __init__(self):
        super().__init__("trajectory_bridge")

        self.callback_group = ReentrantCallbackGroup()

        # Publisher to Isaac Sim joint commands
        self.joint_cmd_pub = self.create_publisher(
            JointState, "/joint_commands", 10
        )

        # Subscriber to current joint states from Isaac Sim
        self.current_joint_state = None
        self.joint_state_sub = self.create_subscription(
            JointState,
            "/joint_states",
            self._joint_state_callback,
            10,
        )

        # Action server for MoveIt2
        self._action_server = ActionServer(
            self,
            FollowJointTrajectory,
            "/scaled_joint_trajectory_controller/follow_joint_trajectory",
            execute_callback=self._execute_callback,
            callback_group=self.callback_group,
        )

        self._executing = False
        self.get_logger().info("Trajectory Bridge ready. Waiting for goals...")

    def _joint_state_callback(self, msg):
        self.current_joint_state = msg

    def _execute_callback(self, goal_handle):
        """Execute the trajectory by interpolating and sending joint commands."""
        self.get_logger().info("Received trajectory goal!")
        self._executing = True

        trajectory = goal_handle.request.trajectory
        joint_names = trajectory.joint_names

        if not trajectory.points:
            self.get_logger().warn("Empty trajectory received")
            goal_handle.abort()
            result = FollowJointTrajectory.Result()
            result.error_code = FollowJointTrajectory.Result.INVALID_GOAL
            self._executing = False
            return result

        self.get_logger().info(
            f"Executing trajectory with {len(trajectory.points)} points "
            f"for joints: {joint_names}"
        )

        feedback_msg = FollowJointTrajectory.Feedback()
        start_time = self.get_clock().now()

        # Execute each trajectory point
        for i, point in enumerate(trajectory.points):
            if goal_handle.is_cancel_requested:
                goal_handle.canceled()
                self.get_logger().info("Trajectory canceled")
                self._executing = False
                result = FollowJointTrajectory.Result()
                return result

            # Wait until the right time for this point
            target_time = point.time_from_start.sec + point.time_from_start.nanosec * 1e-9
            while True:
                elapsed = (self.get_clock().now() - start_time).nanoseconds * 1e-9
                if elapsed >= target_time:
                    break
                time.sleep(0.005)  # 5ms sleep

            # Send joint command
            cmd_msg = JointState()
            cmd_msg.header.stamp = self.get_clock().now().to_msg()
            cmd_msg.name = joint_names
            cmd_msg.position = list(point.positions)
            if point.velocities:
                cmd_msg.velocity = list(point.velocities)

            self.joint_cmd_pub.publish(cmd_msg)

            # Send feedback
            feedback_msg.joint_names = joint_names
            feedback_msg.desired = point
            if self.current_joint_state:
                actual_point = JointTrajectoryPoint()
                # Map current state to trajectory joint order
                state_map = dict(
                    zip(self.current_joint_state.name, self.current_joint_state.position)
                )
                actual_point.positions = [
                    state_map.get(name, 0.0) for name in joint_names
                ]
                feedback_msg.actual = actual_point
            goal_handle.publish_feedback(feedback_msg)

            if (i + 1) % 10 == 0 or i == len(trajectory.points) - 1:
                self.get_logger().info(
                    f"  Point {i + 1}/{len(trajectory.points)} at t={target_time:.2f}s"
                )

        # Hold final position for a moment
        final_point = trajectory.points[-1]
        for _ in range(20):
            cmd_msg = JointState()
            cmd_msg.header.stamp = self.get_clock().now().to_msg()
            cmd_msg.name = joint_names
            cmd_msg.position = list(final_point.positions)
            self.joint_cmd_pub.publish(cmd_msg)
            time.sleep(0.05)

        goal_handle.succeed()
        self.get_logger().info("Trajectory execution completed!")

        result = FollowJointTrajectory.Result()
        result.error_code = FollowJointTrajectory.Result.SUCCESSFUL
        self._executing = False
        return result


def main(args=None):
    rclpy.init(args=args)
    node = TrajectoryBridge()
    executor = rclpy.executors.MultiThreadedExecutor()
    executor.add_node(node)
    try:
        executor.spin()
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
