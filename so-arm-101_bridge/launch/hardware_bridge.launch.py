#!/usr/bin/env python3
# Copyright 2024 SO-ARM-101 Bridge Package
# Licensed under the Apache License, Version 2.0

"""
Launch file for SO-ARM-101 Hardware Bridge Node.

This launch file starts the hardware bridge node that connects
ROS2 topics to actual motor hardware control.

Usage:
    # Basic launch (auto-find calibration)
    ros2 launch so-arm-101_bridge hardware_bridge.launch.py

    # With explicit port
    ros2 launch so-arm-101_bridge hardware_bridge.launch.py port:=/dev/ttyUSB1

    # With calibration file
    ros2 launch so-arm-101_bridge hardware_bridge.launch.py \\
        calibration_file:=/path/to/calibration.json

    # With URDF auto-update
    ros2 launch so-arm-101_bridge hardware_bridge.launch.py \\
        urdf_file:=/path/to/robot.urdf \\
        auto_update_urdf:=true

    # Full example
    ros2 launch so-arm-101_bridge hardware_bridge.launch.py \\
        port:=/dev/ttyUSB0 \\
        robot_type:=so101_follower \\
        robot_id:=main \\
        publish_rate:=100.0 \\
        enable_torque_on_start:=true
"""

import os
from pathlib import Path

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    """Generate launch description for hardware bridge."""

    # Get package share directory
    pkg_share = FindPackageShare('so-arm-101_bridge')

    # Default URDF path
    default_urdf = PathJoinSubstitution([pkg_share, 'urdf', 'so101_new_calib.urdf'])

    # Declare launch arguments
    port_arg = DeclareLaunchArgument(
        'port',
        default_value='/dev/ttyUSB0',
        description='Serial port for motor bus connection'
    )

    calibration_file_arg = DeclareLaunchArgument(
        'calibration_file',
        default_value='',
        description='Path to LeRobot calibration JSON file (auto-find if empty)'
    )

    robot_type_arg = DeclareLaunchArgument(
        'robot_type',
        default_value='so101_follower',
        description='Robot type for auto-finding calibration'
    )

    robot_id_arg = DeclareLaunchArgument(
        'robot_id',
        default_value='main',
        description='Robot ID for auto-finding calibration'
    )

    urdf_file_arg = DeclareLaunchArgument(
        'urdf_file',
        default_value='',
        description='Path to URDF file for joint limit updates'
    )

    auto_update_urdf_arg = DeclareLaunchArgument(
        'auto_update_urdf',
        default_value='true',
        description='Auto-update URDF joint limits from calibration'
    )

    publish_rate_arg = DeclareLaunchArgument(
        'publish_rate',
        default_value='50.0',
        description='Joint state publish rate in Hz'
    )

    enable_torque_arg = DeclareLaunchArgument(
        'enable_torque_on_start',
        default_value='true',
        description='Enable motor torque on startup'
    )

    # Hardware bridge node
    hardware_bridge_node = Node(
        package='so-arm-101_bridge',
        executable='hardware_bridge_node',
        name='hardware_bridge',
        output='screen',
        parameters=[{
            'port': LaunchConfiguration('port'),
            'calibration_file': LaunchConfiguration('calibration_file'),
            'robot_type': LaunchConfiguration('robot_type'),
            'robot_id': LaunchConfiguration('robot_id'),
            'urdf_file': LaunchConfiguration('urdf_file'),
            'auto_update_urdf': LaunchConfiguration('auto_update_urdf'),
            'publish_rate': LaunchConfiguration('publish_rate'),
            'enable_torque_on_start': LaunchConfiguration('enable_torque_on_start'),
        }],
        # Remap topics if needed
        # remappings=[
        #     ('/joint_states', '/so101/joint_states'),
        # ],
    )

    return LaunchDescription([
        # Arguments
        port_arg,
        calibration_file_arg,
        robot_type_arg,
        robot_id_arg,
        urdf_file_arg,
        auto_update_urdf_arg,
        publish_rate_arg,
        enable_torque_arg,
        # Nodes
        hardware_bridge_node,
    ])
