#!/usr/bin/env python3
"""
Standalone Publisher for SO-ARM-101 using roslibpy (No ROS Required)

This script uses roslibpy to communicate with ROS2 via rosbridge WebSocket,
allowing control of the SO-ARM-101 robot from any Python environment.

Prerequisites:
    1. rosbridge_server running on the ROS2 machine:
       ros2 launch rosbridge_server rosbridge_websocket_launch.xml

    2. roslibpy installed:
       pip install roslibpy

Usage:
    python roslib_publisher.py --mode interactive
    python roslib_publisher.py --mode demo
    python roslib_publisher.py --host 192.168.1.100 --port 9090
"""

import sys
import os
import time
import argparse
import math
from typing import Dict, List

# Add parent directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

try:
    from so_arm_bridge.roslib_client import SO101RoslibClient
except ImportError:
    # Fallback if not installed as package
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'so_arm_bridge'))
    from roslib_client import SO101RoslibClient


def demo_simple_movement(client: SO101RoslibClient):
    """Demo: Simple joint movements"""
    print("\n=== Demo: Simple Joint Movements ===")

    # Move shoulder pan
    print("\n1. Moving shoulder_pan to 30 degrees")
    client.publish_joint_command({'shoulder_pan': 30}, use_degrees=True)
    time.sleep(2)

    # Move multiple joints
    print("\n2. Moving multiple joints")
    client.publish_joint_command({
        'shoulder_pan': 0,
        'shoulder_lift': 20,
        'elbow_flex': -30
    }, use_degrees=True)
    time.sleep(2)

    # Return to home
    print("\n3. Returning to home position")
    client.move_to_home()
    time.sleep(2)


def demo_trajectory(client: SO101RoslibClient):
    """Demo: Send a trajectory"""
    print("\n=== Demo: Trajectory Execution ===")

    trajectory = [
        {
            'positions': {'shoulder_pan': 0, 'shoulder_lift': 0},
            'time_from_start': 0.0
        },
        {
            'positions': {'shoulder_pan': 45, 'shoulder_lift': 30},
            'time_from_start': 2.0
        },
        {
            'positions': {'shoulder_pan': -45, 'shoulder_lift': -30},
            'time_from_start': 4.0
        },
        {
            'positions': {'shoulder_pan': 0, 'shoulder_lift': 0},
            'time_from_start': 6.0
        }
    ]

    client.publish_joint_trajectory(trajectory, use_degrees=True)
    print("Trajectory sent, waiting for execution...")
    time.sleep(7)


def demo_joint_feedback(client: SO101RoslibClient):
    """Demo: Subscribe to joint state feedback"""
    print("\n=== Demo: Joint State Feedback ===")

    received_states = []

    def on_joint_state(state):
        received_states.append(state)
        print(f"Joint states: {dict(zip(state['names'], state['positions']))}")

    client.subscribe_joint_states(callback=on_joint_state)

    print("Listening for joint states for 5 seconds...")
    time.sleep(5)

    if received_states:
        print(f"\nReceived {len(received_states)} joint state messages")
    else:
        print("\nNo joint states received. Make sure hardware_bridge_node is running.")


def interactive_mode(client: SO101RoslibClient):
    """Interactive mode for manual control"""
    print("\n=== Interactive Control Mode ===")
    print("Commands:")
    print("  set <joint> <angle>  - Set joint angle in degrees")
    print("  home                 - Move to home position")
    print("  status               - Show connection status")
    print("  joints               - List available joints")
    print("  listen               - Listen for joint states (5 sec)")
    print("  quit                 - Exit")
    print()

    while True:
        try:
            cmd = input(">>> ").strip().lower()

            if cmd == 'quit' or cmd == 'q':
                break

            elif cmd == 'home':
                client.move_to_home()
                print("Moving to home position")

            elif cmd == 'status':
                status = "Connected" if client.is_connected else "Disconnected"
                print(f"Status: {status}")
                print(f"Server: {client.host}:{client.port}")

            elif cmd == 'joints':
                print(f"Available joints: {', '.join(client.joint_names)}")

            elif cmd == 'listen':
                def on_state(state):
                    positions = {n: f"{math.degrees(p):.1f}" for n, p in zip(state['names'], state['positions'])}
                    print(f"Positions (deg): {positions}")

                client.subscribe_joint_states(callback=on_state)
                print("Listening for 5 seconds...")
                time.sleep(5)

            elif cmd.startswith('set '):
                parts = cmd.split()
                if len(parts) == 3:
                    joint_name = parts[1]
                    angle = float(parts[2])

                    if joint_name in client.joint_names:
                        client.publish_joint_command({joint_name: angle}, use_degrees=True)
                    else:
                        print(f"Unknown joint: {joint_name}")
                        print(f"Available joints: {', '.join(client.joint_names)}")
                else:
                    print("Usage: set <joint> <angle>")

            elif cmd == '':
                continue

            else:
                print("Unknown command. Type 'quit' to exit.")

        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"Error: {e}")


def main():
    parser = argparse.ArgumentParser(
        description='SO-ARM-101 Standalone Publisher (roslibpy/rosbridge)',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    # Interactive mode (default)
    python roslib_publisher.py

    # Demo mode
    python roslib_publisher.py --mode demo

    # Connect to remote rosbridge
    python roslib_publisher.py --host 192.168.1.100 --port 9090

    # Trajectory demo
    python roslib_publisher.py --mode trajectory

Prerequisites:
    1. Start rosbridge on ROS2 machine:
       ros2 launch rosbridge_server rosbridge_websocket_launch.xml

    2. Start hardware bridge:
       ros2 launch so-arm-101_bridge hardware_bridge.launch.py
        """
    )
    parser.add_argument('--host', default='localhost', help='rosbridge host (default: localhost)')
    parser.add_argument('--port', type=int, default=9090, help='rosbridge port (default: 9090)')
    parser.add_argument('--mode', choices=['demo', 'trajectory', 'feedback', 'interactive'],
                        default='interactive', help='Execution mode')
    parser.add_argument('--timeout', type=float, default=10.0, help='Connection timeout in seconds')

    args = parser.parse_args()

    print(f"""
+=====================================================+
|   SO-ARM-101 roslibpy Publisher (No ROS Required)   |
|   Using rosbridge WebSocket                         |
|   Server: {args.host}:{args.port}                          |
+=====================================================+
""")

    # Create client and connect
    client = SO101RoslibClient(host=args.host, port=args.port)

    print(f"Connecting to rosbridge at {args.host}:{args.port}...")

    if not client.connect(timeout=args.timeout):
        print("\nFailed to connect to rosbridge server.")
        print("\nTroubleshooting:")
        print("  1. Is rosbridge_server running?")
        print("     ros2 launch rosbridge_server rosbridge_websocket_launch.xml")
        print("  2. Is the host/port correct?")
        print("  3. Is the firewall allowing port 9090?")
        sys.exit(1)

    print("Connected successfully!\n")

    try:
        if args.mode == 'demo':
            demo_simple_movement(client)
        elif args.mode == 'trajectory':
            demo_trajectory(client)
        elif args.mode == 'feedback':
            demo_joint_feedback(client)
        elif args.mode == 'interactive':
            interactive_mode(client)

    except KeyboardInterrupt:
        print("\n\nInterrupted by user")

    finally:
        client.disconnect()
        print("\nGoodbye!")


if __name__ == '__main__':
    main()
