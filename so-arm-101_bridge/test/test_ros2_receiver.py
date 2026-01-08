#!/usr/bin/env python3
"""
Test script to verify ROS2 is receiving messages from conda publisher
Run this in your ROS2 environment
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState
from trajectory_msgs.msg import JointTrajectory
import time


class TestReceiverNode(Node):
    """Node to test receiving messages from the relay"""

    def __init__(self):
        super().__init__('test_receiver_node')

        self.joint_state_received = False
        self.trajectory_received = False
        self.message_count = 0

        # Subscribe to command topics
        self.joint_state_sub = self.create_subscription(
            JointState,
            '/joint_states/command',
            self.joint_state_callback,
            10
        )

        self.trajectory_sub = self.create_subscription(
            JointTrajectory,
            '/joint_trajectory/command',
            self.trajectory_callback,
            10
        )

        # Subscribe to state topics
        self.state_sub = self.create_subscription(
            JointState,
            '/joint_states',
            self.state_callback,
            10
        )

        self.get_logger().info('Test Receiver Node started')
        self.get_logger().info('Listening for messages...')

    def joint_state_callback(self, msg: JointState):
        """Handle joint state command"""
        self.joint_state_received = True
        self.message_count += 1

        positions_str = ', '.join([f'{name}={pos:.3f}' for name, pos in zip(msg.name, msg.position)])
        self.get_logger().info(f'✓ Received joint_states/command #{self.message_count}')
        self.get_logger().info(f'  Joints: {positions_str}')

    def trajectory_callback(self, msg: JointTrajectory):
        """Handle trajectory command"""
        self.trajectory_received = True
        self.message_count += 1

        self.get_logger().info(f'✓ Received joint_trajectory/command #{self.message_count}')
        self.get_logger().info(f'  Joints: {msg.joint_names}')
        self.get_logger().info(f'  Points: {len(msg.points)}')

    def state_callback(self, msg: JointState):
        """Handle joint state (from bridge)"""
        # Only log periodically to avoid spam
        pass


def main():
    print("""
╔═══════════════════════════════════════════════════╗
║   ROS2 Test Receiver                              ║
║   Listening for messages from conda publisher     ║
╚═══════════════════════════════════════════════════╝

Instructions:
1. Make sure ZMQ relay node is running:
   ros2 run so-arm-101_bridge zmq_relay_node

2. In your conda environment, run:
   python test_conda_publisher.py

3. Watch this terminal for received messages

Press Ctrl+C to exit
""")

    rclpy.init()
    node = TestReceiverNode()

    try:
        # Spin for 30 seconds or until messages received
        start_time = time.time()
        timeout = 60.0

        while rclpy.ok() and (time.time() - start_time) < timeout:
            rclpy.spin_once(node, timeout_sec=0.1)

            # Check if we've received messages
            if node.message_count > 0:
                if time.time() - start_time > 5:  # Wait at least 5 seconds
                    break

        # Summary
        print("\n" + "="*50)
        print("TEST SUMMARY")
        print("="*50)
        print(f"Messages received: {node.message_count}")
        print(f"Joint states: {'✓' if node.joint_state_received else '✗'}")
        print(f"Trajectories: {'✓' if node.trajectory_received else '✗'}")

        if node.message_count > 0:
            print("\n🎉 Communication working!")
        else:
            print("\n⚠️  No messages received. Check:")
            print("  1. Is ZMQ relay node running?")
            print("  2. Is conda publisher sending?")
            print("  3. Check firewall settings")

    except KeyboardInterrupt:
        print("\nStopped by user")
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
