"""Deterministic synthetic-screenshot coordinate conversion & failure-diagnosis regression tests."""

from __future__ import annotations

import json
from PIL import Image, ImageDraw

from zoomground.contract import FrameSpec, parse_grounding_payload
from zoomground.diagnostics import (
    build_adaptive_zoom_window,
    classify_grounding_failure,
    compute_extended_metrics,
    target_area_bucket,
)
from zoomground.zoom_engine import execute_crop_zoom


def _make_synthetic_ui_image(size: tuple[int, int], box: tuple[int, int, int, int]) -> Image.Image:
    img = Image.new("RGB", size, color=(20, 24, 30))
    draw = ImageDraw.Draw(img)
    draw.rectangle(box, fill=(56, 189, 248), outline=(255, 255, 255), width=2)
    return img


def test_known_coordinate_roundtrip_across_all_four_spaces():
    orig = (3840, 2160)
    resized = (1344, 756)  # 96x54 patches at patch_size=14
    target = (3100, 640, 3140, 720)  # center = (3120, 680)
    img = _make_synthetic_ui_image(orig, target)
    assert img.size == orig

    cx, cy = 3120.0, 680.0
    cases = [
        (FrameSpec(orig, "permille"), {"space": "permille", "point": [round(cx * 1000 / orig[0]), round(cy * 1000 / orig[1])]}),
        (FrameSpec(orig, "unit"), {"space": "unit", "point": [cx / orig[0], cy / orig[1]]}),
        (FrameSpec.from_patch_grid(orig, (1, 54, 96), 14), {"space": "resized_px", "point": [round(cx * resized[0] / orig[0]), round(cy * resized[1] / orig[1])]}),
        (FrameSpec(orig, "original_px"), {"space": "original_px", "point": [3120, 680]}),
    ]
    for frame, payload in cases:
        out = parse_grounding_payload(json.dumps(payload), frame)
        assert out.status == "located"
        assert out.point is not None
        assert target[0] <= out.point[0] < target[2]
        assert target[1] <= out.point[1] < target[3]


def test_crop_zoom_inverse_mapping_on_5k_synthetic_screenshot():
    orig = (5120, 1440)
    target = (4840, 640, 4880, 668)  # tiny icon on far-right of 5K ultrawide
    img = _make_synthetic_ui_image(orig, target)
    assert target_area_bucket(target, orig) == "tiny (<0.15% area)"

    win = build_adaptive_zoom_window((4900, 650), orig)
    cropped = img.crop(tuple(win.box_xyxy))
    assert cropped.size == win.size

    # Target center in crop-local permille coordinates
    local_cx = 4860 - win.left
    local_cy = 654 - win.top
    local_permille = [round(local_cx * 1000 / win.size[0]), round(local_cy * 1000 / win.size[1])]

    res = execute_crop_zoom(
        orig,
        space="permille",
        stage1_predict=lambda f: (json.dumps({"space": "permille", "point": [957, 451]}), f),
        stage2_predict=lambda w, f: (json.dumps({"space": "permille", "point": local_permille}), f),
        zoom_fraction=0.25,
        min_side_px=640,
    )
    assert res.final_outcome.status == "located"
    assert res.final_outcome.point is not None
    px, py = res.final_outcome.point
    assert target[0] <= px < target[2] and target[1] <= py < target[3]


def test_failure_taxonomy_separates_coord_conversion_from_parsing_and_localization():
    orig = (3840, 2160)
    resized = (1344, 756)
    target = (1900, 1060, 1940, 1100)  # dead center -> permille (500, 500), resized_px (672, 378)
    frame_resized = FrameSpec(orig, "resized_px", resized_size=resized)

    # 1. Model emitted permille [500, 500] when contract expected resized_px -> coordinate_conversion_failure!
    raw_permille_leak = json.dumps([500, 500])
    out1 = parse_grounding_payload(raw_permille_leak, frame_resized, allow_legacy_array=True)
    assert classify_grounding_failure(raw_permille_leak, out1, frame_resized, target) == "coordinate_conversion_failure"

    # 2. Model emitted prose / invalid JSON -> parsing_failure!
    raw_prose = "The button is near the top right corner at (500, 500)."
    out2 = parse_grounding_payload(raw_prose, frame_resized, allow_legacy_array=True)
    assert classify_grounding_failure(raw_prose, out2, frame_resized, target) == "parsing_failure"

    # 3. Valid resized_px point far away -> model_localization_failure!
    raw_wrong = json.dumps([50, 50])
    out3 = parse_grounding_payload(raw_wrong, frame_resized, allow_legacy_array=True)
    assert classify_grounding_failure(raw_wrong, out3, frame_resized, target) == "model_localization_failure"

    # 4. Synthetic absent target with false click -> missing_target!
    assert classify_grounding_failure(raw_wrong, out3, frame_resized, None) == "missing_target"

    ext = compute_extended_metrics([
        {"target": target, "point": (1920, 1080), "hit": True, "status": "located"},
        {"target": target, "point": None, "hit": False, "status": "invalid"},
        {"target": None, "point": None, "hit": False, "status": "abstain"},
    ])
    assert ext["target_hit_rate"] == 0.5
    assert ext["selective_accuracy"] == 1.0
    assert ext["synthetic_absent_false_count"] == 0
