"""Comprehensive offline test suite for ZoomGround-Guard."""

from __future__ import annotations

import json

import pytest

from zoomground import (
    AnchorCase,
    FrameSpec,
    GroundingOutcome,
    evaluate_outcomes,
    execute_crop_zoom,
    paired_screenshot_bootstrap,
    parse_grounding_payload,
    run_calibration_preflight,
)


def test_strict_contract_rejects_edge_clamping_and_duplicate_keys():
    frame = FrameSpec((3840, 2160), "permille")
    # Out-of-bounds prediction (>1000) MUST be invalid, never clamped onto edge targets!
    oob = parse_grounding_payload('{"space":"permille","point":[1452,50]}', frame)
    assert oob.status == "invalid"
    assert oob.point is None

    dup = parse_grounding_payload('{"space":"permille","point":[500,500],"point":[10,10]}', frame)
    assert dup.status == "invalid"

    abstain = parse_grounding_payload('{"abstain":"not_found"}', frame)
    assert abstain.status == "abstain" and abstain.reason == "not_found"

    valid = parse_grounding_payload('{"space":"permille","box":[400,400,600,600]}', frame)
    assert valid.status == "located" and valid.point == (1920, 1080)


def test_calibration_preflight_catches_space_miscalibration():
    anchors = [
        AnchorCase(
            case_id="a1",
            frame=FrameSpec((1920, 1080), "permille"),
            target_box=(900, 500, 1020, 580),
            instruction="center button",
        )
    ]
    # Simulates a model wrongly outputting resized_px (>1000) while declaring permille.
    bad = run_calibration_preflight(
        "miscalibrated-vlm",
        anchors,
        lambda _a: '{"space":"permille","point":[1452,540]}',
    )
    assert bad.passed is False
    assert bad.invalid_count == 1

    good = run_calibration_preflight(
        "calibrated-vlm",
        anchors,
        lambda _a: '{"space":"permille","point":[500,500]}',
    )
    assert good.passed is True
    assert good.hits == 1


def test_coarse_to_fine_crop_zoom_recovers_4k_tiny_icon_and_skips_on_abstain():
    # 4K screen with tiny 20x20 target at [1910, 1070, 1930, 1090]
    exec_ok = execute_crop_zoom(
        (3840, 2160),
        space="permille",
        stage1_predict=lambda f: ('{"space":"permille","point":[488,495]}', f),  # off by ~46px
        stage2_predict=lambda win, f: (
            json.dumps(
                {
                    "space": "permille",
                    "point": [
                        round((1920 - win.left) * 1000 / win.size[0]),
                        round((1080 - win.top) * 1000 / win.size[1]),
                    ],
                }
            ),
            f,
        ),
    )
    assert exec_ok.model_calls == 2
    assert exec_ok.crop_window is not None
    assert exec_ok.final_outcome.point == (1920, 1080)

    # Stage-1 abstention skips Stage-2 cleanly (only 1 model call!)
    exec_abs = execute_crop_zoom(
        (1920, 1080),
        space="permille",
        stage1_predict=lambda f: ('{"abstain":"not_found"}', f),
        stage2_predict=lambda _w, _f: pytest.fail("Stage-2 should not run after Stage-1 abstain"),
    )
    assert exec_abs.model_calls == 1
    assert exec_abs.final_outcome.status == "abstain"


def test_metrics_and_screenshot_clustered_paired_bootstrap():
    rec_a = [
        {"id": "c1", "group": "cad/icon", "target": [100, 100, 120, 120], "outcome": GroundingOutcome("located", "point", (50, 50))},
        {"id": "c2", "group": "cad/icon", "target": [200, 200, 240, 240], "outcome": GroundingOutcome("located", "point", (220, 220))},
        {"id": "c3", "group": "refusal", "target": None, "outcome": GroundingOutcome("abstain", "not_found", None)},
        {"id": "c4", "group": "refusal", "target": None, "outcome": GroundingOutcome("located", "point", (10, 10))},
    ]
    rec_b = [
        {"id": "c1", "group": "cad/icon", "target": [100, 100, 120, 120], "outcome": GroundingOutcome("located", "zoom:point", (110, 110))},
        {"id": "c2", "group": "cad/icon", "target": [200, 200, 240, 240], "outcome": GroundingOutcome("located", "zoom:point", (220, 220))},
        {"id": "c3", "group": "refusal", "target": None, "outcome": GroundingOutcome("abstain", "not_found", None)},
        {"id": "c4", "group": "refusal", "target": None, "outcome": GroundingOutcome("abstain", "not_found", None)},
    ]
    ea = evaluate_outcomes(rec_a)
    eb = evaluate_outcomes(rec_b)
    assert ea["micro_accuracy"] == 0.5
    assert ea["false_location_rate"] == 0.5
    assert eb["micro_accuracy"] == 1.0
    assert eb["false_location_rate"] == 0.0

    paired = paired_screenshot_bootstrap(
        ea["events"],
        eb["events"],
        {"c1": "s1", "c2": "s1", "c3": "s2", "c4": "s3"},
        n_boot=300,
        seed=7,
    )
    assert paired["n_screenshots"] == 3
    assert paired["delta_b_minus_a"] == 0.5
    assert paired["improved_count"] == 2
    assert paired["regressed_count"] == 0
