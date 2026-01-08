#!/usr/bin/env python3
"""
Standalone Publisher for Conda Environment (No ROS Required)
Uses ZeroMQ for cross-environment communication
"""

import zmq
import json
import time
import argparse
from typing import Dict, List


class SO101Publisher:
    """
    Standalone publisher for SO-ARM-101 that works without ROS
    Uses ZeroMQ for communication
    """

    def __init__(self, host='localhost', port=5555):
        """
        Initialize publisher

        Args:
            host: ZeroMQ server host
            port: ZeroMQ server port
        """
        self.context = zmq.Context()
        self.socket = self.context.socket(zmq.PUB)
        self.address = f"tcp://{host}:{port}"
        self.socket.bind(self.address)

        # Give ZeroMQ time to establish connection
        time.sleep(0.5)

        print(f"[SO101Publisher] Publishing on {self.address}")
        print("[SO101Publisher] Ready to send commands!")

        self.joint_names = [
            'shoulder_pan',
            'shoulder_lift',
            'elbow_flex',
            'wrist_flex',
            'wrist_roll',
            'gripper'
        ]

    def publish_joint_command(self, positions: Dict[str, float], use_degrees=False):
        """
        Publish joint position command

        Args:
            positions: Dictionary of {joint_name: position}
            use_degrees: If True, positions are in degrees (will convert to radians)
        """
        import math

        if use_degrees:
            positions = {name: math.radians(deg) for name, deg in positions.items()}

        message = {
            'type': 'joint_command',
            'timestamp': time.time(),
            'positions': positions
        }

        self.socket.send_json(message)
        print(f"[SO101Publisher] Sent: {positions}")

    def publish_joint_trajectory(self, trajectory: List[Dict]):
        """
        Publish joint trajectory

        Args:
            trajectory: List of waypoints, each containing:
                       {'positions': {joint_name: value}, 'time_from_start': seconds}
        """
        message = {
            'type': 'trajectory',
            'timestamp': time.time(),
            'joint_names': self.joint_names,
            'trajectory': trajectory
        }

        self.socket.send_json(message)
        print(f"[SO101Publisher] Sent trajectory with {len(trajectory)} points")

    def close(self):
        """Close the connection"""
        self.socket.close()
        self.context.term()


def demo_simple_movement():
    """Demo: Simple joint movements"""
    pub = SO101Publisher()

    print("\n=== Demo: Simple Joint Movements ===")

    # Move shoulder pan
    print("\n1. Moving shoulder_pan to 30 degrees")
    pub.publish_joint_command({'shoulder_pan': 30}, use_degrees=True)
    time.sleep(2)

    # Move multiple joints
    print("\n2. Moving multiple joints")
    pub.publish_joint_command({
        'shoulder_pan': 0,
        'shoulder_lift': 20,
        'elbow_flex': -30
    }, use_degrees=True)
    time.sleep(2)

    # Return to home
    print("\n3. Returning to home position")
    pub.publish_joint_command({name: 0 for name in pub.joint_names}, use_degrees=True)
    time.sleep(2)

    pub.close()


def demo_trajectory():
    """Demo: Send a trajectory"""
    pub = SO101Publisher()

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

    # Convert degrees to radians
    import math
    for point in trajectory:
        point['positions'] = {
            name: math.radians(deg) for name, deg in point['positions'].items()
        }

    pub.publish_joint_trajectory(trajectory)
    time.sleep(7)

    pub.close()


def interactive_mode():
    """Interactive mode for manual control"""
    pub = SO101Publisher()

    print("\n=== Interactive Control Mode ===")
    print("Commands:")
    print("  set <joint> <angle>  - Set joint angle in degrees")
    print("  home                 - Move to home position")
    print("  quit                 - Exit")
    print()

    while True:
        try:
            cmd = input(">>> ").strip().lower()

            if cmd == 'quit':
                break

            elif cmd == 'home':
                pub.publish_joint_command({name: 0 for name in pub.joint_names}, use_degrees=True)
                print("Moving to home position")

            elif cmd.startswith('set '):
                parts = cmd.split()
                if len(parts) == 3:
                    joint_name = parts[1]
                    angle = float(parts[2])

                    if joint_name in pub.joint_names:
                        pub.publish_joint_command({joint_name: angle}, use_degrees=True)
                    else:
                        print(f"Unknown joint: {joint_name}")
                        print(f"Available joints: {', '.join(pub.joint_names)}")
                else:
                    print("Usage: set <joint> <angle>")

            else:
                print("Unknown command")

        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"Error: {e}")

    pub.close()


def main():
    parser = argparse.ArgumentParser(description='SO-ARM-101 Standalone Publisher')
    parser.add_argument('--host', default='localhost', help='ZeroMQ host')
    parser.add_argument('--port', type=int, default=5555, help='ZeroMQ port')
    parser.add_argument('--mode', choices=['demo', 'trajectory', 'interactive'],
                        default='interactive', help='Execution mode')

    args = parser.parse_args()

    print(f"""
╔═══════════════════════════════════════════╗
║   SO-ARM-101 Conda Publisher (No ROS)     ║
║   Using ZeroMQ on {args.host}:{args.port}         ║
╚═══════════════════════════════════════════╝
""")

    if args.mode == 'demo':
        demo_simple_movement()
    elif args.mode == 'trajectory':
        demo_trajectory()
    elif args.mode == 'interactive':
        interactive_mode()


if __name__ == '__main__':
    main()
