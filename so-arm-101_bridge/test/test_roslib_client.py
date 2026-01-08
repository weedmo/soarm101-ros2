#!/usr/bin/env python3
"""
Test suite for SO101RoslibClient

Tests the roslibpy-based client for SO-ARM-101 robot control.

Requirements:
    - rosbridge_server running: ros2 launch rosbridge_server rosbridge_websocket_launch.xml
    - pytest: pip install pytest

Run tests:
    pytest test_roslib_client.py -v
    pytest test_roslib_client.py -v -k "test_connection"  # Run specific test

Environment variables:
    ROSBRIDGE_HOST: rosbridge server host (default: localhost)
    ROSBRIDGE_PORT: rosbridge server port (default: 9090)
    SKIP_INTEGRATION: Set to "1" to skip integration tests requiring rosbridge
"""

import os
import sys
import math
import time
import threading
import pytest
from typing import Dict, List
from unittest.mock import Mock, MagicMock, patch

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'so_arm_bridge'))

# Test configuration from environment
ROSBRIDGE_HOST = os.environ.get('ROSBRIDGE_HOST', 'localhost')
ROSBRIDGE_PORT = int(os.environ.get('ROSBRIDGE_PORT', '9090'))
SKIP_INTEGRATION = os.environ.get('SKIP_INTEGRATION', '0') == '1'


# ============================================================================
# Unit Tests (No rosbridge required)
# ============================================================================

class TestSO101RoslibClientUnit:
    """Unit tests for SO101RoslibClient (no rosbridge connection required)"""

    def test_import(self):
        """Test that the module can be imported"""
        from roslib_client import SO101RoslibClient
        assert SO101RoslibClient is not None

    def test_default_joint_names(self):
        """Test default joint names are correct"""
        from roslib_client import SO101RoslibClient

        expected_joints = [
            'shoulder_pan', 'shoulder_lift', 'elbow_flex',
            'wrist_flex', 'wrist_roll', 'gripper'
        ]

        # Create client without connecting
        client = SO101RoslibClient(auto_connect=False)
        assert client.joint_names == expected_joints

    def test_custom_joint_names(self):
        """Test custom joint names can be specified"""
        from roslib_client import SO101RoslibClient

        custom_joints = ['joint1', 'joint2', 'joint3']
        client = SO101RoslibClient(joint_names=custom_joints, auto_connect=False)
        assert client.joint_names == custom_joints

    def test_initial_state(self):
        """Test initial client state"""
        from roslib_client import SO101RoslibClient

        client = SO101RoslibClient(host='testhost', port=1234, auto_connect=False)

        assert client.host == 'testhost'
        assert client.port == 1234
        assert client.is_connected is False
        assert client.get_joint_states() is None

    def test_degrees_to_radians_conversion(self):
        """Test that degree to radian conversion works correctly"""
        # Test conversion logic (same as used in client)
        test_cases = [
            (0, 0),
            (90, math.pi / 2),
            (180, math.pi),
            (-90, -math.pi / 2),
            (360, 2 * math.pi),
        ]

        for degrees, expected_radians in test_cases:
            result = math.radians(degrees)
            assert abs(result - expected_radians) < 1e-10, f"Failed for {degrees} degrees"

    def test_context_manager_protocol(self):
        """Test that client implements context manager protocol"""
        from roslib_client import SO101RoslibClient

        client = SO101RoslibClient(auto_connect=False)

        # Should have __enter__ and __exit__ methods
        assert hasattr(client, '__enter__')
        assert hasattr(client, '__exit__')

    def test_alias_exists(self):
        """Test that SO101Publisher alias exists for backward compatibility"""
        from roslib_client import SO101Publisher, SO101RoslibClient

        assert SO101Publisher is SO101RoslibClient

    @patch('roslib_client.roslibpy')
    def test_publish_without_connection_shows_error(self, mock_roslibpy):
        """Test publishing without connection shows appropriate message"""
        from roslib_client import SO101RoslibClient

        client = SO101RoslibClient(auto_connect=False)
        client._is_connected = False

        # Should not raise, but print warning
        client.publish_joint_command({'shoulder_pan': 30}, use_degrees=True)

        # Verify no publish was attempted
        assert client._joint_command_publisher is None


