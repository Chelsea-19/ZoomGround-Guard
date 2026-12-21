"""Validate model coordinates and return read-only points in original pixels."""
import argparse
import json
import math
import sys

from .contract import FrameSpec, parse_grounding_payload


def check(data):
    frame = FrameSpec(tuple(data["size"]), data["space"],
                      tuple(data["resized_size"]) if "resized_size" in data else None)
    return parse_grounding_payload(json.dumps(data["prediction"]), frame).to_dict()


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def finite(value):
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("non-finite number")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", type=argparse.FileType("r", encoding="utf-8-sig"), default=sys.stdin)
    args = parser.parse_args()
    failed = False
    count = 0
    for count, line in enumerate(args.file, 1):
        try:
            data = json.loads(line, object_pairs_hook=unique, parse_constant=finite, parse_float=finite)
            if not isinstance(data, dict):
                raise ValueError("expected object")
            result = check(data)
            print(json.dumps({"line": count, "result": result}, allow_nan=False))
        except (KeyError, ValueError, TypeError, IndexError, OverflowError, RecursionError):
            failed = True
            print(json.dumps({"line": count, "error": "invalid_input"}))
    return int(failed or not count)


if __name__ == "__main__":
    sys.exit(main())
