#!/usr/bin/env python3
"""
roslibpy-based Client for SO-ARM-101 Robot Control

This module provides a client that communicates with ROS2 via rosbridge WebSocket,
enabling control of the SO-ARM-101 robot from any Python environment without
requiring a local ROS installation.

Usage:
    from so_arm_bridge.roslib_client import SO101RoslibClient

    client = SO101RoslibClient(host='localhost', port=9090)
    client.connect()
    client.publish_joint_command({'shoulder_pan': 30}, use_degrees=True)
    client.disconnect()
"""

import math
import time
import threading
from typing import Dict, List, Optional, Callable, Any

try:
    import roslibpy
except ImportError:
    raise ImportError(
        "roslibpy is required for rosbridge communication. "
        "Install with: pip install roslibpy"
    )


class SO101RoslibClient:
    """
    roslibpy-based client for SO-ARM-101 robot control via rosbridge.

    This client connects to rosbridge_server via WebSocket and provides
    methods for publishing joint commands and trajectories to ROS2 topics.

    Attributes:
        host: rosbridge server hostname
        port: rosbridge server port (default: 9090)
        joint_names: List of joint names for the SO-ARM-101 robot
    """

    # Default joint names for SO-ARM-101
    DEFAULT_JOINT_NAMES = [
        'shoulder_pan',
        'shoulder_lift',
        'elbow_flex',
        'wrist_flex',
        'wrist_roll',
        'gripper'
    ]

    def __init__(
        self,
        host: str = 'localhost',
        port: int = 9090,
        joint_names: Optional[List[str]] = None,
        auto_connect: bool = False,
        reconnect_interval: float = 2.0
    ):
        """
        Initialize the roslibpy client.

        Args:
            host: rosbridge server hostname
            port: rosbridge server port (default: 9090)
            joint_names: Optional list of joint names (uses defaults if None)
            auto_connect: If True, connect immediately on init
            reconnect_interval: Interval between reconnection attempts (seconds)
        """
        self.host = host
        self.port = port
        self.joint_names = joint_names or self.DEFAULT_JOINT_NAMES.copy()
        self.reconnect_interval = reconnect_interval

        self._client: Optional[roslibpy.Ros] = None
        self._joint_command_publisher: Optional[roslibpy.Topic] = None
        self._trajectory_publisher: Optional[roslibpy.Topic] = None
        self._joint_state_subscriber: Optional[roslibpy.Topic] = None
        self._is_connected = False
        self._joint_state_callback: Optional[Callable] = None
        self._latest_joint_state: Optional[Dict] = None
        self._lock = threading.Lock()

        if auto_connect:
            self.connect()

    @property
    def is_connected(self) -> bool:
        """Check if client is connected to rosbridge."""
        return self._is_connected and self._client is not None and self._client.is_connected

    def connect(self, timeout: float = 10.0) -> bool:
        """
        Connect to rosbridge server.

        Args:
            timeout: Connection timeout in seconds

        Returns:
            True if connected successfully, False otherwise
        """
        try:
            self._client = roslibpy.Ros(host=self.host, port=self.port)

            # Set up connection event
            connected_event = threading.Event()

            def on_ready():
                connected_event.set()

            self._client.on_ready(on_ready)

            # Start client in background
            self._client.run()

            # Wait for connection
            if connected_event.wait(timeout=timeout):
                self._setup_publishers()
                self._is_connected = True
                print(f"[SO101RoslibClient] Connected to rosbridge at {self.host}:{self.port}")
                return True
            else:
                print(f"[SO101RoslibClient] Connection timeout after {timeout}s")
                return False

        except Exception as e:
            print(f"[SO101RoslibClient] Connection error: {e}")
            return False

    def _setup_publishers(self):
        """Set up ROS topic publishers."""
        if self._client is None:
            return

        # Joint state command publisher (for individual joint commands)
        self._joint_command_publisher = roslibpy.Topic(
            self._client,
            '/joint_states/command',
            'sensor_msgs/JointState'
        )
        self._joint_command_publisher.advertise()

        # Trajectory command publisher
        self._trajectory_publisher = roslibpy.Topic(
            self._client,
            '/joint_trajectory/command',
            'trajectory_msgs/JointTrajectory'
        )
        self._trajectory_publisher.advertise()

    def subscribe_joint_states(
        self,
        callback: Optional[Callable[[Dict], None]] = None,
        topic: str = '/joint_states'
    ):
        """
        Subscribe to joint state feedback.

        Args:
            callback: Function called with joint state dict when received
            topic: ROS topic to subscribe to
        """
        if not self.is_connected:
            print("[SO101RoslibClient] Not connected. Call connect() first.")
            return

        self._joint_state_callback = callback

        def _on_joint_state(message):
            with self._lock:
                self._latest_joint_state = {
                    'names': message.get('name', []),
                    'positions': message.get('position', []),
                    'velocities': message.get('velocity', []),
                    'efforts': message.get('effort', [])
                }
            if self._joint_state_callback:
                self._joint_state_callback(self._latest_joint_state)

        self._joint_state_subscriber = roslibpy.Topic(
            self._client,
            topic,
            'sensor_msgs/JointState'
        )
        self._joint_state_subscriber.subscribe(_on_joint_state)
        print(f"[SO101RoslibClient] Subscribed to {topic}")

    def get_joint_states(self) -> Optional[Dict]:
        """
        Get the latest received joint states.

        Returns:
            Dict with 'names', 'positions', 'velocities', 'efforts' or None
        """
        with self._lock:
            return self._latest_joint_state.copy() if self._latest_joint_state else None

    def publish_joint_command(
        self,
        positions: Dict[str, float],
        use_degrees: bool = False,
        velocities: Optional[Dict[str, float]] = None,
        efforts: Optional[Dict[str, float]] = None
    ):
        """
        Publish joint position command.

        Args:
            positions: Dictionary of {joint_name: position}
            use_degrees: If True, positions are in degrees (converted to radians)
            velocities: Optional velocity commands
            efforts: Optional effort commands
        """
        if not self.is_connected:
            print("[SO101RoslibClient] Not connected. Call connect() first.")
            return

        # Convert degrees to radians if needed
        if use_degrees:
            positions = {name: math.radians(deg) for name, deg in positions.items()}

        # Build message
        joint_names = list(positions.keys())
        position_values = [positions[name] for name in joint_names]

        message = roslibpy.Message({
            'header': {
                'stamp': {
                    'sec': int(time.time()),
                    'nanosec': int((time.time() % 1) * 1e9)
                },
                'frame_id': ''
            },
            'name': joint_names,
            'position': position_values,
            'velocity': list(velocities.values()) if velocities else [],
            'effort': list(efforts.values()) if efforts else []
        })

        self._joint_command_publisher.publish(message)
        print(f"[SO101RoslibClient] Sent joint command: {positions}")

    def publish_joint_trajectory(
        self,
        trajectory: List[Dict],
        use_degrees: bool = False
    ):
        """
        Publish joint trajectory.

        Args:
            trajectory: List of waypoints, each containing:
                       {'positions': {joint_name: value}, 'time_from_start': seconds}
            use_degrees: If True, positions are in degrees (converted to radians)
        """
        if not self.is_connected:
            print("[SO101RoslibClient] Not connected. Call connect() first.")
            return

        # Extract joint names from first point
        if not trajectory:
            print("[SO101RoslibClient] Empty trajectory")
            return

        joint_names = list(trajectory[0].get('positions', {}).keys())

        # Build trajectory points
        points = []
        for point_data in trajectory:
            positions_dict = point_data.get('positions', {})

            # Convert degrees to radians if needed
            if use_degrees:
                positions_dict = {
                    name: math.radians(deg) for name, deg in positions_dict.items()
                }

            # Get position values in joint order
            position_values = [positions_dict.get(name, 0.0) for name in joint_names]

            # Time from start
            time_from_start = point_data.get('time_from_start', 0.0)

            point = {
                'positions': position_values,
                'velocities': [],
                'accelerations': [],
                'effort': [],
                'time_from_start': {
                    'sec': int(time_from_start),
                    'nanosec': int((time_from_start % 1) * 1e9)
                }
            }
            points.append(point)

        # Build trajectory message
        message = roslibpy.Message({
            'header': {
                'stamp': {
                    'sec': int(time.time()),
                    'nanosec': int((time.time() % 1) * 1e9)
                },
                'frame_id': ''
            },
            'joint_names': joint_names,
            'points': points
        })

        self._trajectory_publisher.publish(message)
        print(f"[SO101RoslibClient] Sent trajectory with {len(points)} points")

    def move_to_home(self, use_degrees: bool = True):
        """Move all joints to home position (zero)."""
        home_positions = {name: 0.0 for name in self.joint_names}
        self.publish_joint_command(home_positions, use_degrees=use_degrees)

    def call_service(
        self,
        service_name: str,
        service_type: str,
        request: Optional[Dict] = None,
        timeout: float = 5.0
    ) -> Optional[Dict]:
        """
        Call a ROS service.

        Args:
            service_name: Name of the service (e.g., '/controller/enable')
            service_type: Service type (e.g., 'std_srvs/SetBool')
            request: Service request dictionary
            timeout: Timeout in seconds

        Returns:
            Service response dictionary or None on failure
        """
        if not self.is_connected:
            print("[SO101RoslibClient] Not connected. Call connect() first.")
            return None

        try:
            service = roslibpy.Service(self._client, service_name, service_type)
            ros_request = roslibpy.ServiceRequest(request or {})

            result = service.call(ros_request, timeout=timeout)
            return result

        except Exception as e:
            print(f"[SO101RoslibClient] Service call error: {e}")
            return None

    def disconnect(self):
        """Disconnect from rosbridge server."""
        if self._joint_command_publisher:
            self._joint_command_publisher.unadvertise()
            self._joint_command_publisher = None

        if self._trajectory_publisher:
            self._trajectory_publisher.unadvertise()
            self._trajectory_publisher = None

        if self._joint_state_subscriber:
            self._joint_state_subscriber.unsubscribe()
            self._joint_state_subscriber = None

        if self._client:
            try:
                self._client.terminate()
            except Exception:
                pass
            self._client = None

        self._is_connected = False
        print("[SO101RoslibClient] Disconnected")

    def __enter__(self):
        """Context manager entry."""
        if not self.is_connected:
            self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.disconnect()
        return False

    def __del__(self):
        """Destructor - ensure cleanup."""
        self.disconnect()


# Alias for backward compatibility with ZMQ-based SO101Publisher
SO101Publisher = SO101RoslibClient
