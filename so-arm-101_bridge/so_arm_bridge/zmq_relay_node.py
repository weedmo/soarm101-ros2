#!/usr/bin/env python3
"""
ZeroMQ to ROS2 Relay Node
Receives messages from ZeroMQ (conda environment) and publishes to ROS2 topics
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
from builtin_interfaces.msg import Duration
import zmq
import json
import threading
import math


class ZMQRelayNode(Node):
    """Relay ZeroMQ messages to ROS2 topics"""

    def __init__(self):
        super().__init__('zmq_relay_node')

        # Declare parameters
        self.declare_parameter('zmq_host', 'localhost')
        self.declare_parameter('zmq_port', 5555)

        # Get parameters
        self.zmq_host = self.get_parameter('zmq_host').value
        self.zmq_port = self.get_parameter('zmq_port').value

        # ROS2 Publishers
        self.joint_state_pub = self.create_publisher(
            JointState,
            '/joint_states/command',
            10
        )

        self.joint_trajectory_pub = self.create_publisher(
            JointTrajectory,
            '/joint_trajectory/command',
            10
        )

        # ZeroMQ setup
        self.context = zmq.Context()
        self.socket = self.context.socket(zmq.SUB)
        self.address = f"tcp://{self.zmq_host}:{self.zmq_port}"
        self.socket.connect(self.address)
        self.socket.setsockopt_string(zmq.SUBSCRIBE, '')

        self.get_logger().info(f'ZMQ Relay connected to {self.address}')
        self.get_logger().info('Relaying ZeroMQ messages to ROS2 topics')

        # Start ZeroMQ listener thread
        self.running = True
        self.zmq_thread = threading.Thread(target=self.zmq_listener, daemon=True)
        self.zmq_thread.start()

    def zmq_listener(self):
        """Listen for ZeroMQ messages in a separate thread"""
        while self.running:
            try:
                # Non-blocking receive with timeout
                if self.socket.poll(timeout=100):
                    message = self.socket.recv_json()
                    self.process_message(message)
            except zmq.ZMQError as e:
                self.get_logger().error(f'ZMQ Error: {e}')
            except Exception as e:
                self.get_logger().error(f'Error processing message: {e}')

    def process_message(self, message: dict):
        """Process received ZeroMQ message and publish to ROS2"""
        msg_type = message.get('type')

        if msg_type == 'joint_command':
            self.publish_joint_command(message)
        elif msg_type == 'trajectory':
            self.publish_trajectory(message)
        else:
            self.get_logger().warn(f'Unknown message type: {msg_type}')

    def publish_joint_command(self, message: dict):
        """Publish joint command to ROS2"""
        positions = message.get('positions', {})

        msg = JointState()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.name = list(positions.keys())
        msg.position = list(positions.values())

        self.joint_state_pub.publish(msg)
        self.get_logger().info(f'Relayed joint command: {msg.name}')

    def publish_trajectory(self, message: dict):
        """Publish trajectory to ROS2"""
        trajectory_data = message.get('trajectory', [])
        joint_names = message.get('joint_names', [])

        msg = JointTrajectory()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.joint_names = joint_names

        for point_data in trajectory_data:
            point = JointTrajectoryPoint()

            # Get positions for all joints
            positions_dict = point_data.get('positions', {})
            point.positions = [positions_dict.get(name, 0.0) for name in joint_names]

            # Set time
            time_from_start = point_data.get('time_from_start', 0.0)
            point.time_from_start = Duration(sec=int(time_from_start),
                                             nanosec=int((time_from_start % 1) * 1e9))

            msg.points.append(point)

        self.joint_trajectory_pub.publish(msg)
        self.get_logger().info(f'Relayed trajectory with {len(msg.points)} points')

    def destroy_node(self):
        """Clean up resources"""
        self.running = False
        if self.zmq_thread.is_alive():
            self.zmq_thread.join(timeout=1.0)
        self.socket.close()
        self.context.term()
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = ZMQRelayNode()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
