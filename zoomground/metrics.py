"""Evaluation metrics and screenshot-clustered paired bootstrap confidence intervals."""

from __future__ import annotations

from collections import Counter
import math
import random
from typing import Any, Sequence

from .contract import GroundingOutcome


def evaluate_outcomes(records: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Compute micro/macro accuracy, target hit rate, false-location rate, and failure breakdowns.

    Each record requires: id, group, target (list[float] | None), outcome (GroundingOutcome | dict).
    """
    seen: set[str] = set()
    totals: Counter[str] = Counter()
    by_group: dict[str, Counter[str]] = {}
    events: list[dict[str, Any]] = []

    for rec in records:
        uid = str(rec["id"])
        if not uid or uid in seen:
            raise ValueError(f"Missing or duplicate case id: {uid!r}")
        seen.add(uid)
        group = str(rec["group"])
        box = rec["target"]
        raw_out = rec["outcome"]
        outcome = (
            raw_out
            if isinstance(raw_out, GroundingOutcome)
            else GroundingOutcome(
                status=raw_out["status"],
                reason=raw_out["reason"],
                point=tuple(raw_out["point"]) if raw_out.get("point") is not None else None,
            )
        )
        attempted = outcome.point is not None
        hit = (
            box is not None
            and attempted
            and box[0] <= outcome.point[0] < box[2]
            and box[1] <= outcome.point[1] < box[3]
        )
        correct = hit or (box is None and outcome.status == "abstain")
        delta = {
            "n": 1,
            "targets": int(box is not None),
            "absent": int(box is None),
            "hits": int(hit),
            "correct": int(correct),
            "located": int(attempted),
            "false_locations": int(box is None and attempted),
            "abstain": int(outcome.status == "abstain"),
            "invalid": int(outcome.status == "invalid"),
            "error": int(outcome.status == "error"),
        }
        totals.update(delta)
        by_group.setdefault(group, Counter()).update(delta)
        events.append(
            {
                "id": uid,
                "group": group,
                "status": outcome.status,
                "reason": outcome.reason,
                "point": list(outcome.point) if outcome.point is not None else None,
                "correct": correct,
            }
        )

    def _ratio(num: str, den: str) -> float | None:
        return round(totals[num] / totals[den], 4) if totals[den] else None

    macro = (
        round(sum(c["correct"] / c["n"] for c in by_group.values()) / len(by_group), 4)
        if by_group
        else None
    )
    return {
        "counts": dict(totals),
        "groups": {g: dict(c) for g, c in sorted(by_group.items())},
        "micro_accuracy": _ratio("correct", "n"),
        "macro_accuracy": macro,
        "target_hit_rate": _ratio("hits", "targets"),
        "false_location_rate": _ratio("false_locations", "absent"),
        "coverage": _ratio("located", "n"),
        "events": events,
    }


def _percentile(sorted_vals: Sequence[float], q: float) -> float:
    pos = q * (len(sorted_vals) - 1)
    lo, hi = math.floor(pos), math.ceil(pos)
    if lo == hi:
        return float(sorted_vals[lo])
    return float(sorted_vals[lo] + (pos - lo) * (sorted_vals[hi] - sorted_vals[lo]))


def paired_screenshot_bootstrap(
    events_a: Sequence[dict[str, Any]],
    events_b: Sequence[dict[str, Any]],
    screenshot_by_id: dict[str, str],
    *,
    n_boot: int = 1000,
    seed: int = 42,
    alpha: float = 0.05,
) -> dict[str, Any]:
    """Paired accuracy delta (B - A) with 95% bootstrap CI clustered by screenshot_id."""
    a_map = {e["id"]: bool(e["correct"]) for e in events_a}
    b_map = {e["id"]: bool(e["correct"]) for e in events_b}
    if a_map.keys() != b_map.keys() or not a_map:
        raise ValueError("Paired bootstrap requires identical non-empty case IDs")

    clusters: dict[str, list[tuple[bool, bool]]] = {}
    improved, regressed = [], []
    for cid in sorted(a_map):
        ca, cb = a_map[cid], b_map[cid]
        clusters.setdefault(screenshot_by_id.get(cid, cid), []).append((ca, cb))
        if cb and not ca:
            improved.append(cid)
        elif ca and not cb:
            regressed.append(cid)

    n = len(a_map)
    acc_a = sum(a_map.values()) / n
    acc_b = sum(b_map.values()) / n
    cl_list = list(clusters.values())
    m = len(cl_list)
    rng = random.Random(seed)
    deltas: list[float] = []
    for _ in range(n_boot):
        draw = [cl_list[rng.randrange(m)] for _ in range(m)]
        flat = [pair for cl in draw for pair in cl]
        deltas.append((sum(b for _, b in flat) - sum(a for a, _ in flat)) / len(flat))
    deltas.sort()
    return {
        "n_cases": n,
        "n_screenshots": m,
        "acc_a": round(acc_a, 4),
        "acc_b": round(acc_b, 4),
        "delta_b_minus_a": round(acc_b - acc_a, 4),
        "ci_low": round(_percentile(deltas, alpha / 2), 4),
        "ci_high": round(_percentile(deltas, 1 - alpha / 2), 4),
        "improved_count": len(improved),
        "regressed_count": len(regressed),
        "improved_ids": improved[:20],
        "regressed_ids": regressed[:20],
    }
