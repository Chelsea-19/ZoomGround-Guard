"""Failure-mode diagnostics (localization vs coordinate-conversion vs parsing) and adaptive Crop-Zoom."""

from __future__ import annotations

import json
import math
from typing import Any, Literal, Sequence

from .contract import FrameSpec, GroundingOutcome, parse_grounding_payload
from .zoom_engine import CropWindow, build_zoom_window

FailureCategory = Literal[
    "ok",
    "model_localization_failure",
    "coordinate_conversion_failure",
    "parsing_failure",
    "ambiguous_target",
    "missing_target",
]


def _box_center(box: Sequence[float]) -> tuple[float, float]:
    return ((float(box[0]) + float(box[2])) / 2.0, (float(box[1]) + float(box[3])) / 2.0)


def point_to_box_center_px_error(point: Sequence[float] | None, target_box: Sequence[float] | None) -> float | None:
    if point is None or target_box is None:
        return None
    cx, cy = _box_center(target_box)
    return round(math.hypot(float(point[0]) - cx, float(point[1]) - cy), 2)


def _hits(point: tuple[int, int] | None, box: Sequence[float] | None) -> bool:
    if point is None or box is None:
        return False
    return float(box[0]) <= point[0] < float(box[2]) and float(box[1]) <= point[1] < float(box[3])


def classify_grounding_failure(
    raw_text: str | None,
    outcome: GroundingOutcome,
    frame: FrameSpec,
    target_box: Sequence[float] | None,
    *,
    alt_resized_size: tuple[int, int] | None = None,
) -> FailureCategory:
    """Distinguish localization error from coordinate-space mismatch, parsing failure, and absent targets."""
    if target_box is None:
        if outcome.status == "abstain":
            return "ok"
        if outcome.status == "invalid":
            return "parsing_failure"
        return "missing_target"

    if outcome.status == "located" and _hits(outcome.point, target_box):
        return "ok"

    if outcome.status == "abstain":
        return "ambiguous_target" if outcome.reason == "ambiguous" else "missing_target"

    # Try re-interpreting the raw JSON coordinates in alternate coordinate spaces to detect conversion bugs.
    if raw_text:
        cleaned = raw_text.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`").removeprefix("json").strip()
        try:
            obj = json.loads(cleaned)
            coords = None
            if isinstance(obj, list) and len(obj) in (2, 4):
                coords = obj
            elif isinstance(obj, dict):
                coords = obj.get("point") or obj.get("box")
            if isinstance(coords, list) and len(coords) in (2, 4):
                alt_spaces: list[FrameSpec] = [
                    FrameSpec(frame.original_size, "permille"),
                    FrameSpec(frame.original_size, "original_px"),
                    FrameSpec(frame.original_size, "unit"),
                ]
                rsize = alt_resized_size or frame.resized_size
                if rsize is not None:
                    alt_spaces.append(FrameSpec(frame.original_size, "resized_px", resized_size=rsize))
                for alt in alt_spaces:
                    if alt.space == frame.space:
                        continue
                    test_raw = json.dumps(
                        {"space": alt.space, "point" if len(coords) == 2 else "box": coords}
                    )
                    alt_out = parse_grounding_payload(test_raw, alt)
                    if alt_out.status == "located" and _hits(alt_out.point, target_box):
                        return "coordinate_conversion_failure"
        except Exception:
            pass

    if outcome.status in ("invalid", "error"):
        return "parsing_failure"
    return "model_localization_failure"


def build_adaptive_zoom_window(
    center: tuple[int, int],
    original_size: tuple[int, int],
    *,
    high_res_threshold_px: int = 3000,
    high_res_fraction: float = 0.25,
    standard_fraction: float = 0.35,
    min_side_px: int = 640,
) -> CropWindow:
    """Use tighter zoom crops on ultra-wide / 4K+ screens where icons occupy <0.1% of frame area."""
    w, h = original_size
    frac = high_res_fraction if max(w, h) >= high_res_threshold_px else standard_fraction
    return build_zoom_window(center, original_size, zoom_fraction=frac, min_side_px=min_side_px)


def target_area_bucket(target_box: Sequence[float] | None, orig_size: Sequence[int]) -> str:
    """Classify UI target relative area into small (<0.15%), medium (0.15%-0.8%), large (>0.8%)."""
    if target_box is None:
        return "synthetic_absent"
    bw = max(0.0, float(target_box[2]) - float(target_box[0]))
    bh = max(0.0, float(target_box[3]) - float(target_box[1]))
    ratio = (bw * bh) / max(1.0, float(orig_size[0]) * float(orig_size[1]))
    if ratio < 0.0015:
        return "tiny (<0.15% area)"
    if ratio < 0.008:
        return "medium (0.15%-0.8%)"
    return "large (>0.8% area)"


def compute_extended_metrics(events: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Compute selective accuracy, coverage, invalid rate, and mean pixel error separately for targets vs absent."""
    targets = [e for e in events if e.get("target") is not None]
    absent = [e for e in events if e.get("target") is None]
    located_targets = [e for e in targets if e.get("point") is not None]
    target_hits = sum(1 for e in targets if e.get("hit"))
    px_errs = [
        err
        for e in located_targets
        if (err := point_to_box_center_px_error(e.get("point"), e.get("target"))) is not None
    ]
    absent_false = sum(1 for e in absent if e.get("point") is not None)
    invalids = sum(1 for e in events if e.get("status") == "invalid")
    return {
        "n_targets": len(targets),
        "n_synthetic_absent": len(absent),
        "target_hit_rate": round(target_hits / len(targets), 4) if targets else None,
        "target_coverage": round(len(located_targets) / len(targets), 4) if targets else None,
        "selective_accuracy": round(target_hits / len(located_targets), 4) if located_targets else None,
        "synthetic_absent_flr": round(absent_false / len(absent), 4) if absent else None,
        "synthetic_absent_false_count": absent_false,
        "invalid_output_rate": round(invalids / len(events), 4) if events else None,
        "mean_pixel_error": round(sum(px_errs) / len(px_errs), 1) if px_errs else None,
    }
