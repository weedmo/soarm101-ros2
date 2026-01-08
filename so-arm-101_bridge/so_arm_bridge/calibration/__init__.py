# Copyright 2024 SO-ARM-101 Bridge Package
# Licensed under the Apache License, Version 2.0

"""
Calibration module for SO-ARM-101 Bridge.

This module provides utilities for:
- Loading LeRobot calibration data from JSON files
- Converting between raw encoder values and radians
- Updating URDF joint limits from calibration data
"""

from .conversions import (
    RESOLUTION_STS3215,
    raw_to_radians,
    radians_to_raw,
    raw_to_degrees,
    degrees_to_raw,
    calibration_range_to_radians,
)
from .calibration_loader import CalibrationLoader
from .urdf_limit_updater import URDFLimitUpdater

__all__ = [
    "RESOLUTION_STS3215",
    "raw_to_radians",
    "radians_to_raw",
    "raw_to_degrees",
    "degrees_to_raw",
    "calibration_range_to_radians",
    "CalibrationLoader",
    "URDFLimitUpdater",
]
