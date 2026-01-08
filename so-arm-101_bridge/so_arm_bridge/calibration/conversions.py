#!/usr/bin/env python3
# Copyright 2024 SO-ARM-101 Bridge Package
# Licensed under the Apache License, Version 2.0

"""
Unit conversion utilities for SO-ARM-101 motor control.

Provides conversions between:
- Raw encoder values (0 ~ resolution-1)
- Radians (center = 0)
- Degrees (center = 0)

STS3215 motor specifications:
- Resolution: 4096 steps (12-bit)
- Full rotation: 360 degrees
- Center position: 2048 (raw) = 0 (radians/degrees)
"""

import math
from typing import Tuple

# STS3215 motor resolution (12-bit encoder)
RESOLUTION_STS3215 = 4096

# Conversion constants
TWO_PI = 2.0 * math.pi


def raw_to_radians(
    raw: int,
    resolution: int = RESOLUTION_STS3215,
    homing_offset: int = 0
) -> float:
    """
    Convert raw encoder value to radians.

    The center position (resolution/2) maps to 0 radians.

    Args:
        raw: Raw encoder value (0 to resolution-1)
        resolution: Motor encoder resolution (default: 4096 for STS3215)
        homing_offset: Homing offset from calibration (default: 0)

    Returns:
        Position in radians (center = 0)

    Example:
        >>> raw_to_radians(2048)  # Center position
        0.0
        >>> raw_to_radians(3072)  # Quarter turn positive
        1.5707963267948966  # π/2
    """
    mid = resolution / 2.0
    # Apply homing offset: actual_position = raw + homing_offset
    adjusted_raw = raw + homing_offset
    return (adjusted_raw - mid) * (TWO_PI / resolution)


def radians_to_raw(
    rad: float,
    resolution: int = RESOLUTION_STS3215,
    homing_offset: int = 0
) -> int:
    """
    Convert radians to raw encoder value.

    Args:
        rad: Position in radians (center = 0)
        resolution: Motor encoder resolution (default: 4096 for STS3215)
        homing_offset: Homing offset from calibration (default: 0)

    Returns:
        Raw encoder value (0 to resolution-1)

    Example:
        >>> radians_to_raw(0.0)  # Center position
        2048
        >>> radians_to_raw(math.pi / 2)  # Quarter turn positive
        3072
    """
    mid = resolution / 2.0
    raw = rad * resolution / TWO_PI + mid
    # Remove homing offset for command value
    adjusted_raw = raw - homing_offset
    return int(round(adjusted_raw))


def raw_to_degrees(
    raw: int,
    resolution: int = RESOLUTION_STS3215,
    homing_offset: int = 0
) -> float:
    """
    Convert raw encoder value to degrees.

    Args:
        raw: Raw encoder value
        resolution: Motor encoder resolution
        homing_offset: Homing offset from calibration

    Returns:
        Position in degrees (center = 0)

    Example:
        >>> raw_to_degrees(2048)  # Center position
        0.0
        >>> raw_to_degrees(3072)  # Quarter turn
        90.0
    """
    return math.degrees(raw_to_radians(raw, resolution, homing_offset))


def degrees_to_raw(
    deg: float,
    resolution: int = RESOLUTION_STS3215,
    homing_offset: int = 0
) -> int:
    """
    Convert degrees to raw encoder value.

    Args:
        deg: Position in degrees (center = 0)
        resolution: Motor encoder resolution
        homing_offset: Homing offset from calibration

    Returns:
        Raw encoder value

    Example:
        >>> degrees_to_raw(0.0)  # Center position
        2048
        >>> degrees_to_raw(90.0)  # Quarter turn
        3072
    """
    return radians_to_raw(math.radians(deg), resolution, homing_offset)


def calibration_range_to_radians(
    range_min: int,
    range_max: int,
    resolution: int = RESOLUTION_STS3215,
    homing_offset: int = 0
) -> Tuple[float, float]:
    """
    Convert calibration range (min, max) to radians.

    This is used to calculate URDF joint limits from LeRobot calibration data.

    Args:
        range_min: Minimum position in raw encoder value
        range_max: Maximum position in raw encoder value
        resolution: Motor encoder resolution
        homing_offset: Homing offset from calibration

    Returns:
        Tuple of (lower_limit, upper_limit) in radians

    Example:
        >>> calibration_range_to_radians(500, 3500)
        (-2.379..., 2.226...)
    """
    lower = raw_to_radians(range_min, resolution, homing_offset)
    upper = raw_to_radians(range_max, resolution, homing_offset)

    # Ensure lower < upper
    if lower > upper:
        lower, upper = upper, lower

    return (lower, upper)


def normalized_to_radians(
    normalized: float,
    range_min: int,
    range_max: int,
    resolution: int = RESOLUTION_STS3215,
    norm_mode: str = "range_m100_100"
) -> float:
    """
    Convert normalized value to radians.

    LeRobot uses normalized values (-100 to 100 or 0 to 100) internally.
    This converts them to radians for ROS2 compatibility.

    Args:
        normalized: Normalized value
        range_min: Calibration range minimum (raw)
        range_max: Calibration range maximum (raw)
        resolution: Motor encoder resolution
        norm_mode: Normalization mode ("range_m100_100", "range_0_100", "degrees")

    Returns:
        Position in radians
    """
    mid = resolution / 2.0

    if norm_mode == "range_m100_100":
        # -100 to 100 maps to range_min to range_max
        raw = ((normalized + 100) / 200) * (range_max - range_min) + range_min
    elif norm_mode == "range_0_100":
        # 0 to 100 maps to range_min to range_max
        raw = (normalized / 100) * (range_max - range_min) + range_min
    elif norm_mode == "degrees":
        # Direct degrees conversion
        return math.radians(normalized)
    else:
        raise ValueError(f"Unknown norm_mode: {norm_mode}")

    return (raw - mid) * (TWO_PI / resolution)


def radians_to_normalized(
    rad: float,
    range_min: int,
    range_max: int,
    resolution: int = RESOLUTION_STS3215,
    norm_mode: str = "range_m100_100"
) -> float:
    """
    Convert radians to normalized value.

    Args:
        rad: Position in radians
        range_min: Calibration range minimum (raw)
        range_max: Calibration range maximum (raw)
        resolution: Motor encoder resolution
        norm_mode: Normalization mode

    Returns:
        Normalized value
    """
    mid = resolution / 2.0
    raw = rad * resolution / TWO_PI + mid

    if norm_mode == "range_m100_100":
        return ((raw - range_min) / (range_max - range_min)) * 200 - 100
    elif norm_mode == "range_0_100":
        return ((raw - range_min) / (range_max - range_min)) * 100
    elif norm_mode == "degrees":
        return math.degrees(rad)
    else:
        raise ValueError(f"Unknown norm_mode: {norm_mode}")
