# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository Overview

This repository contains two integrated packages for controlling SO-ARM robots:
- **lerobot_tommoro**: A fork of HuggingFace's LeRobot ML framework for robotics
- **so-arm-101_bridge**: A ROS2 bridge package for hardware communication

## Build and Development Commands

### LeRobot (lerobot_tommoro)

```bash
# Create environment
conda create -y -n lerobot python=3.10
conda activate lerobot
conda install ffmpeg -c conda-forge

# Install in development mode
cd lerobot_tommoro
pip install -e .

# Install with simulation environments
pip install -e ".[aloha, pusht, xarm]"

# Install with specific robot support
pip install -e ".[feetech]"      # SO-ARM motor support
pip install -e ".[smolvla]"      # SmolVLA policy
pip install -e ".[dev,test]"     # Development tools
```

### SO-ARM Bridge (ROS2)

```bash
# Build the ROS2 package (from ROS2 workspace root)
colcon build --packages-select so-arm-101_bridge
source install/setup.bash

# Launch the hardware bridge (ROS2 Topics → Hardware)
ros2 launch so-arm-101_bridge hardware_bridge.launch.py

# Launch with explicit port and calibration
ros2 launch so-arm-101_bridge hardware_bridge.launch.py \
    port:=/dev/ttyUSB0 \
    robot_type:=so101_follower \
    robot_id:=main \
    publish_rate:=100.0 \
    enable_torque_on_start:=true

# Launch with URDF auto-update from calibration
ros2 launch so-arm-101_bridge hardware_bridge.launch.py \
    urdf_file:=/path/to/robot.urdf \
    auto_update_urdf:=true
```

### Running Tests

```bash
# LeRobot unit tests
cd lerobot_tommoro
pytest

# Run a single test file
pytest tests/test_specific.py

# End-to-end policy tests (from Makefile)
make test-end-to-end DEVICE=cuda
make test-act-ete-train DEVICE=cuda
make test-diffusion-ete-train DEVICE=cuda
```

### Linting

```bash
# LeRobot uses ruff for linting
cd lerobot_tommoro
ruff check src/
ruff format src/
```

## Architecture

### Communication Flow

```
LeRobot Policy → FeetechMotorsBus → Serial → SO-ARM Hardware
                        OR
LeRobot → SO101Publisher (ZMQ) → ZMQRelayNode → ROS2 Topics → Hardware
```

### Key Components

**LeRobot Robot Classes** (`lerobot_tommoro/src/lerobot/robots/`):
- `so101_follower/so101_follower.py` - SO-101 arm controller (6-DOF, Feetech STS3215 motors)
- `so100_follower/so100_follower.py` - SO-100 arm controller
- Joint order: shoulder_pan, shoulder_lift, elbow_flex, wrist_flex, wrist_roll, gripper

**Motor Control Module** (`so-arm-101_bridge/so_arm_bridge/motors/`):
- `motors_bus.py` - Base MotorsBus abstract class
- `feetech/feetech.py` - FeetechMotorsBus for STS3215 servo control
- `feetech/tables.py` - Control tables, baudrate configs, model numbers
- Standalone motor control without ROS2 dependency

**ROS2 Bridge Nodes** (`so-arm-101_bridge/`):
- `so_arm_bridge/hardware_bridge_node.py` - ROS2 ↔ Hardware bridge with calibration
- `so_arm_bridge/python_bridge_node.py` - Direct ROS2 publisher/subscriber
- `so_arm_bridge/zmq_relay_node.py` - ZeroMQ to ROS2 relay (for conda environments)
- `scripts/conda_publisher.py` - Standalone ZMQ publisher (no ROS required)

**Calibration Module** (`so-arm-101_bridge/so_arm_bridge/calibration/`):
- `conversions.py` - Unit conversions (raw encoder ↔ radians)
- `calibration_loader.py` - LeRobot calibration JSON loader
- `urdf_limit_updater.py` - Auto-update URDF joint limits from calibration
- Calibration path: `~/.cache/huggingface/lerobot/calibration/robots/{robot_type}/{robot_id}.json`

**ROS2 Topics**:
- `/joint_states` - Published current joint states (radians)
- `/joint_states/command` - Subscribe for joint position commands (radians)
- `/joint_trajectory/command` - Subscribe for trajectory commands

### Policy Training and Evaluation

```bash
# Train a policy
python -m lerobot.scripts.train \
    --policy.type=act \
    --dataset.repo_id=lerobot/aloha_sim_transfer_cube_human \
    --output_dir=outputs/my_policy

# Evaluate a trained policy
python -m lerobot.scripts.eval \
    --policy.path=outputs/my_policy/checkpoints/last/pretrained_model \
    --env.type=aloha

# Visualize a dataset
python -m lerobot.scripts.visualize_dataset \
    --repo-id lerobot/pusht \
    --episode-index 0
```

### Direct Motor Control (No ROS2)

```python
from so_arm_bridge.motors import Motor, MotorNormMode
from so_arm_bridge.motors.feetech import FeetechMotorsBus

motors = {
    "shoulder_pan": Motor(id=1, model="sts3215", norm_mode=MotorNormMode.RANGE_M100_100),
    "gripper": Motor(id=6, model="sts3215", norm_mode=MotorNormMode.RANGE_0_100),
}
bus = FeetechMotorsBus(port="/dev/ttyUSB0", motors=motors)
bus.connect()
positions = bus.sync_read("Present_Position")
bus.sync_write("Goal_Position", {"shoulder_pan": 50.0})
bus.disconnect()
```

### Cross-Environment Control (Conda ↔ ROS2)

The ZMQ relay enables controlling ROS2-connected hardware from conda environments:

```python
# In conda environment (scripts/conda_publisher.py)
from so_arm_bridge.so101_publisher import SO101Publisher
pub = SO101Publisher()
pub.send_joint_positions([0.0, 0.5, -0.5, 0.3, 0.0, 0.1])
```

### Calibration and URDF Updates

```python
# Load calibration from LeRobot JSON
from so_arm_bridge.calibration import CalibrationLoader, URDFLimitUpdater

# Auto-find calibration file
calib_path = CalibrationLoader.find_calibration_file("so101_follower", "main")
calibration = CalibrationLoader.load_calibration(calib_path)

# Update URDF joint limits from calibration
updater = URDFLimitUpdater("robot.urdf")
updater.update_joint_limits(calibration)
updater.save("robot_calibrated.urdf")

# Unit conversions
from so_arm_bridge.calibration import raw_to_radians, radians_to_raw, RESOLUTION_STS3215

rad = raw_to_radians(2048)           # Center position → 0.0 radians
raw = radians_to_raw(1.5707963)      # π/2 radians → 3072 raw
```

## File Locations

- Robot configs: `lerobot_tommoro/src/lerobot/robots/*/config.py`
- Policy implementations: `lerobot_tommoro/src/lerobot/policies/`
- Training scripts: `lerobot_tommoro/src/lerobot/scripts/`
- Motor control: `so-arm-101_bridge/so_arm_bridge/motors/`
- Calibration module: `so-arm-101_bridge/so_arm_bridge/calibration/`
- Hardware bridge node: `so-arm-101_bridge/so_arm_bridge/hardware_bridge_node.py`
- Launch files: `so-arm-101_bridge/launch/`
- URDF model: `so-arm-101_bridge/urdf/so101_new_calib.urdf`
