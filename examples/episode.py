"""Synthetic responses to isolate protocol and sequencing effects."""
import json
from zoomground.episode import Step, FrameSpec, evaluate

frame = FrameSpec((100, 100), "permille")
steps = [Step("home", "menu", frame, (45,45,55,55)),
         Step("menu", "settings", frame, (10,10,20,20)),
         Step("settings", "missing button", frame, None)]
for protocol in ("strict", "array"):
    replies = iter(["[500,500]", "[100,100,200,200]", '{"abstain":"not_found"}'])
    print(json.dumps(evaluate(steps, lambda *_: next(replies), output=protocol)))

