"""SO-ARM-101 Python Bridge Package"""
__version__ = "0.2.0"

# Motor control imports
from .motors import Motor, MotorCalibration, MotorNormMode, MotorsBus
from .motors.feetech import FeetechMotorsBus

# Calibration imports
from .calibration import (
    CalibrationLoader,
    URDFLimitUpdater,
    raw_to_radians,
    radians_to_raw,
    calibration_range_to_radians,
    RESOLUTION_STS3215,
)

# rosbridge client (roslibpy-based)
# Note: requires roslibpy to be installed (pip install roslibpy)
try:
    from .roslib_client import SO101RoslibClient, SO101Publisher
except ImportError:
    # roslibpy not installed - client not available
    pass
