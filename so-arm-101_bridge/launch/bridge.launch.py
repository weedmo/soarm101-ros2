"""
Full System Launch File
Launches both the Python bridge and ZMQ relay for cross-environment communication
"""

import os
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    # Declare launch arguments
    publish_rate_arg = DeclareLaunchArgument(
        'publish_rate',
        default_value='50.0',
        description='Rate at which to publish joint states (Hz)'
    )

    zmq_host_arg = DeclareLaunchArgument(
        'zmq_host',
        default_value='localhost',
        description='ZeroMQ host for relay'
    )

    zmq_port_arg = DeclareLaunchArgument(
        'zmq_port',
        default_value='5555',
        description='ZeroMQ port for relay'
    )

    # Python bridge node
    python_bridge_node = Node(
        package='so-arm-101_bridge',
        executable='python_bridge_node',
        name='so101_python_bridge',
        output='screen',
        parameters=[{
            'publish_rate': LaunchConfiguration('publish_rate'),
        }]
    )

    # ZMQ relay node
    zmq_relay_node = Node(
        package='so-arm-101_bridge',
        executable='zmq_relay_node',
        name='zmq_relay_node',
        output='screen',
        parameters=[{
            'zmq_host': LaunchConfiguration('zmq_host'),
            'zmq_port': LaunchConfiguration('zmq_port'),
        }]
    )

    return LaunchDescription([
        publish_rate_arg,
        zmq_host_arg,
        zmq_port_arg,
        python_bridge_node,
        zmq_relay_node,
    ])
