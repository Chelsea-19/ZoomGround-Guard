"""Coarse-to-Fine Crop-Zoom inference engine with exact inverse coordinate reprojection."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import time
from typing import Callable

from .contract import CoordSpace, FrameSpec, GroundingOutcome, parse_grounding_payload


@dataclass(frozen=True)
class CropWindow:
    """Half-open local zoom region [left, top, right, bottom) in original image pixels."""

    left: int
    top: int
    right: int
    bottom: int
    original_size: tuple[int, int]

    def __post_init__(self) -> None:
        w, h = self.original_size
        if not (0 <= self.left < self.right <= w and 0 <= self.top < self.bottom <= h):
            raise ValueError(
                f"Invalid crop window {(self.left, self.top, self.right, self.bottom)} for {self.original_size}"
            )

    @property
    def size(self) -> tuple[int, int]:
        return (self.right - self.left, self.bottom - self.top)

    @property
    def box_xyxy(self) -> list[int]:
        return [self.left, self.top, self.right, self.bottom]

    def inverse_map_point(self, local_point: tuple[int, int]) -> tuple[int, int]:
        lx, ly = local_point
        cw, ch = self.size
        if not (0 <= lx < cw and 0 <= ly < ch):
            raise ValueError(f"Local point {local_point} outside crop size {self.size}")
        return (self.left + lx, self.top + ly)


def build_zoom_window(
    center: tuple[int, int],
    original_size: tuple[int, int],
    *,
    zoom_fraction: float = 0.35,
    min_side_px: int = 512,
) -> CropWindow:
    """Center a bounded local zoom crop around the Stage-1 coarse candidate pixel."""
    if not (0.10 <= zoom_fraction <= 1.0):
        raise ValueError("zoom_fraction must be within [0.10, 1.0]")
    w, h = original_size
    cx, cy = center
    if not (0 <= cx < w and 0 <= cy < h):
        raise ValueError(f"Coarse center {center} outside original image {original_size}")
    cw = min(w, max(min_side_px, round(w * zoom_fraction)))
    ch = min(h, max(min_side_px, round(h * zoom_fraction)))
    left = max(0, min(w - cw, cx - cw // 2))
    top = max(0, min(h - ch, cy - ch // 2))
    return CropWindow(left=left, top=top, right=left + cw, bottom=top + ch, original_size=original_size)


@dataclass(frozen=True)
class ZoomExecution:
    original_size: tuple[int, int]
    space: CoordSpace
    stage1_coarse: GroundingOutcome
    crop_window: CropWindow | None
    stage2_local: GroundingOutcome | None
    final_outcome: GroundingOutcome
    model_calls: int
    latency_ms: float

    def to_dict(self) -> dict[str, object]:
        return {
            "original_size": list(self.original_size),
            "space": self.space,
            "stage1_coarse": self.stage1_coarse.to_dict(),
            "crop_window": self.crop_window.box_xyxy if self.crop_window else None,
            "stage2_local": self.stage2_local.to_dict() if self.stage2_local else None,
            "final_outcome": self.final_outcome.to_dict(),
            "model_calls": self.model_calls,
            "latency_ms": round(self.latency_ms, 2),
        }


def execute_crop_zoom(
    original_size: tuple[int, int],
    *,
    space: CoordSpace,
    stage1_predict: Callable[[FrameSpec], tuple[str | None, FrameSpec]],
    stage2_predict: Callable[[CropWindow, FrameSpec], tuple[str | None, FrameSpec]],
    zoom_fraction: float = 0.35,
    min_side_px: int = 512,
    allow_legacy_array: bool = False,
    fallback_to_coarse_on_fine_invalid: bool = True,
) -> ZoomExecution:
    """Execute Stage-1 full-frame localization followed by Stage-2 local Crop-Zoom refinement.

    Automatically skips Stage-2 (saving 50% calls) when Stage-1 abstains or fails.
    """
    t0 = time.perf_counter()
    init_frame = FrameSpec(original_size, space) if space != "resized_px" else FrameSpec(original_size, "original_px")
    raw1, resolved_frame1 = stage1_predict(init_frame)
    coarse = parse_grounding_payload(raw1, resolved_frame1, allow_legacy_array=allow_legacy_array)

    if coarse.point is None:
        return ZoomExecution(
            original_size=original_size,
            space=space,
            stage1_coarse=coarse,
            crop_window=None,
            stage2_local=None,
            final_outcome=coarse,
            model_calls=1,
            latency_ms=(time.perf_counter() - t0) * 1000.0,
        )

    window = build_zoom_window(
        coarse.point,
        original_size,
        zoom_fraction=zoom_fraction,
        min_side_px=min_side_px,
    )
    init_frame2 = FrameSpec(window.size, space) if space != "resized_px" else FrameSpec(window.size, "original_px")
    raw2, resolved_frame2 = stage2_predict(window, init_frame2)
    local_out = parse_grounding_payload(raw2, resolved_frame2, allow_legacy_array=allow_legacy_array)

    if local_out.point is not None:
        mapped = window.inverse_map_point(local_out.point)
        final = GroundingOutcome("located", f"zoom:{local_out.reason}", mapped)
    elif local_out.status == "abstain":
        # Stage-2 zooming revealed the target is absent/ambiguous inside the region.
        final = local_out
    elif fallback_to_coarse_on_fine_invalid:
        final = GroundingOutcome("located", f"coarse_fallback:{local_out.reason}", coarse.point)
    else:
        final = local_out

    return ZoomExecution(
        original_size=original_size,
        space=space,
        stage1_coarse=coarse,
        crop_window=window,
        stage2_local=local_out,
        final_outcome=final,
        model_calls=2,
        latency_ms=(time.perf_counter() - t0) * 1000.0,
    )
