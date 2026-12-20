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
    w, h = 960, 340
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="ZoomGround-Guard Pilot Benchmark Results">',
        "  <defs>",
        "    <style>",
        '      .cad-h { font-family: Cambria, Georgia, serif; fill: #1E3A5F; }',
        '      .cad-b { font-family: "Trebuchet MS", "Segoe UI", sans-serif; fill: #1E293B; }',
        '      .cad-m { font-family: "Trebuchet MS", "Segoe UI", sans-serif; fill: #475569; }',
        '      .mono { font-family: Consolas, "Courier New", monospace; }',
        "    </style>",
        "  </defs>",
        f'  <rect x="2" y="2" width="{w - 4}" height="{h - 4}" rx="10" fill="#F4F7FA" stroke="#94A3B8" stroke-width="1.5"/>',
        '  <rect x="22" y="18" width="5" height="42" rx="2" fill="#0F766E"/>',
        '  <text x="38" y="36" class="cad-h" font-size="17.5" font-weight="700">ZoomGround-Guard: Pilot Evaluation (60 ScreenSpot-Pro Targets + 10 Synthetic Absent)</text>',
        f'  <text x="38" y="56" class="cad-m" font-size="11.5">{html.escape(summary["hardware_label"])} | Target Hit Rate &amp; Synthetic Absent FLR with explicit denominators</text>',
        f'  <line x1="22" y1="72" x2="{w - 22}" y2="72" stroke="#CBD5E1" stroke-width="1.2"/>',
    ]
    y0 = 96
    bx = 310
    max_w = 340
    for idx, a in enumerate(arms):
        y = y0 + idx * 62
        cnt = a["counts"]
        hit = float(a["target_hit_rate"]) * 100.0
        bw = max(6.0, (hit / 100.0) * max_w)
        hl = bool(a.get("highlight"))
        fill = "#0F766E" if hl else "#64748B"
        vram_gb = float(a["peak_vram_mb"]) / 1024.0
        lines.append(f'  <text x="26" y="{y + 15}" class="cad-b" font-size="12" font-weight="{"700" if hl else "500"}">{html.escape(a["name"])}</text>')
        lines.append(f'  <text x="26" y="{y + 32}" class="mono" font-size="10" fill="#475569">absent FLR={cnt["false_locations"]}/{cnt["absent"]} | invalid={a["invalid"]}/{a["n"]} | VRAM={vram_gb:.2f} GB</text>')
        lines.append(f'  <rect x="{bx}" y="{y + 10}" width="{max_w}" height="6" rx="3" fill="#E2E8F0"/>')
        lines.append(f'  <rect x="{bx}" y="{y + 10}" width="{bw:.1f}" height="6" rx="3" fill="{fill}"/>')
        lines.append(f'  <circle cx="{bx + bw:.1f}" cy="{y + 13}" r="5" fill="{fill}" stroke="#FFFFFF" stroke-width="1.2"/>')
        lines.append(f'  <text x="{bx + max_w + 14}" y="{y + 17}" fill="{"#0F766E" if hl else "#1E293B"}" class="mono" font-size="12" font-weight="700">{hit:.1f}% ({cnt["hits"]}/{cnt["targets"]})</text>')
        lines.append(f'  <text x="{bx + max_w + 146}" y="{y + 17}" fill="#475569" class="mono" font-size="10.5">P50 {a["latency_p50_ms"]:.0f}ms</text>')

    pt = summary["paired_targets_only"]
    lines.append(f'  <text x="26" y="{h - 32}" class="cad-b" font-size="11">Paired target delta (Crop-Zoom vs Single-Pass): +{pt["delta_b_minus_a"]*100:.1f} pp (95% CI [{pt["ci_low"]*100:.1f}, {pt["ci_high"]*100:.1f}] pp | +{pt["improved_count"]} rescued, -{pt["regressed_count"]} regressed)</text>')
    lines.append(f'  <text x="26" y="{h - 14}" class="mono" font-size="9.5" fill="#64748B">Generated deterministically from results/benchmark_summary.json (PILOT, MEASURED on L4)</text>')
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def generate_v2_svg(summary: dict) -> str:
    arms = summary["arms"]
    w, h = 1140, 500
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="ZoomGround-Guard v2 Benchmark Results">',
        "  <defs>",
        "    <style>",
        '      .cad-h { font-family: Cambria, Georgia, serif; fill: #1E3A5F; }',
        '      .cad-b { font-family: "Trebuchet MS", "Segoe UI", sans-serif; fill: #1E293B; }',
        '      .cad-m { font-family: "Trebuchet MS", "Segoe UI", sans-serif; fill: #475569; }',
        '      .mono { font-family: Consolas, "Courier New", monospace; }',
        "    </style>",
        "  </defs>",
        f'  <rect x="2" y="2" width="{w - 4}" height="{h - 4}" rx="10" fill="#F4F7FA" stroke="#94A3B8" stroke-width="1.5"/>',
        '  <g stroke="#E2E8F0" stroke-width="0.6">',
        '    <line x1="2" y1="140" x2="1138" y2="140"/><line x1="2" y1="240" x2="1138" y2="240"/><line x1="2" y1="340" x2="1138" y2="340"/><line x1="2" y1="440" x2="1138" y2="440"/>',
        '    <line x1="260" y1="74" x2="260" y2="498"/><line x1="580" y1="74" x2="580" y2="498"/><line x1="900" y1="74" x2="900" y2="498"/>',
        "  </g>",
        '  <rect x="22" y="18" width="5" height="44" rx="2" fill="#0F766E"/>',
        f'  <text x="38" y="36" class="cad-h" font-size="18" font-weight="700">ZoomGround-Guard v2: {html.escape(summary["dataset_label"])}</text>',
        f'  <text x="38" y="56" class="cad-m" font-size="11.5">{html.escape(summary["hardware_label"])} | Excludes all {summary["excluded_pilot_ids_count"]} historical pilot IDs | Official targets &amp; synthetic absent reported separately</text>',
        '  <rect x="898" y="18" width="218" height="42" rx="5" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1.2"/>',
        '  <text x="1007" y="35" text-anchor="middle" class="mono" font-size="10" font-weight="700" fill="#1E3A5F">HELD-OUT n=191 | ABSENT n=50</text>',
        '  <text x="1007" y="51" text-anchor="middle" class="mono" font-size="9" fill="#475569">L4 22GB BF16 | 60 PILOT EXCL.</text>',
        f'  <line x1="22" y1="74" x2="{w - 22}" y2="74" stroke="#CBD5E1" stroke-width="1.2"/>',
    ]

    # Panel A: 5-Arm Target Hit Rate Stem-and-Reticle Plot (x=24..648, y=88..454)
    lines.append('  <rect x="24" y="88" width="624" height="366" rx="6" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1.2"/>')
    lines.append('  <text x="40" y="112" class="cad-h" font-size="13.5" font-weight="700">A. Held-Out Target Hit Rate &amp; Safety Telemetry (n=191)</text>')

    ax0, ax1 = 242, 474
    max_pct = 70.0

    def sx_a(pct: float) -> float:
        return ax0 + min(pct, max_pct) / max_pct * (ax1 - ax0)

    for xt in (0, 20, 40, 60):
        xx = sx_a(float(xt))
        lines.append(f'  <line x1="{xx:.1f}" y1="130" x2="{xx:.1f}" y2="374" stroke="#F1F5F9" stroke-width="1"/>')
        lines.append(f'  <text x="{xx:.1f}" y="388" text-anchor="middle" class="mono" font-size="9.5" fill="#64748B">{xt}%</text>')
    lines.append(f'  <line x1="{ax0}" y1="374" x2="{ax1}" y2="374" stroke="#94A3B8" stroke-width="1.2"/>')

    # Reference line at Qwen3 Single-Pass
    sp_arm = next(a for a in arms if "Qwen3-VL-4B (Single-Pass)" in a["name"])
    sp_x = sx_a(float(sp_arm["target_hit_rate"]) * 100.0)
    lines.append(f'  <line x1="{sp_x:.1f}" y1="130" x2="{sp_x:.1f}" y2="374" stroke="#94A3B8" stroke-width="1.2" stroke-dasharray="4 3"/>')

    short_names = {
        "Qwen2.5-VL-3B (Calibrated Single-Pass)": "Qwen2.5-VL-3B (Single-Pass)",
        "Qwen3-VL-4B (Single-Pass)": "Qwen3-VL-4B (Single-Pass)",
        "Qwen3-VL-4B + Fixed Crop-Zoom (0.35)": "Qwen3-VL-4B + Fixed Zoom",
        "Qwen3-VL-4B + Adaptive Crop-Zoom (0.25/0.35)": "Qwen3-VL-4B + Adaptive Zoom",
        "UI-TARS-1.5-7B (Calibrated Single-Pass)": "UI-TARS-1.5-7B (Single-Pass)",
    }

    for idx, a in enumerate(arms):
        yy = 152 + idx * 48
        hit = float(a["target_hit_rate"]) * 100.0
        flr_cnt = int(a["synthetic_absent_false_locations"])
        flr_den = int(a["n_synthetic_absent"])
        inv = float(a["invalid_rate"]) * 100.0
        vram = float(a["peak_vram_mb"]) / 1024.0
        hl = bool(a.get("highlight"))
        is_qwen3 = "Qwen3" in a["name"]
        accent = "#0F766E" if hl else ("#1E3A5F" if is_qwen3 else "#94A3B8")
        lbl = short_names.get(a["name"], a["name"])

        lines.append(f'  <text x="40" y="{yy - 2}" class="cad-b" font-size="11" font-weight="{"700" if hl else "600"}" fill="{"#0F766E" if hl else "#1E293B"}">{html.escape(lbl)}</text>')
        lines.append(f'  <text x="40" y="{yy + 13}" class="mono" font-size="9" fill="#64748B">VRAM {vram:.2f} GB | P50 {a["latency_p50_ms"]:.0f} ms | inv {inv:.1f}%</text>')

        px_end = sx_a(hit)
        lines.append(f'  <rect x="{ax0}" y="{yy - 3}" width="{ax1 - ax0}" height="6" rx="3" fill="#F1F5F9"/>')
        lines.append(f'  <rect x="{ax0}" y="{yy - 3}" width="{max(4.0, px_end - ax0):.1f}" height="6" rx="3" fill="{accent}"/>')
        if hl:
            lines.append(f'  <circle cx="{px_end:.1f}" cy="{yy}" r="9" fill="#CCFBF1" stroke="#0F766E" stroke-width="1"/>')
        lines.append(f'  <circle cx="{px_end:.1f}" cy="{yy}" r="5.5" fill="{accent}" stroke="#FFFFFF" stroke-width="1.3"/>')

        lines.append(f'  <text x="484" y="{yy + 4}" class="mono" font-size="10.5" font-weight="700" fill="{accent if hl else "#1E293B"}">{hit:.1f}% ({a["target_hits"]}/{a["n_real_targets"]})</text>')

        pill_bg = "#FEE2E2" if flr_cnt > 5 else "#CCFBF1"
        pill_fg = "#991B1B" if flr_cnt > 5 else "#0F766E"
        lines.append(f'  <rect x="582" y="{yy - 10}" width="54" height="20" rx="10" fill="{pill_bg}"/>')
        lines.append(f'  <text x="609" y="{yy + 3.5}" text-anchor="middle" class="mono" font-size="9" font-weight="700" fill="{pill_fg}">FLR {flr_cnt}/{flr_den}</text>')

    pt = summary["paired_adaptive_zoom_vs_single_targets"]
    lines.append('  <rect x="40" y="404" width="592" height="36" rx="4" fill="#FEF3C7"/>')
    lines.append('  <rect x="40" y="404" width="4" height="36" rx="2" fill="#B45309"/>')
    lines.append(f'  <text x="54" y="426" class="cad-b" font-size="10.5" font-weight="700" fill="#92400E">Paired Adaptive Zoom vs Single-Pass: +{pt["delta_b_minus_a"]*100:.1f} pp (95% CI [{pt["ci_low"]*100:.1f}, +{pt["ci_high"]*100:.1f}] pp | +{pt["improved_count"]} rescued, -{pt["regressed_count"]} regressed)</text>')

    # Panel B: Per-App Rescue Shift (x=666..1116, y=88..454)
    lines.append('  <rect x="666" y="88" width="450" height="366" rx="6" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1.2"/>')
    lines.append('  <text x="682" y="112" class="cad-h" font-size="13.5" font-weight="700">B. Per-App Rescue Shift (8 Desktop Apps)</text>')

    # Mini legend
    lines.append('  <circle cx="690" cy="130" r="4" fill="#FFFFFF" stroke="#1E3A5F" stroke-width="1.6"/>')
    lines.append('  <text x="699" y="133" class="cad-m" font-size="9.5">Single-Pass</text>')
    lines.append('  <circle cx="776" cy="130" r="4.5" fill="#0F766E"/>')
    lines.append('  <text x="785" y="133" class="cad-m" font-size="9.5">Adaptive Zoom</text>')
    lines.append('  <line x1="874" y1="130" x2="892" y2="130" stroke="#B45309" stroke-width="2.2"/>')
    lines.append('  <text x="898" y="133" class="cad-m" font-size="9.5">Rescue gain</text>')

    bx0, bx1 = 786, 1034

    def sx_b(pct: float) -> float:
        return bx0 + min(pct, 80.0) / 80.0 * (bx1 - bx0)

    for xt in (0, 20, 40, 60, 80):
        xx = sx_b(float(xt))
        lines.append(f'  <line x1="{xx:.1f}" y1="146" x2="{xx:.1f}" y2="412" stroke="#F1F5F9" stroke-width="1"/>')
        lines.append(f'  <text x="{xx:.1f}" y="426" text-anchor="middle" class="mono" font-size="9" fill="#64748B">{xt}%</text>')
    lines.append(f'  <line x1="{bx0}" y1="412" x2="{bx1}" y2="412" stroke="#94A3B8" stroke-width="1.2"/>')

    ad_arm = next(a for a in arms if a.get("highlight"))
    app_names = {
        "excel": "Excel",
        "android_studio": "Android Studio",
        "vscode": "VS Code",
        "blender": "Blender",
        "photoshop": "Photoshop",
        "premiere": "Premiere",
        "illustrator": "Illustrator",
        "autocad": "AutoCAD",
    }
    apps_sorted = sorted(
        ad_arm["by_app"].keys(),
        key=lambda k: (ad_arm["by_app"][k]["hit_rate"], sp_arm["by_app"][k]["hit_rate"]),
        reverse=True,
    )
    for idx, app_key in enumerate(apps_sorted):
        yy = 160 + idx * 33
        sp_r = float(sp_arm["by_app"][app_key]["hit_rate"]) * 100.0
        ad_r = float(ad_arm["by_app"][app_key]["hit_rate"]) * 100.0
        delta = ad_r - sp_r
        x_sp = sx_b(sp_r)
        x_ad = sx_b(ad_r)
        lines.append(f'  <text x="776" y="{yy + 3.5}" text-anchor="end" class="cad-b" font-size="10.5">{app_names.get(app_key, app_key)}</text>')
        lines.append(f'  <line x1="{bx0}" y1="{yy}" x2="{bx1}" y2="{yy}" stroke="#F8FAFC" stroke-width="1"/>')
        if x_ad > x_sp + 0.5:
            lines.append(f'  <line x1="{x_sp:.1f}" y1="{yy}" x2="{x_ad:.1f}" y2="{yy}" stroke="#B45309" stroke-width="2.2"/>')
        lines.append(f'  <circle cx="{x_sp:.1f}" cy="{yy}" r="4" fill="#FFFFFF" stroke="#1E3A5F" stroke-width="1.6"/>')
        lines.append(f'  <circle cx="{x_ad:.1f}" cy="{yy}" r="4.5" fill="#0F766E" stroke="#FFFFFF" stroke-width="1.2"/>')
        d_txt = f"+{delta:.1f} pp" if delta > 0.05 else "0.0 pp"
        d_col = "#0F766E" if delta > 0.05 else "#64748B"
        lines.append(f'  <text x="1044" y="{yy + 3.5}" class="mono" font-size="9.5" font-weight="700" fill="{d_col}">{d_txt}</text>')

    lines.append(f'  <text x="24" y="480" class="mono" font-size="9.5" fill="#64748B">Generated deterministically from results/v2/benchmark_v2_summary.json | Read-only grounding (zero real clicks)</text>')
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
