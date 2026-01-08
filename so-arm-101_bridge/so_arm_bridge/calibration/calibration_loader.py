#!/usr/bin/env python3
# Copyright 2024 SO-ARM-101 Bridge Package
# Licensed under the Apache License, Version 2.0

"""
LeRobot calibration file loader.

Loads calibration data from JSON files created by LeRobot's calibration process.
The calibration files are typically stored in:
    ~/.cache/huggingface/lerobot/calibration/robots/{robot_type}/{robot_id}.json

Calibration data structure:
{
    "joint_name": {
        "id": int,           # Motor ID
        "drive_mode": int,   # Drive mode (0 or 1)
        "homing_offset": int, # Homing offset (raw encoder)
        "range_min": int,    # Minimum position (raw encoder)
        "range_max": int     # Maximum position (raw encoder)
    },
    ...
}
"""

import json
import logging
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional

logger = logging.getLogger(__name__)


@dataclass
class MotorCalibrationData:
    """Motor calibration data structure."""
    id: int
    drive_mode: int
    homing_offset: int
    range_min: int
    range_max: int

    @classmethod
    def from_dict(cls, data: dict) -> "MotorCalibrationData":
        """Create MotorCalibrationData from dictionary."""
        return cls(
            id=data["id"],
            drive_mode=data.get("drive_mode", 0),
            homing_offset=data.get("homing_offset", 0),
            range_min=data["range_min"],
            range_max=data["range_max"],
        )

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "drive_mode": self.drive_mode,
            "homing_offset": self.homing_offset,
            "range_min": self.range_min,
            "range_max": self.range_max,
        }


