#!/usr/bin/env python3
"""
SO-ARM-101 Python Bridge Node (ROS2)
Control the robot arm using rclpy
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
from builtin_interfaces.msg import Duration
import math


class SO101PythonBridge(Node):
    """Python bridge node for SO-ARM-101 robot control"""

    def __init__(self):
        super().__init__('so101_python_bridge')

        # Declare parameters
        self.declare_parameter('publish_rate', 50.0)
        self.declare_parameter('robot_name', 'so101')

        # Get parameters
        self.publish_rate = self.get_parameter('publish_rate').value
        self.robot_name = self.get_parameter('robot_name').value

        # Joint names for SO-101
        self.joint_names = [
            'shoulder_pan',
            'shoulder_lift',
            'elbow_flex',
            'wrist_flex',
            'wrist_roll',
            'gripper'
        ]

        # Initialize joint states
        self.current_positions = [0.0] * len(self.joint_names)
        self.target_positions = [0.0] * len(self.joint_names)
        self.velocities = [0.0] * len(self.joint_names)
        self.efforts = [0.0] * len(self.joint_names)

        # Publishers
        self.joint_state_pub = self.create_publisher(
            JointState,
            '/joint_states',
            10
        )

        self.joint_trajectory_pub = self.create_publisher(
            JointTrajectory,
            '/joint_trajectory',
            10
        )

        # Subscribers
        self.joint_state_cmd_sub = self.create_subscription(
            JointState,
            '/joint_states/command',
            self.joint_state_command_callback,
            10
        )

        self.joint_trajectory_cmd_sub = self.create_subscription(
            JointTrajectory,
            '/joint_trajectory/command',
            self.joint_trajectory_command_callback,
            10
        )

        # Timer for publishing
        timer_period = 1.0 / self.publish_rate
        self.timer = self.create_timer(timer_period, self.publish_joint_states)

        self.get_logger().info(f'SO-101 Python Bridge started with {len(self.joint_names)} joints')
        self.get_logger().info(f'Publishing at {self.publish_rate} Hz')

    def publish_joint_states(self):
        """Publish current joint states"""
        # Simple interpolation towards target
        for i in range(len(self.current_positions)):
            error = self.target_positions[i] - self.current_positions[i]
            self.current_positions[i] += error * 0.1

        # Create and publish message
        msg = JointState()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.name = self.joint_names
        msg.position = self.current_positions
        msg.velocity = self.velocities
        msg.effort = self.efforts

        self.joint_state_pub.publish(msg)

    def joint_state_command_callback(self, msg: JointState):
        """Handle joint state commands"""
        self.get_logger().debug(f'Received joint_states/command: {msg.name}')

        # Update target positions
        for i, name in enumerate(msg.name):
            if name in self.joint_names:
                idx = self.joint_names.index(name)
                if i < len(msg.position):
                    self.target_positions[idx] = msg.position[i]
                    self.get_logger().debug(f'Set {name} target to {msg.position[i]:.3f}')

    def joint_trajectory_command_callback(self, msg: JointTrajectory):
        """Handle joint trajectory commands"""
        self.get_logger().info(f'Received trajectory with {len(msg.points)} points')

        if not msg.points:
            self.get_logger().warn('Empty trajectory received')
            return

        # For simplicity, move to the last point
        last_point = msg.points[-1]

        for i, name in enumerate(msg.joint_names):
            if name in self.joint_names:
                idx = self.joint_names.index(name)
                if i < len(last_point.positions):
                    self.target_positions[idx] = last_point.positions[i]

        # Echo the trajectory
        self.joint_trajectory_pub.publish(msg)

    def set_joint_positions(self, positions: dict):
        """
        Programmatically set joint positions

        Args:
            positions: Dictionary of {joint_name: position_rad}
        """
        for name, pos in positions.items():
            if name in self.joint_names:
                idx = self.joint_names.index(name)
                self.target_positions[idx] = pos
                self.get_logger().info(f'Set {name} to {pos:.3f} rad')

    def set_joint_positions_degrees(self, positions: dict):
        """
        Set joint positions in degrees

        Args:
            positions: Dictionary of {joint_name: position_deg}
        """
        rad_positions = {name: math.radians(deg) for name, deg in positions.items()}
        self.set_joint_positions(rad_positions)

    def move_to_home(self):
        """Move all joints to home position (0)"""
        self.get_logger().info('Moving to home position')
        self.target_positions = [0.0] * len(self.joint_names)

    def get_current_positions(self) -> dict:
        """Get current joint positions as dictionary"""
        return {name: pos for name, pos in zip(self.joint_names, self.current_positions)}


def main(args=None):
    rclpy.init(args=args)
    node = SO101PythonBridge()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
