#!/usr/bin/env python3
"""
원격 제어 예제
다른 컴퓨터에서 SO-ARM-101을 제어하는 예제입니다.
"""

import sys
import os

# conda_publisher 경로 추가
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))

from conda_publisher import SO101Publisher
import time


def example_local_control():
    """예제 1: 로컬 제어 (같은 컴퓨터)"""
    print("="*60)
    print("예제 1: 로컬 제어")
    print("="*60)

    pub = SO101Publisher(host='localhost', port=5555)

    print("\n1. 홈 위치로 이동")
    pub.publish_joint_command({
        'shoulder_pan': 0,
        'shoulder_lift': 0,
        'elbow_flex': 0
    }, use_degrees=True)
    time.sleep(2)

    print("\n2. 첫 번째 위치")
    pub.publish_joint_command({
        'shoulder_pan': 30,
        'shoulder_lift': 20,
        'elbow_flex': -15
    }, use_degrees=True)
    time.sleep(2)

    print("\n3. 홈으로 복귀")
    pub.publish_joint_command({
        'shoulder_pan': 0,
        'shoulder_lift': 0,
        'elbow_flex': 0
    }, use_degrees=True)
    time.sleep(1)

    pub.close()
    print("\n✓ 완료!")


def example_remote_control():
    """예제 2: 원격 제어 (다른 컴퓨터)"""
    print("="*60)
    print("예제 2: 원격 제어")
    print("="*60)
    print("\n서버 IP를 입력하세요 (예: 192.168.1.100)")
    print("로컬 테스트면 Enter를 누르세요 (localhost)")

    server_ip = input("서버 IP: ").strip()
    if not server_ip:
        server_ip = 'localhost'

    print(f"\n{server_ip}:5555 에 연결 중...")

    try:
        pub = SO101Publisher(host=server_ip, port=5555)
        print("✓ 연결 성공!")

        # 간단한 움직임
        print("\n로봇을 움직입니다...")
        pub.publish_joint_command({
            'shoulder_pan': 45,
            'shoulder_lift': 30
        }, use_degrees=True)

        time.sleep(2)

        print("홈으로 복귀...")
        pub.publish_joint_command({
            'shoulder_pan': 0,
            'shoulder_lift': 0
        }, use_degrees=True)

        pub.close()
        print("\n✓ 완료!")

    except Exception as e:
        print(f"\n✗ 에러: {e}")
        print("\n확인 사항:")
        print("  1. 서버에서 ZMQ Relay가 실행 중인가요?")
        print("     ros2 launch so-arm-101_bridge bridge.launch.py zmq_host:='*'")
        print("  2. 방화벽이 5555 포트를 허용하나요?")
        print("  3. IP 주소가 올바른가요?")


def example_multiple_robots():
    """예제 3: 여러 로봇 제어"""
    print("="*60)
    print("예제 3: 여러 로봇 제어 (다른 포트 사용)")
    print("="*60)

    # 로봇 1 (포트 5555)
    robot1 = SO101Publisher(host='localhost', port=5555)

    # 로봇 2 (포트 5556) - 다른 로봇이 있다면
    # robot2 = SO101Publisher(host='localhost', port=5556)

    print("\n로봇 1 제어...")
    robot1.publish_joint_command({'shoulder_pan': 30}, use_degrees=True)
    time.sleep(1)

    # print("\n로봇 2 제어...")
    # robot2.publish_joint_command({'shoulder_pan': -30}, use_degrees=True)

    robot1.close()
    # robot2.close()

    print("\n✓ 완료!")


def example_trajectory():
    """예제 4: 궤적 실행"""
    print("="*60)
    print("예제 4: 궤적 제어")
    print("="*60)

    pub = SO101Publisher(host='localhost', port=5555)

    import math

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

    # 도를 라디안으로 변환
    for point in trajectory:
        point['positions'] = {
            name: math.radians(deg) for name, deg in point['positions'].items()
        }

    print("\n궤적 전송 중...")
    pub.publish_joint_trajectory(trajectory)

    print("궤적 실행 중... (6초)")
    time.sleep(7)

    pub.close()
    print("\n✓ 완료!")


def main():
    print("""
╔═══════════════════════════════════════════════════════════════╗
║   SO-ARM-101 원격 제어 예제                                   ║
╚═══════════════════════════════════════════════════════════════╝

이 스크립트를 실행하기 전에:

1. 서버 컴퓨터에서 ROS2 Bridge 실행:
   ros2 launch so-arm-101_bridge bridge.launch.py zmq_host:="*"

2. 이 스크립트 실행:
   python remote_control_example.py

예제를 선택하세요:
  1. 로컬 제어 (같은 컴퓨터)
  2. 원격 제어 (다른 컴퓨터)
  3. 여러 로봇 제어
  4. 궤적 제어
  q. 종료
""")

    while True:
        choice = input("선택 (1-4, q): ").strip()

        if choice == '1':
            example_local_control()
        elif choice == '2':
            example_remote_control()
        elif choice == '3':
            example_multiple_robots()
        elif choice == '4':
            example_trajectory()
        elif choice.lower() == 'q':
            print("\n종료합니다.")
            break
        else:
            print("잘못된 선택입니다. 1-4 또는 q를 입력하세요.")

        print("\n" + "="*60 + "\n")


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n사용자에 의해 중단되었습니다.")
    except Exception as e:
        print(f"\n에러 발생: {e}")
        import traceback
        traceback.print_exc()
