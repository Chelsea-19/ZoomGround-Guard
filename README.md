# ZoomGround-Guard

**Training-free GUI grounding safety gateway** combining explicit coordinate-space calibration, two-stage Coarse-to-Fine **Crop-Zoom** refinement, and absent-target abstention—improving `Qwen3-VL-4B-Instruct` target hit rate from **46.7% (`28/60`) to 58.3% (`35/60`, +11.7 pp)** on a 2K–5K `ScreenSpot-Pro` pilot evaluation on NVIDIA L4 while recording **`0/10` false localizations** on synthetic absent-target stress cases.

[Live SVG Replay](https://chelsea-19.github.io/ZoomGround-Guard/) · [Pilot Notebook](./notebooks/run_screenspot_pro_zoom_eval.ipynb) · [Expanded v2 Notebook (`NOT_RUN`)](./notebooks/run_screenspot_pro_v2_eval.ipynb) · [![CI](https://github.com/Chelsea-19/ZoomGround-Guard/actions/workflows/ci.yml/badge.svg)](https://github.com/Chelsea-19/ZoomGround-Guard/actions/workflows/ci.yml)

---

## Why this problem matters

Compact vision-language models (`3B–4B`) frequently miss small toolbar icons on `2560×1440` to `5120×1440` professional desktops (AutoCAD, Blender, Android Studio, Illustrator, Excel) because visual downsampling shrinks icons to a few patches. Equally dangerous for computer-use agents: when a requested element does not exist, unguarded models fabricate coordinates or get silently clamped onto screen edges. **ZoomGround-Guard** enforces strict read-only coordinate contracts (never automating real devices) and tests whether inference-time local zooming improves accuracy without retraining.

## Key contributions

- **Strict Multi-Space Coordinate Contract (`zoomground/contract.py`)**: Explicit `FrameSpec` supporting `permille` (`0..1000`), `resized_px` (derived from `image_grid_thw * patch_size`), `original_px`, and `unit` (`0..1`); rejects duplicate JSON keys, non-finite numbers, and out-of-bounds coordinates as `status="invalid"` instead of silent edge clamping.
- **Coarse-to-Fine Crop-Zoom Engine (`zoomground/zoom_engine.py`, `diagnostics.py`)**: Reuses the same loaded VLM on a bounded local crop (`frac=0.35` fixed or `0.25` adaptive on `>=3000 px` screens) around Stage-1 coarse predictions with exact inverse reprojection `(left + lx, top + ly)`, automatic Stage-2 skip on Stage-1 abstention, and coarse fallback on Stage-2 parse failure.
- **5-Category Failure Diagnostics & Synthetic Coordinate Regression Suite (`tests/test_coordinate_diagnostics.py`)**: Separates `model_localization_failure`, `coordinate_conversion_failure`, `parsing_failure`, `ambiguous_target`, and `missing_target`, verified on known-coordinate synthetic screenshots up to `5120×1440`.
- **Reconstructed Spatial Replay (`scripts/build_pages.py`)**: Interactive GitHub Pages dashboard visualizing ground-truth boxes, Stage-1 coarse points, Stage-2 crop windows, and inverse-mapped zoom points (explicitly labeled as *Reconstructed Visualization*; no raw third-party screenshots redistributed).

## System architecture

![ZoomGround-Guard System Architecture](./docs/assets/architecture.svg)

---

## Results

![ZoomGround-Guard Pilot Evaluation Results](./docs/assets/benchmark_results.svg)

### 1. Pilot Evaluation (`results/benchmark_summary.json` — `MEASURED`, NVIDIA L4 BF16)

> **Scope disclosure**: This is a **pilot evaluation** comprising **60 real `ScreenSpot-Pro` targets** (`likaixin/ScreenSpot-Pro@210e78d3`, 12 per app across AutoCAD, Blender, Android Studio, Illustrator, Excel) plus **10 synthetic absent-target refusal cases** (`SYNTHETIC`, reported with explicit denominator `/10`, not part of the official dataset).

| Arm (Pilot: `60` Real Targets + `10` Synthetic Absent) | Coord Space | Real Target Hit Rate (`n=60`) | Combined Micro Acc (`n=70`) | Synthetic Absent FLR (`n=10`) | Invalid Outputs (`n=70`) | P50 Latency | P95 Latency | Session Peak VRAM* |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `Qwen2.5-VL-3B-Instruct` (Single-Pass, legacy prompt) | `resized_px` | 8.3% (`5/60`) | 20.0% (`14/70`) | `1/10` (10.0%) | **23/70 (32.9%)** | 5827.4 ms | 7004.1 ms | 9,233.4 MB |
| `Qwen3-VL-4B-Instruct` (Single-Pass) | `permille` | 46.7% (`28/60`) | 54.3% (`38/70`) | **`0/10`** | 1/70 (1.4%) | 4856.6 ms | 5765.4 ms | 10,841.2 MB |
| **`Qwen3-VL-4B-Instruct` + Crop-Zoom (2-Stage)** | `permille+crop_zoom` | **58.3% (`35/60`)** | **64.3% (`45/70`)** | **`0/10`** | 1/70 (1.4%) | 5870.2 ms | 7213.0 ms | 10,841.2 MB* |

*\*Memory disclosure: In the pilot loop, `Qwen3-VL-4B` Single-Pass and Crop-Zoom ran inside the same GPU loop sharing one peak allocation counter (`10,841.2 MB`, rounded to `0.1 MB`). Because Stage-2 reuses the same weights on a smaller crop image, peak memory did not exceed the single-pass full-frame peak, though exact per-arm allocation isolation requires separate `reset_peak_memory_stats()` passes (implemented in the v2 notebook).*

**Screenshot-Clustered Paired Bootstrap 95% CI (`Qwen3-VL-4B` Crop-Zoom vs. Single-Pass)**:
- **Real Targets Only (`n=60`, `60` screenshots)**: **`+11.7 pp`** (`+0.1167`), 95% CI **`[0.0 pp, +23.3 pp]`** — **10 targets rescued** (`autocad_windows_{29,13,27}`, `android_studio_macos_{61,19}`, `illustrator_windows_{19,14}`, `excel_macos_{5,9,38}`) vs. **3 targets regressed** (`blender_windows_{25,49}`, `excel_macos_46`).
- **Combined Pilot (`n=70`, `60` screenshots)**: `+10.0 pp` (`+0.1000`), 95% CI `[0.0 pp, +20.0 pp]`.

### 2. Expanded Held-Out v2 Protocol (`notebooks/run_screenspot_pro_v2_eval.ipynb` — `NOT_RUN`)

An expanded held-out notebook (`200` fresh `ScreenSpot-Pro` targets strictly excluding all `60` pilot IDs + `50` synthetic absent-target cases, comparing legacy vs. calibrated `Qwen2.5-VL-3B`, `Qwen3-VL-4B` Single / Fixed Crop-Zoom / Adaptive Crop-Zoom with isolated VRAM counters, and `UI-TARS-1.5-7B`) is implemented and AST-verified, currently marked **`NOT_RUN`** awaiting the next Colab L4 GPU session.

---

## Failure cases

All failure modes and regressions are preserved transparently in [results/benchmark_summary.json](./results/benchmark_summary.json) and the interactive SVG replay:
1. **`Qwen2.5-VL-3B` 8.3% pilot baseline root cause**: Nearly one-third of responses (**`23/70 = 32.9%`**) failed strict JSON / `resized_px` bounds decoding under the legacy array prompt without explicit resized dimensions, and among the `34` valid localizations only `5` landed inside tiny 2K–5K icons.
2. **Crop-Zoom regressions (`3/60` targets)**: `blender_windows_25`, `blender_windows_49`, and `excel_macos_46` were correctly located in Stage-1 (`coarse_hit=true`) but shifted just outside the target box after Stage-2 cropping (`zoom_hit=false`), showing that local crops can lose surrounding global UI context on dense dark-theme sidebars.
3. **Unresolved misses (`25/60` targets)**: When Stage-1 lands farther than half a crop width from the true icon, the Stage-2 crop window does not contain the ground-truth box at all.

---

## Quickstart

```bash
pip install -e ".[dev]"
pytest -v
python scripts/generate_charts.py   # regenerates docs/assets/benchmark_results.svg from results/
python scripts/build_pages.py       # builds build/site/index.html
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

- **Pilot (`MEASURED`)**: [notebooks/run_screenspot_pro_zoom_eval.ipynb](./notebooks/run_screenspot_pro_zoom_eval.ipynb)
- **Expanded Held-Out v2 (`NOT_RUN` — ready for Colab L4)**: [notebooks/run_screenspot_pro_v2_eval.ipynb](./notebooks/run_screenspot_pro_v2_eval.ipynb)

## Engineering decisions

- **No silent edge clamping**: Clamping out-of-range coordinates onto `[0, W-1]` inflates hit rates on taskbar/menubar widgets while masking broken coordinate projections.
- **Read-only dry-run safety**: Evaluates strictly on authorized public screenshots and isolated synthetic frames; never issues OS clicks or keyboard automation.

## Limitations

- Pilot sample size (`n=60` real targets, `n=10` synthetic refusals) yields a wide 95% bootstrap CI touching `0.0 pp` (`[0.0, +23.3] pp`); larger held-out verification (`n=200 + 50`) is staged in `notebooks/run_screenspot_pro_v2_eval.ipynb`.
- Synthetic absent-target instructions are obvious out-of-domain distractors and are easier than adversarial near-miss UI controls.
- Interactive GitHub Pages renders a *Reconstructed Visualization* of coordinates rather than redistributing third-party application screenshots.

## Roadmap

- Execute `notebooks/run_screenspot_pro_v2_eval.ipynb` on Colab L4 (`200` disjoint targets + `50` synthetic absent cases + `UI-TARS-1.5-7B` + calibrated `Qwen2.5-VL-3B` diagnosis).
- Add adversarial near-miss absent-target controls (e.g., disabled or visually similar icons).

## References and licenses

- **Dataset**: `likaixin/ScreenSpot-Pro` (`210e78d38442`)
- **Models**: `Qwen/Qwen2.5-VL-3B-Instruct` (`66285546d2b8`), `Qwen/Qwen3-VL-4B-Instruct` (`ebb281ec70b0`)
- **License**: [MIT](./LICENSE)
