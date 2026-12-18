"""ZoomGround-Guard: Inference-time GUI grounding safety gateway and Coarse-to-Fine Crop-Zoom runtime."""

from .calibration import AnchorCase, CalibrationReport, run_calibration_preflight
from .contract import CoordSpace, FrameSpec, GroundingOutcome, parse_grounding_payload
from .metrics import evaluate_outcomes, paired_screenshot_bootstrap
from .zoom_engine import CropWindow, ZoomExecution, execute_crop_zoom

__all__ = [
    "AnchorCase",
    "CalibrationReport",
    "CoordSpace",
    "CropWindow",
    "FrameSpec",
    "GroundingOutcome",
    "ZoomExecution",
    "evaluate_outcomes",
    "execute_crop_zoom",
    "paired_screenshot_bootstrap",
    "parse_grounding_payload",
    "run_calibration_preflight",
]
