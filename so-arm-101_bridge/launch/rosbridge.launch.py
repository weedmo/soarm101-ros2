#!/usr/bin/env python3
# Copyright 2024 SO-ARM-101 Bridge Package
# Licensed under the Apache License, Version 2.0

"""
Launch file for SO-ARM-101 with rosbridge WebSocket server.

This launch file starts:
1. rosbridge_server (WebSocket server for external clients)
2. hardware_bridge_node (ROS2 topics <-> motor hardware)

This enables control of the SO-ARM-101 robot from any roslibpy client
(Python, JavaScript, etc.) without requiring a local ROS installation.

Usage:
    # Basic launch (uses default settings)
    ros2 launch so-arm-101_bridge rosbridge.launch.py

    # With custom rosbridge port
    ros2 launch so-arm-101_bridge rosbridge.launch.py rosbridge_port:=9091

    # With explicit hardware port
    ros2 launch so-arm-101_bridge rosbridge.launch.py port:=/dev/ttyUSB1

    # Full example
    ros2 launch so-arm-101_bridge rosbridge.launch.py \\
        port:=/dev/ttyUSB0 \\
        robot_type:=so101_follower \\
        robot_id:=main \\
        rosbridge_port:=9090 \\
        publish_rate:=100.0

Client connection (from any Python environment):
    from so_arm_bridge.roslib_client import SO101RoslibClient
    client = SO101RoslibClient(host='localhost', port=9090)
    client.connect()
    client.publish_joint_command({'shoulder_pan': 30}, use_degrees=True)
"""

import os
from pathlib import Path

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    """Generate launch description for rosbridge + hardware bridge."""

    # Get package share directories
    pkg_share = FindPackageShare('so-arm-101_bridge')

    # ========== rosbridge Arguments ==========
    rosbridge_port_arg = DeclareLaunchArgument(
        'rosbridge_port',
        default_value='9090',
        description='WebSocket port for rosbridge server'
    )

    rosbridge_address_arg = DeclareLaunchArgument(
        'rosbridge_address',
        default_value='',
        description='Address to bind rosbridge (empty = all interfaces)'
    )

    # ========== Hardware Bridge Arguments ==========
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

    # ========== rosbridge Server Node ==========
    # Using rosbridge_server package
    rosbridge_node = Node(
        package='rosbridge_server',
        executable='rosbridge_websocket',
        name='rosbridge_websocket',
        output='screen',
        parameters=[{
            'port': LaunchConfiguration('rosbridge_port'),
            'address': LaunchConfiguration('rosbridge_address'),
            'retry_startup_delay': 5.0,
            'fragment_timeout': 600,
            'delay_between_messages': 0,
            'max_message_size': 10000000,
            'unregister_timeout': 10.0,
        }]
    )

    # ========== Hardware Bridge Node ==========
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
        }]
    )

    return LaunchDescription([
        # rosbridge arguments
        rosbridge_port_arg,
        rosbridge_address_arg,
        # Hardware bridge arguments
        port_arg,
        calibration_file_arg,
        robot_type_arg,
        robot_id_arg,
        urdf_file_arg,
        auto_update_urdf_arg,
        publish_rate_arg,
        enable_torque_arg,
        # Nodes
        rosbridge_node,
        hardware_bridge_node,
    ])
