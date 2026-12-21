# Read-only multi-step grounding evaluation

Python 3.11 or 3.12. Install the release and check the CLI.

```sh
python -m pip install https://github.com/Chelsea-19/ZoomGround-Guard/releases/download/v0.3.0/zoomground_guard-0.3.0-py3-none-any.whl
zoomground-check --help
```

### Evaluate a read-only episode

```python
from zoomground.episode import FrameSpec, Step, evaluate
frame = FrameSpec((100, 100), "permille")
steps = [Step("home.png", "menu", frame, (45,45,55,55))]
print(evaluate(steps, lambda *_: '{"space":"permille","point":[500,500]}'))
```

Replace the callback with your model wrapper taking image, instruction and frame and returning JSON text. For native point or box arrays explicitly set output="array" and confirm coordinate units first. None as a gold target requires an explicit not_found abstention. Boxes use original pixels with exclusive right and bottom edges. Failure skips dependent steps. Only generation errors can retry (0–2). The caller controls timeouts and image access.

Run `python examples/episode.py` in the installed checkout. The same scripted outputs fail strict mode at step one and pass all three steps with arrays enabled. This isolates parsing and control flow. The existing ScreenSpot-Pro results measure single targets. No OS actions or live multi-step accuracy claims.
