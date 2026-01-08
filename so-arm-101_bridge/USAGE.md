# SO-ARM-101 Bridge - Quick Start Guide

## Build the Package

```bash
cd /home/weed/soarm
colcon build --packages-select so-arm-101_bridge
source install/setup.bash
```

## Launch the Bridge

```bash
ros2 launch so-arm-101_bridge bridge.launch.py
```

## Test the Topics

### 1. Monitor published joint states

Open a new terminal:
```bash
source /home/weed/soarm/install/setup.bash
ros2 topic echo /joint_states
```

### 2. Send a simple joint command

```bash
source /home/weed/soarm/install/setup.bash
ros2 topic pub --once /joint_states/command sensor_msgs/msg/JointState "{
  name: ['shoulder_pan', 'shoulder_lift'],
  position: [0.5, 0.3]
}"
```

### 3. List all available topics

```bash
ros2 topic list
```

Expected output:
- `/joint_states`
- `/joint_states/command`
- `/joint_trajectory`
- `/joint_trajectory/command`

### 4. Check topic info

```bash
# Check joint_states topic
ros2 topic info /joint_states

# Check message type
ros2 interface show sensor_msgs/msg/JointState
```

## Example: Move All Joints

```bash
ros2 topic pub --once /joint_states/command sensor_msgs/msg/JointState "{
  name: ['shoulder_pan', 'shoulder_lift', 'elbow_flex', 'wrist_flex', 'wrist_roll', 'gripper'],
  position: [0.0, 0.5, -0.5, 0.3, 0.0, 0.1]
}"
```

## Example: Send Trajectory

```bash
ros2 topic pub --once /joint_trajectory/command trajectory_msgs/msg/JointTrajectory "{
  joint_names: ['shoulder_pan', 'shoulder_lift', 'elbow_flex'],
  points: [
    {
      positions: [0.0, 0.0, 0.0],
      time_from_start: {sec: 0}
    },
    {
      positions: [1.0, 0.5, -0.5],
      time_from_start: {sec: 2}
    },
    {
      positions: [0.0, 0.0, 0.0],
      time_from_start: {sec: 4}
    }
  ]
}"
```

## Integration with Existing System

If you already have the SO-101 Python subscriber running, you can connect them:

### Option 1: Bridge publishes, Python node subscribes
```bash
# Terminal 1: Run the C++ bridge
ros2 launch so-arm-101_bridge bridge.launch.py

# Terminal 2: Run your Python subscriber
ros2 run so101_ros2 so101_ros2_sub
```

The Python node will receive joint states from the C++ bridge.

### Option 2: Use different topic names
Modify the launch file to use different topics:
```python
parameters=[{
    'joint_states_topic': '/so101/joint_states',
    # ... other params
}]
```

## Debugging

### Check if node is running
```bash
ros2 node list
```

### Check node info
```bash
ros2 node info /so101_bridge_node
```

### View logs
```bash
ros2 run so-arm-101_bridge so101_bridge_node --ros-args --log-level debug
```

## Visualize in RViz

```bash
# Terminal 1: Launch bridge
ros2 launch so-arm-101_bridge bridge.launch.py

# Terminal 2: Launch RViz
rviz2

# In RViz:
# 1. Add -> RobotModel
# 2. Set Fixed Frame to "base_link"
# 3. The robot should appear
```

## Next Steps

- Integrate with your teleoperation system
- Add custom controllers
- Connect to hardware drivers
- Implement trajectory execution
- Add safety limits and monitoring
