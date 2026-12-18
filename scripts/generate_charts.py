"""Generate deterministic SVG results chart strictly from verified benchmark JSON (v2 if present, else pilot)."""

from __future__ import annotations

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PILOT_FILE = ROOT / "results" / "benchmark_summary.json"
V2_FILE = ROOT / "results" / "v2" / "benchmark_v2_summary.json"
OUT_SVG = ROOT / "docs" / "assets" / "benchmark_results.svg"


def generate_pilot_svg(summary: dict) -> str:
    arms = summary["arms"]
    w, h = 920, 320
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="ZoomGround-Guard Pilot Benchmark Results">',
        f'  <rect width="{w}" height="{h}" rx="12" fill="#0f172a" stroke="#1e293b" stroke-width="1.5"/>',
        f'  <text x="26" y="34" fill="#f8fafc" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Roboto,sans-serif" font-size="16" font-weight="700">ZoomGround-Guard · Pilot Evaluation (60 ScreenSpot-Pro Targets + 10 Synthetic Absent)</text>',
        f'  <text x="26" y="54" fill="#94a3b8" font-family="sans-serif" font-size="11.5">{html.escape(summary["hardware_label"])} · Target Hit Rate &amp; Synthetic Absent FLR reported with explicit denominators</text>',
    ]
    y0 = 92
    bx = 300
    max_w = 340
    for idx, a in enumerate(arms):
        y = y0 + idx * 62
        cnt = a["counts"]
        hit = float(a["target_hit_rate"]) * 100.0
        bw = max(6.0, (hit / 100.0) * max_w)
        hl = bool(a.get("highlight"))
        fill = "#38bdf8" if hl else "#475569"
        vram_gb = float(a["peak_vram_mb"]) / 1024.0
        lines.append(f'  <text x="26" y="{y + 15}" fill="#f8fafc" font-family="sans-serif" font-size="12" font-weight="{"700" if hl else "500"}">{html.escape(a["name"])}</text>')
        lines.append(f'  <text x="26" y="{y + 32}" fill="#94a3b8" font-family="monospace" font-size="10">absent FLR={cnt["false_locations"]}/{cnt["absent"]} · invalid={a["invalid"]}/{a["n"]} · VRAM={vram_gb:.2f} GB</text>')
        lines.append(f'  <rect x="{bx}" y="{y + 4}" width="{max_w}" height="20" rx="4" fill="#1e293b"/>')
        lines.append(f'  <rect x="{bx}" y="{y + 4}" width="{bw:.1f}" height="20" rx="4" fill="{fill}"/>')
        lines.append(f'  <text x="{bx + max_w + 10}" y="{y + 19}" fill="{"#38bdf8" if hl else "#f8fafc"}" font-family="monospace" font-size="12" font-weight="700">{hit:.1f}% ({cnt["hits"]}/{cnt["targets"]})</text>')
        lines.append(f'  <text x="{bx + max_w + 142}" y="{y + 19}" fill="#94a3b8" font-family="monospace" font-size="10.5">P50 {a["latency_p50_ms"]:.0f}ms</text>')

    pt = summary["paired_targets_only"]
    lines.append(f'  <text x="26" y="{h - 32}" fill="#cbd5e1" font-family="sans-serif" font-size="11">Paired target delta (Crop-Zoom vs Single-Pass): +{pt["delta_b_minus_a"]*100:.1f} pp (95% CI [{pt["ci_low"]*100:.1f}, {pt["ci_high"]*100:.1f}] pp; +{pt["improved_count"]} rescued, -{pt["regressed_count"]} regressed)</text>')
    lines.append(f'  <text x="26" y="{h - 14}" fill="#64748b" font-family="monospace" font-size="10">Generated deterministically from results/benchmark_summary.json (PILOT, MEASURED on L4)</text>')
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def generate_v2_svg(summary: dict) -> str:
    arms = summary["arms"]
    w, h = 920, 380
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="ZoomGround-Guard v2 Benchmark Results">',
        f'  <rect width="{w}" height="{h}" rx="12" fill="#0f172a" stroke="#1e293b" stroke-width="1.5"/>',
        f'  <text x="26" y="34" fill="#f8fafc" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Roboto,sans-serif" font-size="16" font-weight="700">ZoomGround-Guard v2 · {html.escape(summary["dataset_label"])}</text>',
        f'  <text x="26" y="54" fill="#94a3b8" font-family="sans-serif" font-size="11.5">{html.escape(summary["hardware_label"])} · Excludes all {summary["excluded_pilot_ids_count"]} historical pilot IDs · Official targets &amp; synthetic absent reported separately</text>',
    ]
    y0 = 92
    bx = 300
    max_w = 340
    for idx, a in enumerate(arms):
        y = y0 + idx * 54
        hit = float(a["target_hit_rate"]) * 100.0
        flr_cnt = int(a["synthetic_absent_false_locations"])
        flr_den = int(a["n_synthetic_absent"])
        inv = float(a["invalid_rate"]) * 100.0
        vram = float(a["peak_vram_mb"]) / 1024.0
        bw = max(6.0, (hit / 100.0) * max_w)
        hl = bool(a.get("highlight"))
        fill = "#38bdf8" if hl else "#475569"
        lines.append(f'  <text x="26" y="{y + 15}" fill="#f8fafc" font-family="sans-serif" font-size="12" font-weight="{"700" if hl else "500"}">{html.escape(a["name"])}</text>')
        lines.append(f'  <text x="26" y="{y + 31}" fill="#94a3b8" font-family="monospace" font-size="10">absent FLR={flr_cnt}/{flr_den} · invalid={inv:.1f}% · VRAM={vram:.2f} GB</text>')
        lines.append(f'  <rect x="{bx}" y="{y + 4}" width="{max_w}" height="20" rx="4" fill="#1e293b"/>')
        lines.append(f'  <rect x="{bx}" y="{y + 4}" width="{bw:.1f}" height="20" rx="4" fill="{fill}"/>')
        lines.append(f'  <text x="{bx + max_w + 10}" y="{y + 19}" fill="{"#38bdf8" if hl else "#f8fafc"}" font-family="monospace" font-size="12" font-weight="700">{hit:.1f}% ({a["target_hits"]}/{a["n_real_targets"]})</text>')
        lines.append(f'  <text x="{bx + max_w + 142}" y="{y + 19}" fill="#94a3b8" font-family="monospace" font-size="10.5">P50 {a["latency_p50_ms"]:.0f}ms</text>')

    lines.append(f'  <text x="26" y="{h - 14}" fill="#64748b" font-family="monospace" font-size="10">Generated deterministically from results/v2/benchmark_v2_summary.json</text>')
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def main() -> None:
    OUT_SVG.parent.mkdir(parents=True, exist_ok=True)
    if V2_FILE.exists():
        summary = json.loads(V2_FILE.read_text(encoding="utf-8"))
        OUT_SVG.write_text(generate_v2_svg(summary), encoding="utf-8")
    else:
        summary = json.loads(PILOT_FILE.read_text(encoding="utf-8"))
        OUT_SVG.write_text(generate_pilot_svg(summary), encoding="utf-8")
    print(f"Wrote {OUT_SVG}")


if __name__ == "__main__":
    main()