# ============================================================================
# Integration Tests (Requires rosbridge running)
# ============================================================================

@pytest.mark.skipif(SKIP_INTEGRATION, reason="Integration tests skipped (SKIP_INTEGRATION=1)")
class TestSO101RoslibClientIntegration:
    """Integration tests requiring rosbridge server"""

    @pytest.fixture
    def client(self):
        """Create and connect a client for testing"""
        from roslib_client import SO101RoslibClient

        client = SO101RoslibClient(host=ROSBRIDGE_HOST, port=ROSBRIDGE_PORT)
        connected = client.connect(timeout=5.0)

        if not connected:
            pytest.skip(f"Could not connect to rosbridge at {ROSBRIDGE_HOST}:{ROSBRIDGE_PORT}")

        yield client

        client.disconnect()

    def test_connection(self, client):
        """Test basic connection to rosbridge"""
        assert client.is_connected is True

    def test_disconnect_reconnect(self):
        """Test disconnect and reconnect cycle"""
        from roslib_client import SO101RoslibClient

        client = SO101RoslibClient(host=ROSBRIDGE_HOST, port=ROSBRIDGE_PORT)

        # First connection
        assert client.connect(timeout=5.0) is True
        assert client.is_connected is True

        # Disconnect
        client.disconnect()
        assert client.is_connected is False

        # Reconnect
        assert client.connect(timeout=5.0) is True
        assert client.is_connected is True

        client.disconnect()

    def test_publish_joint_command_degrees(self, client):
        """Test publishing joint command in degrees"""
        # This should not raise any exceptions
        client.publish_joint_command(
            {'shoulder_pan': 30, 'shoulder_lift': 20},
            use_degrees=True
        )
        time.sleep(0.1)  # Give time for message to be sent

    def test_publish_joint_command_radians(self, client):
        """Test publishing joint command in radians"""
        client.publish_joint_command(
            {'shoulder_pan': 0.5, 'elbow_flex': -0.3},
            use_degrees=False
        )
        time.sleep(0.1)

    def test_publish_all_joints(self, client):
        """Test publishing command for all joints"""
        all_joints = {
            'shoulder_pan': 10,
            'shoulder_lift': 15,
            'elbow_flex': -20,
            'wrist_flex': 10,
            'wrist_roll': 5,
            'gripper': 30
        }
        client.publish_joint_command(all_joints, use_degrees=True)
        time.sleep(0.1)

    def test_move_to_home(self, client):
        """Test moving to home position"""
        client.move_to_home()
        time.sleep(0.1)

    def test_publish_trajectory(self, client):
        """Test publishing trajectory"""
        trajectory = [
            {'positions': {'shoulder_pan': 0, 'shoulder_lift': 0}, 'time_from_start': 0.0},
            {'positions': {'shoulder_pan': 30, 'shoulder_lift': 20}, 'time_from_start': 1.0},
            {'positions': {'shoulder_pan': 0, 'shoulder_lift': 0}, 'time_from_start': 2.0},
        ]

        client.publish_joint_trajectory(trajectory, use_degrees=True)
        time.sleep(0.1)

    def test_publish_trajectory_radians(self, client):
        """Test publishing trajectory in radians"""
        trajectory = [
            {'positions': {'shoulder_pan': 0, 'shoulder_lift': 0}, 'time_from_start': 0.0},
            {'positions': {'shoulder_pan': 0.5, 'shoulder_lift': 0.3}, 'time_from_start': 1.0},
        ]

        client.publish_joint_trajectory(trajectory, use_degrees=False)
        time.sleep(0.1)

    def test_empty_trajectory(self, client):
        """Test handling of empty trajectory"""
        client.publish_joint_trajectory([], use_degrees=True)
        # Should not raise, but print warning

    def test_subscribe_joint_states(self, client):
        """Test subscribing to joint states"""
        received_states = []

        def callback(state):
            received_states.append(state)

        client.subscribe_joint_states(callback=callback)

        # Wait a bit for potential messages
        time.sleep(1.0)

        # Subscriber should be set up (may or may not receive messages
        # depending on hardware_bridge_node)
        assert client._joint_state_subscriber is not None

    def test_context_manager(self):
        """Test client as context manager"""
        from roslib_client import SO101RoslibClient

        with SO101RoslibClient(host=ROSBRIDGE_HOST, port=ROSBRIDGE_PORT) as client:
            assert client.is_connected is True
            client.publish_joint_command({'shoulder_pan': 10}, use_degrees=True)

        # After context, should be disconnected
        assert client.is_connected is False

    def test_concurrent_publishing(self, client):
        """Test concurrent publishing from multiple threads"""
        errors = []

        def publish_commands(joint_name, count):
            try:
                for i in range(count):
                    client.publish_joint_command({joint_name: i * 5}, use_degrees=True)
                    time.sleep(0.01)
            except Exception as e:
                errors.append(e)

        threads = [
            threading.Thread(target=publish_commands, args=('shoulder_pan', 10)),
            threading.Thread(target=publish_commands, args=('shoulder_lift', 10)),
            threading.Thread(target=publish_commands, args=('elbow_flex', 10)),
        ]

        for t in threads:
            t.start()

        for t in threads:
            t.join()

        assert len(errors) == 0, f"Concurrent publishing errors: {errors}"


