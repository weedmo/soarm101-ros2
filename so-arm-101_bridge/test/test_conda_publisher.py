#!/usr/bin/env python3
"""
Test script for conda environment publisher
Run this in your conda environment WITHOUT ROS
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))

from conda_publisher import SO101Publisher
import time


def test_connection():
    """Test 1: Basic connection"""
    print("\n" + "="*50)
    print("TEST 1: Connection Test")
    print("="*50)

    try:
        pub = SO101Publisher()
        print("✓ Publisher created successfully")
        pub.close()
        print("✓ Connection test passed")
        return True
    except Exception as e:
        print(f"✗ Connection test failed: {e}")
        return False


def test_simple_command():
    """Test 2: Send simple joint command"""
    print("\n" + "="*50)
    print("TEST 2: Simple Joint Command")
    print("="*50)

    try:
        pub = SO101Publisher()

        # Send command
        pub.publish_joint_command({
            'shoulder_pan': 30,
            'shoulder_lift': 20
        }, use_degrees=True)

        print("✓ Command sent successfully")
        time.sleep(1)

        pub.close()
        print("✓ Simple command test passed")
        return True
    except Exception as e:
        print(f"✗ Simple command test failed: {e}")
        return False


def test_multiple_commands():
    """Test 3: Send multiple commands"""
    print("\n" + "="*50)
    print("TEST 3: Multiple Commands")
    print("="*50)

    try:
        pub = SO101Publisher()

        commands = [
            {'shoulder_pan': 0, 'shoulder_lift': 0},
            {'shoulder_pan': 30, 'shoulder_lift': 20},
            {'shoulder_pan': -30, 'shoulder_lift': -20},
            {'shoulder_pan': 0, 'shoulder_lift': 0}
        ]

        for i, cmd in enumerate(commands):
            print(f"Sending command {i+1}/{len(commands)}: {cmd}")
            pub.publish_joint_command(cmd, use_degrees=True)
            time.sleep(0.5)

        pub.close()
        print("✓ Multiple commands test passed")
        return True
    except Exception as e:
        print(f"✗ Multiple commands test failed: {e}")
        return False


def test_trajectory():
    """Test 4: Send trajectory"""
    print("\n" + "="*50)
    print("TEST 4: Trajectory Test")
    print("="*50)

    try:
        pub = SO101Publisher()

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
                'positions': {'shoulder_pan': 0, 'shoulder_lift': 0},
                'time_from_start': 4.0
            }
        ]

        # Convert to radians
        import math
        for point in trajectory:
            point['positions'] = {
                name: math.radians(deg) for name, deg in point['positions'].items()
            }

        pub.publish_joint_trajectory(trajectory)
        print("✓ Trajectory sent successfully")

        time.sleep(1)
        pub.close()
        print("✓ Trajectory test passed")
        return True
    except Exception as e:
        print(f"✗ Trajectory test failed: {e}")
        return False


def test_all_joints():
    """Test 5: Command all joints"""
    print("\n" + "="*50)
    print("TEST 5: All Joints Test")
    print("="*50)

    try:
        pub = SO101Publisher()

        all_joints = {
            'shoulder_pan': 10,
            'shoulder_lift': 15,
            'elbow_flex': -20,
            'wrist_flex': 10,
            'wrist_roll': 5,
            'gripper': 30
        }

        print(f"Commanding all joints: {all_joints}")
        pub.publish_joint_command(all_joints, use_degrees=True)

        time.sleep(1)
        pub.close()
        print("✓ All joints test passed")
        return True
    except Exception as e:
        print(f"✗ All joints test failed: {e}")
        return False


def run_all_tests():
    """Run all tests"""
    print("""
╔═══════════════════════════════════════════════════╗
║   SO-ARM-101 Conda Publisher Test Suite          ║
║   (No ROS Required - Pure Python + ZeroMQ)        ║
╚═══════════════════════════════════════════════════╝
    """)

    tests = [
        test_connection,
        test_simple_command,
        test_multiple_commands,
        test_trajectory,
        test_all_joints
    ]

    results = []
    for test in tests:
        try:
            result = test()
            results.append(result)
        except Exception as e:
            print(f"\n✗ Test failed with exception: {e}")
            results.append(False)

    # Summary
    print("\n" + "="*50)
    print("TEST SUMMARY")
    print("="*50)
    passed = sum(results)
    total = len(results)
    print(f"Passed: {passed}/{total}")

    if passed == total:
        print("\n🎉 All tests passed!")
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")

    return passed == total


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Test conda publisher')
    parser.add_argument('--test', type=int, help='Run specific test (1-5)')

    args = parser.parse_args()

    if args.test:
        tests = {
            1: test_connection,
            2: test_simple_command,
            3: test_multiple_commands,
            4: test_trajectory,
            5: test_all_joints
        }
        if args.test in tests:
            tests[args.test]()
        else:
            print(f"Invalid test number: {args.test}")
    else:
        run_all_tests()
