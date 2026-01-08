#!/usr/bin/env python3
"""
roslibpy Control Examples for SO-ARM-101

This script demonstrates controlling the SO-ARM-101 robot using roslibpy
via rosbridge WebSocket connection. No local ROS installation required!

Prerequisites:
    1. On the ROS2 machine, start rosbridge and hardware bridge:
       ros2 launch so-arm-101_bridge rosbridge.launch.py

    2. Install roslibpy in your Python environment:
       pip install roslibpy

Usage:
    python roslib_control_example.py
"""

import sys
import os
import time
import math

# Add parent directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from so_arm_bridge.roslib_client import SO101RoslibClient


def example_local_control():
    """Example 1: Local control (same computer)"""
    print("=" * 60)
    print("Example 1: Local Control")
    print("=" * 60)

    with SO101RoslibClient(host='localhost', port=9090) as client:
        print("\n1. Moving to home position")
        client.move_to_home()
        time.sleep(2)

        print("\n2. Moving shoulder_pan to 30 degrees")
        client.publish_joint_command({'shoulder_pan': 30}, use_degrees=True)
        time.sleep(2)

        print("\n3. Moving multiple joints")
        client.publish_joint_command({
            'shoulder_pan': 0,
            'shoulder_lift': 20,
            'elbow_flex': -15
        }, use_degrees=True)
        time.sleep(2)

        print("\n4. Return to home")
        client.move_to_home()
        time.sleep(1)

    print("\nDone!")


def example_remote_control():
    """Example 2: Remote control (different computer)"""
    print("=" * 60)
    print("Example 2: Remote Control")
    print("=" * 60)

    server_ip = input("\nEnter server IP (press Enter for localhost): ").strip()
    if not server_ip:
        server_ip = 'localhost'

    print(f"\nConnecting to {server_ip}:9090...")

    try:
        client = SO101RoslibClient(host=server_ip, port=9090)

        if client.connect(timeout=10.0):
            print("Connected successfully!")

            print("\nMoving robot...")
            client.publish_joint_command({
                'shoulder_pan': 45,
                'shoulder_lift': 30
            }, use_degrees=True)
            time.sleep(2)

            print("Returning to home...")
            client.move_to_home()
            time.sleep(1)

            client.disconnect()
            print("\nDone!")
        else:
            print("\nConnection failed!")
            print("\nTroubleshooting:")
            print("  1. Is rosbridge_server running on the server?")
            print("     ros2 launch so-arm-101_bridge rosbridge.launch.py")
            print("  2. Is the firewall allowing port 9090?")
            print("  3. Is the IP address correct?")

    except Exception as e:
        print(f"\nError: {e}")


def example_trajectory():
    """Example 3: Trajectory execution"""
    print("=" * 60)
    print("Example 3: Trajectory Execution")
    print("=" * 60)

    with SO101RoslibClient(host='localhost', port=9090) as client:
        trajectory = [
            {
                'positions': {'shoulder_pan': 0, 'shoulder_lift': 0},
                'time_from_start': 0.0
            },
            {
                'positions': {'shoulder_pan': 30, 'shoulder_lift': 20},
                'time_from_start': 2.0
            },
            {
                'positions': {'shoulder_pan': -30, 'shoulder_lift': -20},
                'time_from_start': 4.0
            },
            {
                'positions': {'shoulder_pan': 0, 'shoulder_lift': 0},
                'time_from_start': 6.0
            }
        ]

        print("\nSending trajectory (6 seconds)...")
        client.publish_joint_trajectory(trajectory, use_degrees=True)
        time.sleep(7)

    print("\nDone!")


def example_joint_feedback():
    """Example 4: Reading joint state feedback"""
    print("=" * 60)
    print("Example 4: Joint State Feedback")
    print("=" * 60)

    with SO101RoslibClient(host='localhost', port=9090) as client:
        received_count = [0]

        def on_joint_state(state):
            received_count[0] += 1
            positions = {
                name: f"{math.degrees(pos):.1f}°"
                for name, pos in zip(state['names'], state['positions'])
            }
            print(f"[{received_count[0]}] Positions: {positions}")

        print("\nSubscribing to joint states...")
        client.subscribe_joint_states(callback=on_joint_state)

        print("Listening for 5 seconds...")
        print("(If no messages appear, make sure hardware_bridge_node is running)\n")
        time.sleep(5)

        print(f"\nReceived {received_count[0]} messages")


def example_service_call():
    """Example 5: Calling ROS services"""
    print("=" * 60)
    print("Example 5: Service Calls")
    print("=" * 60)

    with SO101RoslibClient(host='localhost', port=9090) as client:
        print("\nCalling /rosapi/topics to list available topics...")

        result = client.call_service(
            '/rosapi/topics',
            'rosapi/Topics',
            {},
            timeout=5.0
        )

        if result:
            print("\nAvailable topics:")
            for topic in result.get('topics', [])[:10]:  # Show first 10
                print(f"  - {topic}")
            if len(result.get('topics', [])) > 10:
                print(f"  ... and {len(result['topics']) - 10} more")
        else:
            print("Service call failed")


def example_smooth_motion():
    """Example 6: Smooth sinusoidal motion"""
    print("=" * 60)
    print("Example 6: Smooth Sinusoidal Motion")
    print("=" * 60)

    with SO101RoslibClient(host='localhost', port=9090) as client:
        print("\nPerforming smooth sinusoidal motion...")
        print("Press Ctrl+C to stop\n")

        try:
            t = 0
            while True:
                # Generate smooth sinusoidal positions
                shoulder_pan = 30 * math.sin(t * 0.5)
                shoulder_lift = 20 * math.sin(t * 0.7)

                client.publish_joint_command({
                    'shoulder_pan': shoulder_pan,
                    'shoulder_lift': shoulder_lift
                }, use_degrees=True)

                t += 0.1
                time.sleep(0.1)

        except KeyboardInterrupt:
            print("\n\nStopping motion...")
            client.move_to_home()
            time.sleep(1)

    print("Done!")


def main():
    print("""
+=====================================================+
|   SO-ARM-101 roslibpy Control Examples              |
|   (No local ROS installation required!)             |
+=====================================================+

Before running these examples, ensure:

1. On the ROS2 machine, start the rosbridge system:
   ros2 launch so-arm-101_bridge rosbridge.launch.py

2. roslibpy is installed:
   pip install roslibpy

Select an example:
  1. Local control (same computer)
  2. Remote control (different computer)
  3. Trajectory execution
  4. Joint state feedback
  5. Service calls
  6. Smooth sinusoidal motion
  q. Quit
""")

    examples = {
        '1': example_local_control,
        '2': example_remote_control,
        '3': example_trajectory,
        '4': example_joint_feedback,
        '5': example_service_call,
        '6': example_smooth_motion,
    }

    while True:
        choice = input("Select (1-6, q): ").strip()

        if choice.lower() == 'q':
            print("\nGoodbye!")
            break

        if choice in examples:
            try:
                examples[choice]()
            except Exception as e:
                print(f"\nError: {e}")
                import traceback
                traceback.print_exc()
            print("\n" + "=" * 60 + "\n")
        else:
            print("Invalid selection. Enter 1-6 or q.")


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
