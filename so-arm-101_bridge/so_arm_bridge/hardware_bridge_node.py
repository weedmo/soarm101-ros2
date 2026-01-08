#!/usr/bin/env python3
# Copyright 2024 SO-ARM-101 Bridge Package
# Licensed under the Apache License, Version 2.0

"""
SO-ARM-101 Hardware Bridge Node (ROS2)

This node bridges ROS2 topics to actual hardware control via FeetechMotorsBus.
It reads calibration data from LeRobot calibration files and can optionally
update the URDF joint limits automatically.

Features:
- Real-time motor control via /joint_states/command topic
- Joint state publishing to /joint_states topic
- Trajectory command support via /joint_trajectory/command
- Automatic calibration loading from LeRobot JSON files
- Optional URDF joint limit auto-update

Topics:
    Published:
        /joint_states (sensor_msgs/JointState) - Current joint states in radians

    Subscribed:
        /joint_states/command (sensor_msgs/JointState) - Position commands in radians
        /joint_trajectory/command (trajectory_msgs/JointTrajectory) - Trajectory commands

Parameters:
    port (str): Serial port for motor bus (default: "/dev/ttyUSB0")
    calibration_file (str): Path to LeRobot calibration JSON (optional)
    robot_type (str): Robot type for auto-finding calibration (default: "so101_follower")
    robot_id (str): Robot ID for auto-finding calibration (default: "main")
    urdf_file (str): Path to URDF file for limit updates (optional)
    auto_update_urdf (bool): Auto-update URDF limits from calibration (default: true)
    publish_rate (float): Joint state publish rate in Hz (default: 50.0)
"""

import logging
import threading
import time
from pathlib import Path
from typing import Dict, Optional

import rclpy
from rclpy.node import Node
from rclpy.callback_groups import ReentrantCallbackGroup
from sensor_msgs.msg import JointState
from trajectory_msgs.msg import JointTrajectory

from .motors import Motor, MotorCalibration, MotorNormMode
from .motors.feetech import FeetechMotorsBus
from .calibration import (
    CalibrationLoader,
    URDFLimitUpdater,
    raw_to_radians,
    radians_to_raw,
    RESOLUTION_STS3215,
)
from .calibration.calibration_loader import MotorCalibrationData

logger = logging.getLogger(__name__)


