# ZoomGround-Guard

**Training-free inference-time GUI grounding safety gateway with anchor calibration, Coarse-to-Fine Crop-Zoom refinement, and abstention auditing.**

[**Explore Interactive Spatial Replays**](https://chelsea-19.github.io/ZoomGround-Guard/) · [Verified Benchmark JSON](results/benchmark_summary.json) · [Colab L4 Repro Notebook](notebooks/run_screenspot_pro_zoom_eval.ipynb) · [CI](https://github.com/Chelsea-19/ZoomGround-Guard/actions)

---

## Why ZoomGround-Guard?

Production GUI agents fail on high-resolution professional desktops (4K/5K AutoCAD, Android Studio, Illustrator, Blender, Excel) for three engineering reasons rather than lack of model fine-tuning:

1. **Silent Coordinate-Space Miscalibration**: VLM backbones disagree on coordinate conventions (`resized_px` vs `permille` 0–1000). Without startup anchor calibration and strict bounds rejection, out-of-range predictions get clamped onto screen edges and look like false hits.
2. **Visual-Token Dilution on Tiny Controls**: Downscaling a `5120×1440` or `3840×2160` screenshot shrinks a `16px` toolbar icon to sub-patch noise.
3. **Hallucinated Clicks on Absent Targets**: Standard grounding prompts force a coordinate even when the requested element does not exist on screen.

`ZoomGround-Guard` solves all three **at inference time without retraining**, while staying strictly **read-only** (never triggers OS or device clicks).

## Architecture

```mermaid
flowchart LR
    A[4K/5K Screenshot + Instruction] --> B[Calibration Preflight]
    B --> C[Stage-1 Full-Frame VLM]
    C --> D{Strict JSON Contract}
    D -->|abstain / invalid / oom| E[Return Audited Decision - Skip Stage-2]
    D -->|valid coarse point| F[Dynamic 35% CropWindow >= 640px]
    F --> G[Stage-2 Local VLM]
    G --> H[Exact Inverse Coordinate Reprojection]
    H --> I[Read-Only Pixel + Replay Trace]
```

## Real NVIDIA L4 GPU Results (`ScreenSpot-Pro` + Refusal Stress, n = 70)

Evaluated on **NVIDIA L4 (22 GB VRAM, BF16)** across 5 professional applications (`likaixin/ScreenSpot-Pro@210e78d3`, 12 samples × 5 apps = 60 real 2K–5K targets) plus 10 absent-target refusal stress cases:

| Model & Inference Architecture | 4K/5K Target Hit Rate (n=60) | Overall Micro Acc (n=70) | Macro Acc | False-Location Rate (n=10) | Invalid | P50 / P95 (ms) | Peak VRAM |
|---|---:|---:|---:|---:|---:|---:|---:|
| `Qwen/Qwen2.5-VL-3B-Instruct` (Single-Pass) | 8.3% (5/60) | 20.0% | 13.5% | 10.0% (1/10) | 23 | 5,827 / 7,004 | 9.23 GB |
| `Qwen/Qwen3-VL-4B-Instruct` (Single-Pass) | 46.7% (28/60) | 54.3% | 43.4% | **0.0%** (0/10) | 1 | **4,857 / 5,765** | 10.84 GB |
| **`Qwen/Qwen3-VL-4B-Instruct` + Crop-Zoom (2-Stage)** | **58.3% (35/60, +11.7 pp)** | **64.3% (+10.0 pp)** | **49.8%** | **0.0%** (0/10) | **1** | **5,870 / 7,213** | **10.84 GB (+0 MB)** |

- **Paired gains & retained regressions**: Crop-Zoom rescued **10** missed 4K/5K targets across AutoCAD (`3840×1080`), Android Studio (`3840×2160`, 16px-wide panel), Illustrator (`5120×1440`), and Excel (`3456×2234`) while regressing **3** cases (`blender_windows_25`, `blender_windows_49`, `excel_macos_46`), yielding **+11.7 pp** on targets (screenshot-clustered 95% bootstrap CI `[0.0, +23.3 pp]`) with **zero extra VRAM** and automatic Stage-2 skip on all 10 absent-target abstentions.
- **Honest scope**: This is a 70-case pilot across 5 ScreenSpot-Pro apps plus synthetic absent-target prompts; full-split ScreenSpot-Pro (`1,581` cases) and `OSWorld-G` can be run with the same notebook by removing `PER_APP`.

## Quick Start (Offline, Zero GPU Required)

```bash
python -m pip install -e ".[dev]"
pytest -v
python scripts/build_pages.py
python -m http.server 8080 --directory build/site
```

## Safety Boundary

Read-only localization and auditing library only. Returns validated coordinates or explicit abstention codes (`not_found`, `ambiguous`, `occluded`, `unsafe_action`) and never executes mouse, keyboard, or OS actions.