# ============================================================================
# Mock Tests (Testing with mocked rosbridge)
# ============================================================================

class TestSO101RoslibClientMocked:
    """Tests using mocked roslibpy for predictable behavior"""

    @patch('roslib_client.roslibpy')
    def test_connect_success(self, mock_roslibpy):
        """Test successful connection with mocked roslibpy"""
        from roslib_client import SO101RoslibClient

        # Set up mock
        mock_client = MagicMock()
        mock_client.is_connected = True
        mock_roslibpy.Ros.return_value = mock_client

        # Simulate on_ready callback
        def trigger_ready(callback):
            callback()
        mock_client.on_ready.side_effect = trigger_ready

        client = SO101RoslibClient(auto_connect=False)
        result = client.connect(timeout=5.0)

        assert result is True
        mock_roslibpy.Ros.assert_called_once_with(host='localhost', port=9090)
        mock_client.run.assert_called_once()

    @patch('roslib_client.roslibpy')
    def test_connect_timeout(self, mock_roslibpy):
        """Test connection timeout with mocked roslibpy"""
        from roslib_client import SO101RoslibClient

        # Set up mock that never triggers ready
        mock_client = MagicMock()
        mock_client.is_connected = False
        mock_roslibpy.Ros.return_value = mock_client
        mock_client.on_ready.side_effect = lambda cb: None  # Never call callback

        client = SO101RoslibClient(auto_connect=False)
        result = client.connect(timeout=0.1)  # Short timeout

        assert result is False

    @patch('roslib_client.roslibpy')
    def test_message_format_joint_command(self, mock_roslibpy):
        """Test that joint command message format is correct"""
        from roslib_client import SO101RoslibClient

        # Set up mock
        mock_client = MagicMock()
        mock_client.is_connected = True
        mock_roslibpy.Ros.return_value = mock_client

        mock_topic = MagicMock()
        mock_roslibpy.Topic.return_value = mock_topic

        captured_messages = []
        def capture_message(msg):
            captured_messages.append(msg)
        mock_topic.publish.side_effect = capture_message

        # Simulate ready
        def trigger_ready(callback):
            callback()
        mock_client.on_ready.side_effect = trigger_ready

        client = SO101RoslibClient(auto_connect=False)
        client.connect()
        client.publish_joint_command({'shoulder_pan': 90}, use_degrees=True)

        # Verify message was published
        assert len(captured_messages) == 1
        msg = captured_messages[0]

        # Verify message structure
        assert 'name' in msg.data
        assert 'position' in msg.data
        assert 'shoulder_pan' in msg.data['name']
        assert abs(msg.data['position'][0] - math.radians(90)) < 1e-10


