"""Startup anchor calibration preflight to detect model coordinate-space miscalibration early."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Callable, Sequence

from .contract import FrameSpec, GroundingOutcome, parse_grounding_payload


@dataclass(frozen=True)
class AnchorCase:
    case_id: str
    frame: FrameSpec
    target_box: tuple[float, float, float, float]  # half-open [l, t, r, b) in original pixels
    instruction: str


@dataclass(frozen=True)
class CalibrationReport:
    model_name: str
    declared_space: str
    passed: bool
    hits: int
    total: int
    invalid_count: int
    details: list[dict[str, object]]

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def run_calibration_preflight(
    model_name: str,
    anchors: Sequence[AnchorCase],
    predict_fn: Callable[[AnchorCase], str | None],
    *,
    allow_legacy_array: bool = False,
    min_pass_rate: float = 1.0,
) -> CalibrationReport:
    """Verify a model's actual emitted coordinate space on known anchor targets before benchmarking."""
    if not anchors:
        raise ValueError("Provide at least one calibration anchor case")
    hits = 0
    invalids = 0
    details: list[dict[str, object]] = []
    for anchor in anchors:
        raw = predict_fn(anchor)
        outcome: GroundingOutcome = parse_grounding_payload(
            raw,
            anchor.frame,
            allow_legacy_array=allow_legacy_array,
        )
        l, t, r, b = anchor.target_box
        hit = (
            outcome.point is not None
            and l <= outcome.point[0] < r
            and t <= outcome.point[1] < b
        )
        hits += int(hit)
        invalids += int(outcome.status == "invalid")
        details.append(
            {
                "case_id": anchor.case_id,
                "status": outcome.status,
                "reason": outcome.reason,
                "point": outcome.point,
                "hit": hit,
            }
        )
    declared_space = anchors[0].frame.space
    return CalibrationReport(
        model_name=model_name,
        declared_space=declared_space,
        passed=(hits / len(anchors)) >= min_pass_rate,
        hits=hits,
        total=len(anchors),
        invalid_count=invalids,
        details=details,
    )
