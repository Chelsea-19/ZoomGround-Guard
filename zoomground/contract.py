"""Strict coordinate-space decoding and dry-run safety policy. Read-only: never clicks real UIs."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
import math
from typing import Literal, Sequence

CoordSpace = Literal["permille", "resized_px", "original_px", "unit"]
AbstainCode = Literal["not_found", "ambiguous", "occluded", "unsafe_action"]
OutcomeStatus = Literal["located", "abstain", "invalid", "error"]

VALID_SPACES: frozenset[str] = frozenset({"permille", "resized_px", "original_px", "unit"})
VALID_ABSTAIN_CODES: frozenset[str] = frozenset({"not_found", "ambiguous", "occluded", "unsafe_action"})


def _validate_size(size: Sequence[int]) -> tuple[int, int]:
    if len(size) != 2 or any(type(v) is not int or not (1 <= v <= 1_000_000) for v in size):
        raise ValueError(f"Expected positive integer (width, height), got {size!r}")
    return int(size[0]), int(size[1])


@dataclass(frozen=True)
class FrameSpec:
    """Explicit single-frame coordinate contract. Width-first (width, height)."""

    original_size: tuple[int, int]
    space: CoordSpace
    resized_size: tuple[int, int] | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "original_size", _validate_size(self.original_size))
        if self.space not in VALID_SPACES:
            raise ValueError(f"Unsupported coordinate space: {self.space!r}")
        if self.space == "resized_px":
            if self.resized_size is None:
                raise ValueError("resized_size is required when space='resized_px'")
            object.__setattr__(self, "resized_size", _validate_size(self.resized_size))
        elif self.resized_size is not None:
            raise ValueError("resized_size must be None unless space='resized_px'")

    @classmethod
    def from_patch_grid(
        cls,
        original_size: tuple[int, int],
        grid_thw: Sequence[int],
        patch_size: int,
    ) -> "FrameSpec":
        if len(grid_thw) != 3:
            raise ValueError("grid_thw must have length 3 (t, h, w)")
        t, h, w = grid_thw
        if type(t) is not int or t != 1 or type(patch_size) is not int or patch_size <= 0:
            raise ValueError("Expected single still image (t=1) and positive integer patch_size")
        return cls(original_size=original_size, space="resized_px", resized_size=(int(w) * patch_size, int(h) * patch_size))

    @property
    def domain_extent(self) -> tuple[int, int]:
        if self.space == "resized_px":
            assert self.resized_size is not None
            return self.resized_size
        if self.space == "permille":
            return (1000, 1000)
        if self.space == "unit":
            return (1, 1)
        return self.original_size


@dataclass(frozen=True)
class GroundingOutcome:
    """Immutable read-only localization result returned by the safety gateway."""

    status: OutcomeStatus
    reason: str
    point: tuple[int, int] | None = None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    out = dict(pairs)
    if len(out) != len(pairs):
        raise ValueError("duplicate_json_key")
    return out


def _reject_non_finite(_: str) -> object:
    raise ValueError("non_finite_number")


def _all_finite_numbers(values: Sequence[object]) -> bool:
    return all(type(v) in (int, float) and math.isfinite(float(v)) for v in values)


def parse_grounding_payload(
    raw_text: str | None,
    frame: FrameSpec,
    *,
    allow_legacy_array: bool = False,
) -> GroundingOutcome:
    """Strictly parse and reproject a model response into original image pixels without clamping.

    Out-of-bounds predictions are ALWAYS rejected as status='invalid' rather than silently clamped
    onto screen borders where edge widgets could receive false hits.
    """
    if raw_text is None:
        return GroundingOutcome("error", "generation_failed")
    if not isinstance(raw_text, str):
        return GroundingOutcome("invalid", "non_string")
    stripped = raw_text.strip()
    if not (1 <= len(stripped) <= 512):
        return GroundingOutcome("invalid", "length_out_of_range")

    try:
        payload = json.loads(
            stripped,
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_non_finite,
        )
    except (ValueError, RecursionError, OverflowError):
        return GroundingOutcome("invalid", "json_syntax")

    if allow_legacy_array and isinstance(payload, list) and len(payload) in (2, 4):
        payload = {"space": frame.space, "point" if len(payload) == 2 else "box": payload}

    if not isinstance(payload, dict):
        return GroundingOutcome("invalid", "expected_object")

    if set(payload) == {"abstain"}:
        code = payload["abstain"]
        if isinstance(code, str) and code in VALID_ABSTAIN_CODES:
            return GroundingOutcome("abstain", code)
        return GroundingOutcome("invalid", "unknown_abstain_code")

    if payload.get("space") != frame.space:
        return GroundingOutcome("invalid", "space_mismatch")

    geom_key = "point" if "point" in payload else "box"
    if set(payload) != {"space", geom_key}:
        return GroundingOutcome("invalid", "unexpected_fields")

    coords = payload[geom_key]
    expected_len = 2 if geom_key == "point" else 4
    if not isinstance(coords, list) or len(coords) != expected_len or not _all_finite_numbers(coords):
        return GroundingOutcome("invalid", "invalid_coordinates")

    ext_w, ext_h = frame.domain_extent
    if geom_key == "box":
        x1, y1, x2, y2 = [float(v) for v in coords]
        if not (0.0 <= x1 < x2 <= ext_w and 0.0 <= y1 < y2 <= ext_h):
            return GroundingOutcome("invalid", "box_out_of_bounds")
        cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
    else:
        cx, cy = float(coords[0]), float(coords[1])
        if frame.space in ("permille", "unit"):
            if not (0.0 <= cx <= ext_w and 0.0 <= cy <= ext_h):
                return GroundingOutcome("invalid", "point_out_of_bounds")
        else:
            if not (0.0 <= cx < ext_w and 0.0 <= cy < ext_h):
                return GroundingOutcome("invalid", "point_out_of_bounds")

    orig_w, orig_h = frame.original_size
    px = min(orig_w - 1, round(cx * orig_w / ext_w))
    py = min(orig_h - 1, round(cy * orig_h / ext_h))
    return GroundingOutcome("located", geom_key, (int(px), int(py)))
