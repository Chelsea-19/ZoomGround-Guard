# ZoomGround-Guard

[Read-only multi-step grounding evaluation](docs/API.md) · [Install v0.3.0](https://github.com/Chelsea-19/ZoomGround-Guard/releases/download/v0.3.0/zoomground_guard-0.3.0-py3-none-any.whl)

**Training-free read-only GUI grounding safety gateway** combining strict multi-space coordinate contracts, two-stage Coarse-to-Fine **Crop-Zoom** refinement, and absent-target abstention—improving `Qwen3-VL-4B-Instruct` target hit rate from **48.2% (`92/191`) to 53.4% (`102/191`, +5.2 pp)** and selective accuracy from **50.6% to 57.3% (+6.8 pp)** across **8 professional 2K–5K applications** on a strictly disjoint `ScreenSpot-Pro` held-out benchmark (`n=191` real targets + `n=50` synthetic absent cases, NVIDIA L4), with **isolated Stage-2 peak VRAM (`8.54 GB`) strictly below Stage-1 (`10.59 GB`)** and **`1/50` (`2.0%`)** synthetic absent false localizations (vs. `21/50` on `UI-TARS-1.5-7B`).

[Live Interactive Replay (Pilot + v2)](https://chelsea-19.github.io/ZoomGround-Guard/) · [Held-Out v2 Notebook](./notebooks/run_screenspot_pro_v2_eval.ipynb) · [Pilot Notebook](./notebooks/run_screenspot_pro_zoom_eval.ipynb) · [![CI](https://github.com/Chelsea-19/ZoomGround-Guard/actions/workflows/ci.yml/badge.svg)](https://github.com/Chelsea-19/ZoomGround-Guard/actions/workflows/ci.yml)

---

## Offline quick check

[Run in Google Colab](https://colab.research.google.com/github/Chelsea-19/ZoomGround-Guard/blob/main/examples/quickstart.ipynb) · [Report a reproduction](https://github.com/Chelsea-19/ZoomGround-Guard/issues/new?template=reproduction.md)

Validate model coordinates and return read-only points in original pixels. Run from the repository root with Python 3.11.

```sh
python -m pip install .
zoomground-check examples/input.jsonl
```

A permille point [500,500] maps to [1920,1080] on this 4K frame. Invalid points never authorize clicks.

[Input example](examples/input.jsonl) · [Releases](https://github.com/Chelsea-19/ZoomGround-Guard/releases) · [Contribute](CONTRIBUTING.md)

Import `check` from `zoomground.batch` and pass a dictionary matching the example. The command reads JSON Lines from a path or stdin. Empty input or malformed records exit 1. Inspect each result for domain failures. The wheel covers offline checks. The demo assets stay in the source repository.

## Why this problem matters

Compact vision-language models (`3B–7B`) frequently miss tiny toolbar icons (`<0.15%` of screen area) on `2560×1440` to `5120×1440` professional desktops (AutoCAD, Blender, Android Studio, Illustrator, Excel, Photoshop, Premiere, VS Code) because visual downsampling collapses small controls into 1–2 patches. Equally critical for computer-use safety: when a requested element does not exist, unguarded models fabricate clicks or get silently clamped onto screen borders. **ZoomGround-Guard** enforces strict read-only dry-run contracts (never automating real devices) and evaluates inference-time visual refinement with full failure taxonomy.

## Key contributions

- **Strict Multi-Space Coordinate Contract (`zoomground/contract.py`)**: Explicit `FrameSpec` for `permille`, `resized_px` (`image_grid_thw * patch_size`), `original_px`, and `unit`; rejects duplicate JSON keys, non-finite numbers, and out-of-bounds coordinates as `invalid` instead of silent edge clamping.
- **Fixed & Adaptive Coarse-to-Fine Crop-Zoom (`zoomground/zoom_engine.py`, `diagnostics.py`)**: Reuses the same loaded VLM on a bounded local crop (`frac=0.35` fixed or `0.25` adaptive on `>=3000 px` screens) with exact inverse reprojection `(left + lx, top + ly)`, automatic Stage-2 skip on abstention (`1.76` calls/task), and coarse fallback on Stage-2 parse failure.
- **5-Category Failure Diagnostics & Synthetic Coordinate Regression Suite (`tests/test_coordinate_diagnostics.py`)**: Separates `model_localization_failure`, `coordinate_conversion_failure`, `parsing_failure`, `ambiguous_target`, and `missing_target` across known-coordinate synthetic screenshots up to `5120×1440`.
- **Reconstructed Spatial Replay (`scripts/build_pages.py`)**: Interactive GitHub Pages switcher comparing Held-Out v2 (`191 + 50`) and Historical Pilot (`60 + 10`) (explicitly marked *Reconstructed Visualization*; no raw third-party screenshots redistributed).

## System architecture

![ZoomGround-Guard System Architecture](./docs/assets/architecture.svg)

---

## Results

![ZoomGround-Guard v2 Held-Out Results](./docs/assets/benchmark_results.svg)

### 1. Hardened Held-Out Benchmark v2 (`results/v2/benchmark_v2_summary.json` — `MEASURED`, NVIDIA L4 BF16)

> **Scope & separation**: Strictly excludes all `60` historical pilot IDs (`split_sha256: d9be18ff43f9`). Evaluates **191 fresh `ScreenSpot-Pro` targets** across 8 apps (`android_studio`, `autocad`, `blender`, `excel`, `illustrator`, `photoshop`, `premiere`, `vscode`; `179/191` are `<0.15%` screen area) **strictly separated** from **50 synthetic absent-target refusal stress cases** (`SYNTHETIC`). Every arm uses isolated `torch.cuda.reset_peak_memory_stats()` passes and matched `max_pixels = 1920 * 28 * 28`.

| Arm (Held-Out: `191` Real Targets + `50` Synthetic Absent) | Coord Space | Real Target Hit (`n=191`) | Target Coverage | Selective Acc | Synthetic Absent FLR (`n=50`) | Invalid Rate (`n=241`) | Mean Px Error | Calls / Task | P50 / P95 (ms) | Isolated Peak VRAM |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `Qwen2.5-VL-3B-Instruct` (Calibrated Single-Pass) | `resized_px` | 1.1% (`2/191`) | 22.5% | 4.7% | **`0/50` (0.0%)** | 27.0% | 767.1 px | 1.00 | 1261 / 1857 | 7,539.6 MB |
| `UI-TARS-1.5-7B` (Calibrated Single-Pass) | `resized_px` | 13.6% (`26/191`) | 81.2% | 16.8% | `21/50` (42.0%) | 17.8% | 500.0 px | 1.00 | 2197 / 2357 | 16,293.8 MB |
| `Qwen3-VL-4B-Instruct` (Single-Pass) | `permille` | 48.2% (`92/191`) | **95.3%** | 50.6% | `1/50` (2.0%) | **1.7%** | 271.4 px | 1.00 | 2844 / 5823 | 10,839.1 MB |
| `Qwen3-VL-4B` + Fixed Crop-Zoom (`0.35`) | `permille+crop` | 52.4% (`100/191`, +4.2 pp) | 93.7% | 55.9% | `1/50` (2.0%) | **1.7%** | 248.6 px | 1.76 | 4126 / 7238 | **8,820.0 MB** (Stage-2) |
| **`Qwen3-VL-4B` + Adaptive Crop-Zoom (`0.25/0.35`)** | `permille+adapt` | **53.4% (`102/191`, +5.2 pp)** | 93.2% | **57.3%** | **`1/50` (2.0%)** | **1.7%** | **245.1 px** | 1.76 | 4111 / 7094 | **8,746.2 MB** (Stage-2) |

**Screenshot-Clustered Paired Bootstrap 95% CIs (`n=191` real targets, `191` screenshots, `n_boot=2000`)**:
- **Adaptive Crop-Zoom vs. Single-Pass**: **`+5.2 pp`** (`+0.0524`), 95% CI **`[0.0 pp, +10.5 pp]`** — **19 targets rescued** vs. **9 regressed**; improved or tied **8/8 applications** (`android_studio` `52%->60%`, `vscode` `52%->60%`, `blender` `48%->56%`, `illustrator` `36.8%->42.1%`, `autocad` `22.7%->27.3%`, `photoshop` `48%->52%`, `premiere` `48%->52%`, `excel` `72%->72%`) and lifted tiny-icon (`<0.15%` area, `n=179`) hit rate from `47.5% (85/179)` to **`52.5% (94/179, +5.0 pp)`**.
- **Fixed Crop-Zoom vs. Single-Pass**: `+4.2 pp` (`+0.0419`), 95% CI `[-0.5 pp, +8.9 pp]` (`15` rescued, `7` regressed).
- **Adaptive vs. Fixed Crop-Zoom**: `+1.1 pp` (`+0.0105`), 95% CI `[-1.6 pp, +4.2 pp]` (`5` rescued, `3` regressed).
- **Isolated Memory Proof**: Separate `reset_peak_memory_stats()` passes confirm Stage-2 Crop-Zoom peaks at `8,746.2 MB` (`8.54 GB`), strictly below Stage-1 full-frame `10,839.1 MB` (`10.59 GB`), proving **zero net peak VRAM increase** above Stage-1.

### 2. Historical Exploratory Pilot (`results/benchmark_summary.json` — `MEASURED`, `60` Targets + `10` Synthetic Absent)

Retained transparently alongside v2: on the initial 5-app pilot (`60` real targets + `10` synthetic absent), `Qwen2.5-VL-3B` legacy hit `8.3% (5/60)` with `23/70` invalid outputs; `Qwen3-VL-4B` Single-Pass hit `46.7% (28/60)` (`0/10` synthetic absent FLR); and `Qwen3-VL-4B + Crop-Zoom` hit **`58.3% (35/60, +11.7 pp)`** (95% CI `[0.0, +23.3] pp`, `10` rescued, `3` regressed, `0/10` synthetic absent FLR, shared session peak `10,841.2 MB`).

---

## Failure cases

1. **`Qwen2.5-VL-3B` Root-Cause Diagnosis (`60` real + `20` absent diagnostic subset)**: Legacy array prompt produced **`32.5%` invalid outputs** (`parsing_failure=26`, `model_localization_failure=29`, `missing_target=5`, `ok=20`). Giving explicit `(rw, rh)` resized dimensions reduced invalid rate (`32.5% -> 27.0%`) and achieved `0/50` synthetic absent FLR, but caused aggressive over-abstention (`22.5%` target coverage) and only `2/191 (1.1%)` hits on tiny 4K icons.
2. **`UI-TARS-1.5-7B` Safety Gap**: Under the unified strict JSON + abstention contract, `UI-TARS-1.5-7B` clicked on **`21/50` (`42.0%`) synthetic absent targets** (vs. `1/50` for `Qwen3-VL-4B`) and hit only `13.6% (26/191)` on 4K `ScreenSpot-Pro` targets (17.8% invalid), showing specialized grounding models trained on native action templates degrade sharply under strict abstention JSON schemas.
3. **Crop-Zoom Regressions (`9/191` under Adaptive Zoom)**: `blender_windows_62`, `autocad_windows_{5,11}`, `android_studio_macos_44`, `excel_macos_{63,29}`, `photoshop_windows_{31,5}`, and `premiere_windows_23` were hit in Stage-1 but shifted outside the target after tight cropping removed global panel landmarks.

---

## Quickstart

```bash
pip install -e ".[dev]"
pytest -v
python scripts/generate_charts.py   # regenerates docs/assets/benchmark_results.svg from results/v2/
python scripts/build_pages.py       # builds build/site/index.html (Held-Out v2 + Pilot switcher)
```

```python
import json
from zoomground.zoom_engine import execute_crop_zoom

res = execute_crop_zoom(
    (3840, 2160),
    space="permille",
    stage1_predict=lambda f: (json.dumps({"space": "permille", "point": [807, 300]}), f),
    stage2_predict=lambda w, f: (json.dumps({"space": "permille", "point": [507, 522]}), f),
)
print(res.final_outcome)
```

## Reproduce the benchmark

- **Held-Out v2 (`MEASURED`, 191 + 50)**: [notebooks/run_screenspot_pro_v2_eval.ipynb](./notebooks/run_screenspot_pro_v2_eval.ipynb)
- **Historical Pilot (`MEASURED`, 60 + 10)**: [notebooks/run_screenspot_pro_zoom_eval.ipynb](./notebooks/run_screenspot_pro_zoom_eval.ipynb)

## Engineering decisions & limitations

- **No silent edge clamping & read-only safety**: Rejects out-of-bounds coordinates as `invalid` and never executes OS clicks.
- **Latency trade-off**: Two-stage Crop-Zoom adds `+1.27 s` P50 latency (`2.84 s -> 4.11 s`, `1.76` calls/task) in exchange for `+5.2 pp` target hit rate and `+6.8 pp` selective accuracy.
- **Synthetic absent realism**: The `50` synthetic absent-target prompts are clear out-of-domain distractors rather than adversarial near-miss controls.
- **UI-TARS prompt sensitivity**: `UI-TARS-1.5-7B` was evaluated under the unified strict JSON + abstention contract; native UI-TARS action prompts without abstention may score higher on localization while still lacking refusal guarantees.

## Roadmap

- Native UI-TARS action-prompt adapter paired with a separate binary abstention classifier.
- Adversarial near-miss absent-target benchmarks (disabled or visually similar menu controls).

## References and licenses

- **Dataset**: `likaixin/ScreenSpot-Pro` (`210e78d38442`)
- **Models**: `Qwen/Qwen2.5-VL-3B-Instruct` (`66285546d2b8`), `Qwen/Qwen3-VL-4B-Instruct` (`ebb281ec70b0`), `ByteDance-Seed/UI-TARS-1.5-7B`
- **License**: [MIT](./LICENSE)
