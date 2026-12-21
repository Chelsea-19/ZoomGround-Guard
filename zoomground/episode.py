"""Evaluate dependent grounding steps without desktop access."""
from dataclasses import dataclass
from .contract import FrameSpec, parse_grounding_payload


@dataclass(frozen=True)
class Step:
    image: object
    instruction: str
    frame: FrameSpec
    target: tuple | None  # half-open original pixel box, None for absent


def evaluate(steps, predict, *, output="strict", retries=0):
    """predict(image, instruction, frame) returns text. Gold boxes remain local."""
    if output not in ("strict", "array") or type(retries) is not int or retries not in range(3):
        raise ValueError("Invalid protocol or retry limit")
    steps = list(steps)
    if not steps:
        raise ValueError("Empty episode")
    trace = []
    for step in steps:
        w, h = step.frame.original_size
        if step.target is not None:
            x, y, right, bottom = step.target
            if not (0 <= x < right <= w and 0 <= y < bottom <= h):
                raise ValueError("Invalid target")
        calls = []
        for _ in range(retries + 1):
            try:
                raw = predict(step.image, step.instruction, step.frame)
            except (TimeoutError, ConnectionError):
                raw = None
            result = parse_grounding_payload(raw, step.frame, allow_legacy_array=output == "array")
            calls.append(result.reason)
            if result.status != "error":
                break
        if step.target is None:
            passed = result.status == "abstain" and result.reason == "not_found"
        else:
            passed = (result.status == "located" and x <= result.point[0] < right
                      and y <= result.point[1] < bottom)
        trace.append(dict(status=result.status, point=result.point, calls=calls, passed=passed))
        if not passed:
            break
    return dict(success=trace[-1]["passed"], trace=trace, skipped=len(steps)-len(trace),
                model_calls=sum(len(t["calls"]) for t in trace))

