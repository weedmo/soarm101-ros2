# SO-ARM-101 Bridge

ROS2 C++ bridge package for the SO-ARM-101 robot arm that provides URDF-based topic publishing and subscribing.

## Features

This package provides a bridge node that:

- **Publishes** joint states based on URDF configuration
  - `/joint_states` (sensor_msgs/JointState) - Current robot joint states
  - `/joint_trajectory` (trajectory_msgs/JointTrajectory) - Executed trajectories

- **Subscribes** to command topics
  - `/joint_states/command` (sensor_msgs/JointState) - Single-point joint position commands
  - `/joint_trajectory/command` (trajectory_msgs/JointTrajectory) - Multi-point trajectory commands

## Package Structure

```
so-arm-101_bridge/
├── CMakeLists.txt
├── package.xml
├── README.md
├── launch/
│   └── bridge.launch.py
├── src/
│   └── so101_bridge_node.cpp
├── so_arm_bridge/
│   ├── __init__.py
│   ├── python_bridge_node.py
│   ├── zmq_relay_node.py
│   └── motors/                    # Motor control module
│       ├── __init__.py
│       ├── motors_bus.py          # Base MotorsBus class
│       ├── errors.py              # Custom exceptions
│       ├── utils.py               # Encoding utilities
│       └── feetech/
│           ├── __init__.py
│           ├── feetech.py         # FeetechMotorsBus implementation
│           └── tables.py          # Control tables
└── urdf/
    ├── so101_new_calib.urdf
    └── assets/
        └── [STL mesh files]
```

## Dependencies

### System Requirements
- Ubuntu 22.04 LTS (Jammy Jellyfish)
- ROS2 Humble
- Python 3.10+

### ROS2 Packages
- rclcpp
- sensor_msgs
- trajectory_msgs
- urdf
- urdfdom

## Building

```bash
cd /path/to/your/ros2_ws
colcon build --packages-select so-arm-101_bridge
source install/setup.bash
```

## Usage

### Launch the bridge node

```bash
ros2 launch so-arm-101_bridge bridge.launch.py
```

### Launch with custom parameters

```bash
ros2 launch so-arm-101_bridge bridge.launch.py urdf_file:=/path/to/custom.urdf publish_rate:=100.0
```

### Send joint state commands

```bash
ros2 topic pub /joint_states/command sensor_msgs/msg/JointState "{
  name: ['shoulder_pan', 'shoulder_lift', 'elbow_flex', 'wrist_flex', 'wrist_roll', 'gripper'],
  position: [0.0, 0.5, -0.5, 0.3, 0.0, 0.1]
}"
```

### Monitor joint states

```bash
ros2 topic echo /joint_states
```

### Send trajectory commands

```bash
ros2 topic pub /joint_trajectory/command trajectory_msgs/msg/JointTrajectory "{
  joint_names: ['shoulder_pan', 'shoulder_lift', 'elbow_flex', 'wrist_flex', 'wrist_roll', 'gripper'],
  points: [
    {
      positions: [0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
      time_from_start: {sec: 0, nanosec: 0}
    },
    {
      positions: [1.0, 0.5, -0.5, 0.3, 0.0, 0.5],
      time_from_start: {sec: 2, nanosec: 0}
    }
  ]
}"
```

## Robot Configuration

The SO-ARM-101 has 6 degrees of freedom:

1. **shoulder_pan** - Base rotation joint
2. **shoulder_lift** - Shoulder pitch joint
3. **elbow_flex** - Elbow pitch joint
4. **wrist_flex** - Wrist pitch joint
5. **wrist_roll** - Wrist roll joint
6. **gripper** - Gripper open/close joint

Joint limits are automatically loaded from the URDF file.

## Parameters

- `urdf_file` (string): Path to the URDF file (default: package's so101_new_calib.urdf)
- `publish_rate` (double): Publishing frequency in Hz (default: 50.0)

## Topic Details

### Published Topics

- `/joint_states` (sensor_msgs/JointState)
  - Published at the rate specified by `publish_rate` parameter
  - Contains current position, velocity, and effort for all joints

- `/joint_trajectory` (trajectory_msgs/JointTrajectory)
  - Published when a trajectory command is received
  - Echoes the commanded trajectory for monitoring

### Subscribed Topics

- `/joint_states/command` (sensor_msgs/JointState)
  - Accepts target positions for joints
  - Node interpolates smoothly to commanded positions

- `/joint_trajectory/command` (trajectory_msgs/JointTrajectory)
  - Accepts multi-point trajectories
  - Currently executes to the final point (full trajectory execution can be enhanced)

## Motor Control Module

This package includes a standalone motor control module (adapted from LeRobot) that can directly control Feetech servo motors without ROS2.

### Direct Motor Control (No ROS required)

```python
from so_arm_bridge.motors import Motor, MotorNormMode
from so_arm_bridge.motors.feetech import FeetechMotorsBus

# Define motors (name: Motor(id, model, norm_mode))
motors = {
    "shoulder_pan": Motor(id=1, model="sts3215", norm_mode=MotorNormMode.RANGE_M100_100),
    "shoulder_lift": Motor(id=2, model="sts3215", norm_mode=MotorNormMode.RANGE_M100_100),
    "elbow_flex": Motor(id=3, model="sts3215", norm_mode=MotorNormMode.RANGE_M100_100),
    "wrist_flex": Motor(id=4, model="sts3215", norm_mode=MotorNormMode.RANGE_M100_100),
    "wrist_roll": Motor(id=5, model="sts3215", norm_mode=MotorNormMode.RANGE_M100_100),
    "gripper": Motor(id=6, model="sts3215", norm_mode=MotorNormMode.RANGE_0_100),
}

# Create motor bus and connect
bus = FeetechMotorsBus(port="/dev/ttyUSB0", motors=motors)
bus.connect()

# Read current positions (normalized)
positions = bus.sync_read("Present_Position")
print(f"Current positions: {positions}")

# Write goal positions
bus.sync_write("Goal_Position", {"shoulder_pan": 50.0, "gripper": 80.0})

# Disconnect when done
bus.disconnect()
```

### Motor Control Features

- **Sync Read/Write**: Efficient batch operations for multiple motors
- **Calibration**: Automatic calibration with min/max position limits
- **Normalization**: Convert between raw encoder values and user-friendly ranges
- **Torque Control**: Enable/disable torque with context managers
- **Port Scanning**: Find motors at different baudrates

## Integration with LeRobot

This bridge can be used alongside the LeRobot Python control system:

```bash
# Terminal 1: Launch the bridge
ros2 launch so-arm-101_bridge bridge.launch.py

# Terminal 2: Your LeRobot or other ROS2 control nodes
# ...
```

## Development

The bridge node implements simple proportional control for smooth motion interpolation. Current positions gradually approach target positions with a configurable gain.

For more advanced control (PID, trajectory interpolation, etc.), modify the `publishJointStates()` method in `so101_bridge_node.cpp`.

## License

MIT

## Maintainer

weed (jjoonmo0212@gmail.com)
