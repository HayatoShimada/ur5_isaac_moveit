#!/usr/bin/env python3
"""
Trajectory Bridge for Isaac Sim and MoveIt 2.
This script subscribes to the joint trajectories published by MoveIt 2
and publishes the current joint states to keep MoveIt perfectly synchronized.
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState
from trajectory_msgs.msg import JointTrajectory
from std_msgs.msg import Header
import time

class TrajectoryBridge(Node):
    def __init__(self):
        super().__init__('isaac_trajectory_bridge')

        self.joint_names = [
            'shoulder_pan_joint',
            'shoulder_lift_joint',
            'elbow_joint',
            'wrist_1_joint',
            'wrist_2_joint',
            'wrist_3_joint'
        ]
        
        # We start at the same initial pose we set in Isaac Sim
        self.current_positions = [0.0, -1.0, 0.0, -1.57, 0.0, 0.0]
        self.current_velocities = [0.0] * 6
        self.current_efforts = [0.0] * 6

        # Publisher for Joint Command to Isaac Sim
        self.joint_command_pub = self.create_publisher(JointState, '/joint_command', 10)
        
        # Subscriber for Trajectories coming from MoveIt
        self.traj_sub = self.create_subscription(
            JointTrajectory,
            '/joint_trajectory_controller/joint_trajectory',
            self.trajectory_callback,
            10
        )
        
        self.get_logger().info("Isaac Sim Trajectory Bridge started. Publishing /joint_command...")

    def trajectory_callback(self, msg: JointTrajectory):
        self.get_logger().info(f"Received trajectory with {len(msg.points)} points.")
        
        if not msg.points:
            return

        # Simple execution: we iteratively publish the points with a simple sleep
        # to approximate the trajectory execution time.
        start_time = time.time()
        
        for point in msg.points:
            # Calculate time to wait for this point
            time_from_start = point.time_from_start.sec + point.time_from_start.nanosec * 1e-9
            elapsed = time.time() - start_time
            sleep_time = time_from_start - elapsed
            
            if sleep_time > 0:
                time.sleep(sleep_time)
            
            # Send the command to Isaac Sim
            cmd_msg = JointState()
            cmd_msg.header = Header()
            cmd_msg.header.stamp = self.get_clock().now().to_msg()
            cmd_msg.name = msg.joint_names
            cmd_msg.position = point.positions
            if point.velocities:
                cmd_msg.velocity = point.velocities
            
            self.joint_command_pub.publish(cmd_msg)
            
        self.get_logger().info("Finished executing trajectory.")

def main(args=None):
    rclpy.init(args=args)
    bridge = TrajectoryBridge()
    
    try:
        rclpy.spin(bridge)
    except KeyboardInterrupt:
        pass
    finally:
        bridge.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
