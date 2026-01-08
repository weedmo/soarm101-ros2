#!/usr/bin/env python3
# Copyright 2024 SO-ARM-101 Bridge Package
# Licensed under the Apache License, Version 2.0

"""
URDF Joint Limit Updater.

Updates URDF joint limits based on LeRobot calibration data.
This ensures that the URDF model reflects the actual physical limits
recorded during robot calibration.

Example usage:
    from so_arm_bridge.calibration import CalibrationLoader, URDFLimitUpdater

    # Load calibration
    calibration = CalibrationLoader.load_calibration("calibration.json")

    # Update URDF
    updater = URDFLimitUpdater("robot.urdf")
    updater.update_joint_limits(calibration)
    updater.save("robot_calibrated.urdf")
"""

import logging
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Optional, Tuple
from copy import deepcopy

from .conversions import calibration_range_to_radians, RESOLUTION_STS3215
from .calibration_loader import MotorCalibrationData

logger = logging.getLogger(__name__)


class URDFLimitUpdater:
    """
    Updates URDF joint limits from calibration data.

    This class parses a URDF file, updates the joint limits based on
    calibration data, and can save the updated URDF to a new file.
    """

    def __init__(self, urdf_path: str | Path):
        """
        Initialize the URDF limit updater.

        Args:
            urdf_path: Path to the URDF file

        Raises:
            FileNotFoundError: If URDF file doesn't exist
            ET.ParseError: If URDF is not valid XML
        """
        self.urdf_path = Path(urdf_path)

        if not self.urdf_path.is_file():
            raise FileNotFoundError(f"URDF file not found: {self.urdf_path}")

        logger.info(f"Loading URDF from: {self.urdf_path}")
        self.tree = ET.parse(self.urdf_path)
        self.root = self.tree.getroot()

        # Store original for comparison
        self._original_limits: Dict[str, Tuple[float, float]] = {}
        self._parse_current_limits()

    def _parse_current_limits(self) -> None:
        """Parse current joint limits from URDF."""
        for joint in self.root.findall(".//joint"):
            joint_name = joint.get("name")
            joint_type = joint.get("type")

            # Only process revolute and prismatic joints
            if joint_type not in ("revolute", "prismatic", "continuous"):
                continue

            limit = joint.find("limit")
            if limit is not None:
                lower = float(limit.get("lower", 0))
                upper = float(limit.get("upper", 0))
                self._original_limits[joint_name] = (lower, upper)
                logger.debug(f"  {joint_name}: [{lower:.4f}, {upper:.4f}] rad")

    def get_joint_names(self) -> list[str]:
        """
        Get list of joint names in the URDF.

        Returns:
            List of joint names (revolute/prismatic only)
        """
        return list(self._original_limits.keys())

    def get_current_limits(self) -> Dict[str, Tuple[float, float]]:
        """
        Get current joint limits.

        Returns:
            Dictionary mapping joint names to (lower, upper) limits in radians
        """
        limits = {}
        for joint in self.root.findall(".//joint"):
            joint_name = joint.get("name")
            joint_type = joint.get("type")

            if joint_type not in ("revolute", "prismatic"):
                continue

            limit = joint.find("limit")
            if limit is not None:
                lower = float(limit.get("lower", 0))
                upper = float(limit.get("upper", 0))
                limits[joint_name] = (lower, upper)

        return limits

    def update_joint_limit(
        self,
        joint_name: str,
        lower: float,
        upper: float
    ) -> bool:
        """
        Update a single joint's limits.

        Args:
            joint_name: Name of the joint to update
            lower: Lower limit in radians
            upper: Upper limit in radians

        Returns:
            True if joint was found and updated, False otherwise
        """
        for joint in self.root.findall(".//joint"):
            if joint.get("name") == joint_name:
                limit = joint.find("limit")
                if limit is None:
                    # Create limit element if it doesn't exist
                    limit = ET.SubElement(joint, "limit")
                    limit.set("effort", "10")
                    limit.set("velocity", "10")

                limit.set("lower", f"{lower:.6f}")
                limit.set("upper", f"{upper:.6f}")

                logger.debug(f"Updated {joint_name}: [{lower:.4f}, {upper:.4f}] rad")
                return True

        logger.warning(f"Joint '{joint_name}' not found in URDF")
        return False

    def update_joint_limits(
        self,
        calibration: Dict[str, MotorCalibrationData],
        resolution: int = RESOLUTION_STS3215,
        margin_percent: float = 0.0
    ) -> Dict[str, Tuple[float, float]]:
        """
        Update all joint limits from calibration data.

        Args:
            calibration: Dictionary mapping joint names to MotorCalibrationData
            resolution: Motor encoder resolution (default: 4096 for STS3215)
            margin_percent: Safety margin as percentage (0-100) to reduce range

        Returns:
            Dictionary of updated limits (joint_name -> (lower, upper))
        """
        updated_limits = {}

        for joint_name, calib in calibration.items():
            # Convert raw encoder range to radians
            lower, upper = calibration_range_to_radians(
                calib.range_min,
                calib.range_max,
                resolution,
                calib.homing_offset
            )

            # Apply safety margin
            if margin_percent > 0:
                range_size = upper - lower
                margin = range_size * (margin_percent / 100.0) / 2
                lower += margin
                upper -= margin

            # Update URDF
            if self.update_joint_limit(joint_name, lower, upper):
                updated_limits[joint_name] = (lower, upper)

        # Log summary
        logger.info(f"Updated {len(updated_limits)}/{len(calibration)} joint limits")

        return updated_limits

    def save(self, output_path: Optional[str | Path] = None) -> Path:
        """
        Save the updated URDF to file.

        Args:
            output_path: Output file path (default: overwrite original)

        Returns:
            Path to saved file
        """
        if output_path is None:
            output_path = self.urdf_path
        else:
            output_path = Path(output_path)

        # Ensure parent directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Write with XML declaration
        self.tree.write(
            output_path,
            encoding="utf-8",
            xml_declaration=True
        )

        # Add newline at end of file
        with open(output_path, "a") as f:
            f.write("\n")

        logger.info(f"Saved URDF to: {output_path}")
        return output_path

    def get_changes_summary(self) -> str:
        """
        Get a summary of changes made to joint limits.

        Returns:
            Human-readable summary string
        """
        current_limits = self.get_current_limits()
        lines = ["Joint Limit Changes:"]
        lines.append("-" * 70)
        lines.append(f"{'Joint':<20} {'Original':<24} {'Updated':<24}")
        lines.append("-" * 70)

        for joint_name in sorted(set(self._original_limits.keys()) | set(current_limits.keys())):
            orig = self._original_limits.get(joint_name, (0, 0))
            curr = current_limits.get(joint_name, (0, 0))

            orig_str = f"[{orig[0]:+.3f}, {orig[1]:+.3f}]"
            curr_str = f"[{curr[0]:+.3f}, {curr[1]:+.3f}]"

            changed = "*" if orig != curr else " "
            lines.append(f"{joint_name:<20} {orig_str:<24} {curr_str:<24} {changed}")

        lines.append("-" * 70)
        return "\n".join(lines)

    def generate_calibrated_urdf(
        self,
        calibration: Dict[str, MotorCalibrationData],
        output_path: str | Path,
        resolution: int = RESOLUTION_STS3215,
        add_comment: bool = True
    ) -> Path:
        """
        Generate a new calibrated URDF file.

        This is a convenience method that updates limits and saves in one call.

        Args:
            calibration: Calibration data
            output_path: Output file path
            resolution: Motor encoder resolution
            add_comment: Add comment about calibration source

        Returns:
            Path to generated file
        """
        # Update limits
        self.update_joint_limits(calibration, resolution)

        # Add comment if requested
        if add_comment:
            comment = ET.Comment(
                f" Joint limits updated from LeRobot calibration. "
                f"Resolution: {resolution} "
            )
            self.root.insert(0, comment)

        # Save
        return self.save(output_path)


def create_calibrated_urdf(
    urdf_path: str | Path,
    calibration_path: str | Path,
    output_path: Optional[str | Path] = None,
    resolution: int = RESOLUTION_STS3215
) -> Path:
    """
    Convenience function to create calibrated URDF from files.

    Args:
        urdf_path: Path to input URDF
        calibration_path: Path to calibration JSON
        output_path: Path for output URDF (default: {urdf_name}_calibrated.urdf)
        resolution: Motor encoder resolution

    Returns:
        Path to generated URDF file
    """
    from .calibration_loader import CalibrationLoader

    # Load calibration
    calibration = CalibrationLoader.load_calibration(calibration_path)

    # Determine output path
    if output_path is None:
        urdf_path = Path(urdf_path)
        output_path = urdf_path.parent / f"{urdf_path.stem}_calibrated.urdf"

    # Create updater and generate
    updater = URDFLimitUpdater(urdf_path)
    return updater.generate_calibrated_urdf(calibration, output_path, resolution)