class CalibrationLoader:
    """
    Loader for LeRobot calibration files.

    Example usage:
        # Load from specific file
        calibration = CalibrationLoader.load_calibration("/path/to/calibration.json")

        # Find and load from default location
        calib_file = CalibrationLoader.find_calibration_file("so101_follower", "main")
        if calib_file:
            calibration = CalibrationLoader.load_calibration(calib_file)
    """

    # Default LeRobot calibration directory
    DEFAULT_CALIBRATION_BASE = Path.home() / ".cache" / "huggingface" / "lerobot" / "calibration"
    ROBOTS_SUBDIR = "robots"

    # Supported robot types
    SUPPORTED_ROBOTS = [
        "so101_follower",
        "so100_follower",
        "koch_follower",
        "viperx",
        "lekiwi",
    ]

    @classmethod
    def get_default_calibration_dir(cls, robot_type: str = "so101_follower") -> Path:
        """
        Get the default calibration directory for a robot type.

        Args:
            robot_type: Robot type name (e.g., "so101_follower")

        Returns:
            Path to the calibration directory
        """
        return cls.DEFAULT_CALIBRATION_BASE / cls.ROBOTS_SUBDIR / robot_type

    @classmethod
    def find_calibration_file(
        cls,
        robot_type: str = "so101_follower",
        robot_id: str = "main",
        search_paths: Optional[list[Path]] = None
    ) -> Optional[Path]:
        """
        Find calibration file in default or specified locations.

        Args:
            robot_type: Robot type name (e.g., "so101_follower")
            robot_id: Robot ID (default: "main")
            search_paths: Additional paths to search

        Returns:
            Path to calibration file if found, None otherwise
        """
        # Build list of paths to search
        paths_to_search = []

        # Add default location
        default_path = cls.get_default_calibration_dir(robot_type) / f"{robot_id}.json"
        paths_to_search.append(default_path)

        # Add additional search paths
        if search_paths:
            for base_path in search_paths:
                paths_to_search.append(base_path / f"{robot_id}.json")
                paths_to_search.append(base_path / robot_type / f"{robot_id}.json")

        # Check environment variable
        env_path = os.environ.get("LEROBOT_CALIBRATION_DIR")
        if env_path:
            env_base = Path(env_path)
            paths_to_search.insert(0, env_base / robot_type / f"{robot_id}.json")
            paths_to_search.insert(0, env_base / f"{robot_id}.json")

        # Search for file
        for path in paths_to_search:
            if path.is_file():
                logger.info(f"Found calibration file: {path}")
                return path

        logger.warning(
            f"Calibration file not found for robot_type='{robot_type}', robot_id='{robot_id}'. "
            f"Searched paths: {[str(p) for p in paths_to_search]}"
        )
        return None

    @classmethod
    def load_calibration(
        cls,
        filepath: str | Path
    ) -> Dict[str, MotorCalibrationData]:
        """
        Load calibration data from JSON file.

        Args:
            filepath: Path to calibration JSON file

        Returns:
            Dictionary mapping joint names to MotorCalibrationData

        Raises:
            FileNotFoundError: If file doesn't exist
            json.JSONDecodeError: If file is not valid JSON
            KeyError: If required fields are missing
        """
        filepath = Path(filepath)

        if not filepath.is_file():
            raise FileNotFoundError(f"Calibration file not found: {filepath}")

        logger.info(f"Loading calibration from: {filepath}")

        with open(filepath, "r") as f:
            data = json.load(f)

        calibration = {}
        for joint_name, joint_data in data.items():
            try:
                calibration[joint_name] = MotorCalibrationData.from_dict(joint_data)
                logger.debug(
                    f"  {joint_name}: id={joint_data['id']}, "
                    f"range=[{joint_data['range_min']}, {joint_data['range_max']}]"
                )
            except KeyError as e:
                raise KeyError(
                    f"Missing required field {e} in calibration for joint '{joint_name}'"
                )

        logger.info(f"Loaded calibration for {len(calibration)} joints")
        return calibration

    @classmethod
    def save_calibration(
        cls,
        calibration: Dict[str, MotorCalibrationData],
        filepath: str | Path,
        indent: int = 4
    ) -> None:
        """
        Save calibration data to JSON file.

        Args:
            calibration: Dictionary mapping joint names to MotorCalibrationData
            filepath: Output file path
            indent: JSON indentation (default: 4)
        """
        filepath = Path(filepath)
        filepath.parent.mkdir(parents=True, exist_ok=True)

        data = {name: calib.to_dict() for name, calib in calibration.items()}

        with open(filepath, "w") as f:
            json.dump(data, f, indent=indent)

        logger.info(f"Saved calibration to: {filepath}")

    @classmethod
    def list_calibrations(
        cls,
        robot_type: str = "so101_follower"
    ) -> list[Path]:
        """
        List available calibration files for a robot type.

        Args:
            robot_type: Robot type name

        Returns:
            List of calibration file paths
        """
        calib_dir = cls.get_default_calibration_dir(robot_type)

        if not calib_dir.is_dir():
            return []

        return sorted(calib_dir.glob("*.json"))

    @classmethod
    def validate_calibration(
        cls,
        calibration: Dict[str, MotorCalibrationData],
        expected_joints: Optional[list[str]] = None
    ) -> tuple[bool, list[str]]:
        """
        Validate calibration data.

        Args:
            calibration: Calibration data to validate
            expected_joints: List of expected joint names (optional)

        Returns:
            Tuple of (is_valid, list of error messages)
        """
        errors = []

        # Check for expected joints
        if expected_joints:
            missing = set(expected_joints) - set(calibration.keys())
            if missing:
                errors.append(f"Missing joints: {missing}")

            extra = set(calibration.keys()) - set(expected_joints)
            if extra:
                errors.append(f"Unexpected joints: {extra}")

        # Validate each joint
        for joint_name, calib in calibration.items():
            # Check range validity
            if calib.range_min >= calib.range_max:
                errors.append(
                    f"{joint_name}: range_min ({calib.range_min}) >= range_max ({calib.range_max})"
                )

            # Check motor ID validity
            if calib.id < 1 or calib.id > 253:
                errors.append(f"{joint_name}: invalid motor ID ({calib.id})")

            # Check drive mode
            if calib.drive_mode not in (0, 1):
                errors.append(f"{joint_name}: invalid drive_mode ({calib.drive_mode})")

        is_valid = len(errors) == 0
        return is_valid, errors


# Default joint names for SO-101
SO101_JOINT_NAMES = [
    "shoulder_pan",
    "shoulder_lift",
    "elbow_flex",
    "wrist_flex",
    "wrist_roll",
    "gripper",
]