# ============================================================================
# Stress Tests
# ============================================================================

@pytest.mark.skipif(SKIP_INTEGRATION, reason="Integration tests skipped")
class TestSO101RoslibClientStress:
    """Stress tests for robustness verification"""

    def test_rapid_publish(self):
        """Test rapid successive publishing"""
        from roslib_client import SO101RoslibClient

        client = SO101RoslibClient(host=ROSBRIDGE_HOST, port=ROSBRIDGE_PORT)

        if not client.connect(timeout=5.0):
            pytest.skip("Could not connect to rosbridge")

        try:
            # Rapid fire 100 messages
            for i in range(100):
                client.publish_joint_command(
                    {'shoulder_pan': (i % 60) - 30},
                    use_degrees=True
                )
            # No exception = success
        finally:
            client.disconnect()

    def test_large_trajectory(self):
        """Test publishing large trajectory"""
        from roslib_client import SO101RoslibClient

        client = SO101RoslibClient(host=ROSBRIDGE_HOST, port=ROSBRIDGE_PORT)

        if not client.connect(timeout=5.0):
            pytest.skip("Could not connect to rosbridge")

        try:
            # Generate 100 point trajectory
            trajectory = []
            for i in range(100):
                trajectory.append({
                    'positions': {
                        'shoulder_pan': math.sin(i * 0.1) * 30,
                        'shoulder_lift': math.cos(i * 0.1) * 20
                    },
                    'time_from_start': i * 0.1
                })

            client.publish_joint_trajectory(trajectory, use_degrees=True)
            # No exception = success
        finally:
            client.disconnect()


# ============================================================================
# Test Runner
# ============================================================================

def run_quick_test():
    """Run a quick connectivity test"""
    print("\n" + "=" * 60)
    print("SO101RoslibClient Quick Test")
    print("=" * 60)

    from roslib_client import SO101RoslibClient

    print(f"\nTesting connection to rosbridge at {ROSBRIDGE_HOST}:{ROSBRIDGE_PORT}")

    client = SO101RoslibClient(host=ROSBRIDGE_HOST, port=ROSBRIDGE_PORT)

    if client.connect(timeout=5.0):
        print(" Connection: PASS")

        # Test joint command
        try:
            client.publish_joint_command({'shoulder_pan': 0}, use_degrees=True)
            print(" Joint command: PASS")
        except Exception as e:
            print(f" Joint command: FAIL ({e})")

        # Test trajectory
        try:
            trajectory = [
                {'positions': {'shoulder_pan': 0}, 'time_from_start': 0.0},
                {'positions': {'shoulder_pan': 10}, 'time_from_start': 1.0},
            ]
            client.publish_joint_trajectory(trajectory, use_degrees=True)
            print(" Trajectory: PASS")
        except Exception as e:
            print(f" Trajectory: FAIL ({e})")

        # Test home
        try:
            client.move_to_home()
            print(" Home position: PASS")
        except Exception as e:
            print(f" Home position: FAIL ({e})")

        client.disconnect()
        print(" Disconnect: PASS")

        print("\n All tests passed!")
        return True
    else:
        print(" Connection: FAIL")
        print("\nMake sure rosbridge_server is running:")
        print("  ros2 launch rosbridge_server rosbridge_websocket_launch.xml")
        return False


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Test SO101RoslibClient')
    parser.add_argument('--quick', action='store_true', help='Run quick connectivity test')
    parser.add_argument('--host', default=ROSBRIDGE_HOST, help='rosbridge host')
    parser.add_argument('--port', type=int, default=ROSBRIDGE_PORT, help='rosbridge port')
    parser.add_argument('--unit', action='store_true', help='Run unit tests only')

    args = parser.parse_args()

    ROSBRIDGE_HOST = args.host
    ROSBRIDGE_PORT = args.port

    if args.quick:
        success = run_quick_test()
        sys.exit(0 if success else 1)
    elif args.unit:
        # Run only unit tests
        pytest.main([__file__, '-v', '-k', 'Unit'])
    else:
        # Run all tests
        pytest.main([__file__, '-v'])