class HardwareBridgeNode(Node):
    """
    ROS2 Node that bridges topics to hardware motor control.

    This node connects to the SO-ARM-101 motor bus and provides
    real-time control via ROS2 topics.
    """

    # Default SO-101 joint configuration
    DEFAULT_JOINTS = {
        "shoulder_pan": {"id": 1, "norm_mode": MotorNormMode.RANGE_M100_100},
        "shoulder_lift": {"id": 2, "norm_mode": MotorNormMode.RANGE_M100_100},
        "elbow_flex": {"id": 3, "norm_mode": MotorNormMode.RANGE_M100_100},
        "wrist_flex": {"id": 4, "norm_mode": MotorNormMode.RANGE_M100_100},
        "wrist_roll": {"id": 5, "norm_mode": MotorNormMode.RANGE_M100_100},
        "gripper": {"id": 6, "norm_mode": MotorNormMode.RANGE_0_100},
    }

    def __init__(self):
        super().__init__('hardware_bridge')

        # Declare parameters
        self.declare_parameter('port', '/dev/ttyUSB0')
        self.declare_parameter('calibration_file', '')
        self.declare_parameter('robot_type', 'so101_follower')
        self.declare_parameter('robot_id', 'main')
        self.declare_parameter('urdf_file', '')
        self.declare_parameter('auto_update_urdf', True)
        self.declare_parameter('publish_rate', 50.0)
        self.declare_parameter('enable_torque_on_start', True)

        # Get parameters
        self.port = self.get_parameter('port').value
        self.calibration_file = self.get_parameter('calibration_file').value
        self.robot_type = self.get_parameter('robot_type').value
        self.robot_id = self.get_parameter('robot_id').value
        self.urdf_file = self.get_parameter('urdf_file').value
        self.auto_update_urdf = self.get_parameter('auto_update_urdf').value
        self.publish_rate = self.get_parameter('publish_rate').value
        self.enable_torque_on_start = self.get_parameter('enable_torque_on_start').value

        # Joint names
        self.joint_names = list(self.DEFAULT_JOINTS.keys())

        # State variables
        self.calibration: Dict[str, MotorCalibrationData] = {}
        self.motor_bus: Optional[FeetechMotorsBus] = None
        self.is_hardware_connected = False
        self._lock = threading.Lock()

        # Callback groups for parallel execution
        self.cb_group = ReentrantCallbackGroup()

        # Publishers
        self.joint_state_pub = self.create_publisher(
            JointState,
            '/joint_states',
            10
        )

        # Subscribers
        self.joint_cmd_sub = self.create_subscription(
            JointState,
            '/joint_states/command',
            self.joint_command_callback,
            10,
            callback_group=self.cb_group
        )

        self.trajectory_cmd_sub = self.create_subscription(
            JointTrajectory,
            '/joint_trajectory/command',
            self.trajectory_command_callback,
            10,
            callback_group=self.cb_group
        )

        # Initialize hardware
        self._initialize_hardware()

        # Timer for publishing joint states
        timer_period = 1.0 / self.publish_rate
        self.timer = self.create_timer(
            timer_period,
            self.publish_joint_states,
            callback_group=self.cb_group
        )

        self.get_logger().info(f'Hardware Bridge Node started')
        self.get_logger().info(f'  Port: {self.port}')
        self.get_logger().info(f'  Publish rate: {self.publish_rate} Hz')
        self.get_logger().info(f'  Hardware connected: {self.is_hardware_connected}')

    def _initialize_hardware(self) -> None:
        """Initialize hardware connection and load calibration."""
        # Load calibration
        self._load_calibration()

        # Update URDF if requested
        if self.auto_update_urdf and self.urdf_file and self.calibration:
            self._update_urdf_limits()

        # Connect to hardware
        self._connect_hardware()

    def _load_calibration(self) -> None:
        """Load calibration from file or find default."""
        calib_path = None

        # Try explicit calibration file first
        if self.calibration_file:
            calib_path = Path(self.calibration_file)
            if not calib_path.is_file():
                self.get_logger().warn(f'Calibration file not found: {self.calibration_file}')
                calib_path = None

        # Try to find default calibration
        if calib_path is None:
            calib_path = CalibrationLoader.find_calibration_file(
                self.robot_type,
                self.robot_id
            )

        # Load calibration if found
        if calib_path:
            try:
                self.calibration = CalibrationLoader.load_calibration(calib_path)
                self.get_logger().info(f'Loaded calibration from: {calib_path}')
                self.get_logger().info(f'  Joints: {list(self.calibration.keys())}')
            except Exception as e:
                self.get_logger().error(f'Failed to load calibration: {e}')
                self.calibration = {}
        else:
            self.get_logger().warn('No calibration file found. Using default motor ranges.')

    def _update_urdf_limits(self) -> None:
        """Update URDF joint limits from calibration."""
        if not self.urdf_file or not self.calibration:
            return

        try:
            urdf_path = Path(self.urdf_file)
            if not urdf_path.is_file():
                self.get_logger().warn(f'URDF file not found: {self.urdf_file}')
                return

            updater = URDFLimitUpdater(urdf_path)
            updated = updater.update_joint_limits(self.calibration)

            # Save to same file or a calibrated version
            output_path = urdf_path.parent / f"{urdf_path.stem}_calibrated.urdf"
            updater.save(output_path)

            self.get_logger().info(f'Updated URDF joint limits: {output_path}')
            self.get_logger().info(f'  Updated joints: {list(updated.keys())}')

        except Exception as e:
            self.get_logger().error(f'Failed to update URDF: {e}')

    def _connect_hardware(self) -> None:
        """Connect to motor hardware."""
        try:
            # Create motor definitions
            motors = {}
            for joint_name, config in self.DEFAULT_JOINTS.items():
                motors[joint_name] = Motor(
                    id=config["id"],
                    model="sts3215",
                    norm_mode=config["norm_mode"]
                )

            # Convert calibration data to MotorCalibration format
            motor_calibration = None
            if self.calibration:
                motor_calibration = {}
                for joint_name, calib_data in self.calibration.items():
                    if joint_name in motors:
                        motor_calibration[joint_name] = MotorCalibration(
                            id=calib_data.id,
                            drive_mode=calib_data.drive_mode,
                            homing_offset=calib_data.homing_offset,
                            range_min=calib_data.range_min,
                            range_max=calib_data.range_max,
                        )

            # Create motor bus
            self.motor_bus = FeetechMotorsBus(
                port=self.port,
                motors=motors,
                calibration=motor_calibration
            )

            # Connect
            self.motor_bus.connect()
            self.is_hardware_connected = True

            # Enable torque if requested
            if self.enable_torque_on_start:
                self.motor_bus.enable_torque()
                self.get_logger().info('Torque enabled on all motors')

            self.get_logger().info(f'Connected to hardware on {self.port}')

        except Exception as e:
            self.get_logger().error(f'Failed to connect to hardware: {e}')
            self.is_hardware_connected = False
            self.motor_bus = None

    def publish_joint_states(self) -> None:
        """Read motor positions and publish joint states."""
        if not self.is_hardware_connected or self.motor_bus is None:
            return

        try:
            with self._lock:
                # Read raw positions from motors (without normalization for direct encoder values)
                positions_raw = self.motor_bus.sync_read("Present_Position", normalize=False)
                velocities_raw = self.motor_bus.sync_read("Present_Velocity", normalize=False)

            # Convert to radians for ROS2
            positions_rad = []
            velocities_rad = []

            for joint_name in self.joint_names:
                if joint_name in positions_raw:
                    raw_pos = positions_raw[joint_name]
                    raw_vel = velocities_raw.get(joint_name, 0)

                    # Get homing offset from calibration
                    homing_offset = 0
                    if joint_name in self.calibration:
                        homing_offset = self.calibration[joint_name].homing_offset

                    # Convert to radians
                    pos_rad = raw_to_radians(raw_pos, RESOLUTION_STS3215, homing_offset)
                    vel_rad = raw_vel * (2.0 * 3.14159 / RESOLUTION_STS3215)  # Simple velocity conversion

                    positions_rad.append(pos_rad)
                    velocities_rad.append(vel_rad)
                else:
                    positions_rad.append(0.0)
                    velocities_rad.append(0.0)

            # Create and publish message
            msg = JointState()
            msg.header.stamp = self.get_clock().now().to_msg()
            msg.name = self.joint_names
            msg.position = positions_rad
            msg.velocity = velocities_rad
            msg.effort = [0.0] * len(self.joint_names)  # Not reading effort

            self.joint_state_pub.publish(msg)

        except Exception as e:
            self.get_logger().error(f'Error reading motor states: {e}', throttle_duration_sec=1.0)

    def joint_command_callback(self, msg: JointState) -> None:
        """
        Handle joint position commands.

        Args:
            msg: JointState message with target positions in radians
        """
        if not self.is_hardware_connected or self.motor_bus is None:
            self.get_logger().warn('Hardware not connected, ignoring command', throttle_duration_sec=1.0)
            return

        try:
            # Convert radians to raw encoder values
            goal_positions = {}

            for i, joint_name in enumerate(msg.name):
                if joint_name not in self.joint_names:
                    continue

                if i >= len(msg.position):
                    continue

                rad = msg.position[i]

                # Get homing offset from calibration
                homing_offset = 0
                if joint_name in self.calibration:
                    homing_offset = self.calibration[joint_name].homing_offset

                # Convert to raw encoder value
                raw = radians_to_raw(rad, RESOLUTION_STS3215, homing_offset)
                goal_positions[joint_name] = raw

            if goal_positions:
                with self._lock:
                    # Write to motors (without normalization)
                    self.motor_bus.sync_write("Goal_Position", goal_positions, normalize=False)

                self.get_logger().debug(f'Sent command: {goal_positions}')

        except Exception as e:
            self.get_logger().error(f'Error sending command: {e}')

    def trajectory_command_callback(self, msg: JointTrajectory) -> None:
        """
        Handle trajectory commands.

        Currently executes to the final point only.
        Full trajectory interpolation can be added later.

        Args:
            msg: JointTrajectory message
        """
        if not msg.points:
            self.get_logger().warn('Empty trajectory received')
            return

        # Convert last point to JointState and send
        last_point = msg.points[-1]

        joint_state = JointState()
        joint_state.name = list(msg.joint_names)
        joint_state.position = list(last_point.positions)

        self.get_logger().info(f'Executing trajectory to final point ({len(msg.points)} points)')
        self.joint_command_callback(joint_state)

    def enable_torque(self) -> None:
        """Enable torque on all motors."""
        if self.motor_bus and self.is_hardware_connected:
            with self._lock:
                self.motor_bus.enable_torque()
            self.get_logger().info('Torque enabled')

    def disable_torque(self) -> None:
        """Disable torque on all motors."""
        if self.motor_bus and self.is_hardware_connected:
            with self._lock:
                self.motor_bus.disable_torque()
            self.get_logger().info('Torque disabled')

    def destroy_node(self) -> None:
        """Clean up on node shutdown."""
        self.get_logger().info('Shutting down Hardware Bridge Node...')

        # Disable torque and disconnect
        if self.motor_bus and self.is_hardware_connected:
            try:
                self.motor_bus.disconnect(disable_torque=True)
                self.get_logger().info('Disconnected from hardware')
            except Exception as e:
                self.get_logger().error(f'Error during disconnect: {e}')

        super().destroy_node()


def main(args=None):
    """Main entry point."""
    rclpy.init(args=args)

    node = HardwareBridgeNode()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
