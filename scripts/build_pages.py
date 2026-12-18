"""Build the static GitHub Pages interactive Replay & Diagnostics explorer (Pilot vs Held-Out v2)."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PILOT_FILE = ROOT / "results" / "benchmark_summary.json"
V2_FILE = ROOT / "results" / "v2" / "benchmark_v2_summary.json"
OUT_DIR = ROOT / "build" / "site"

HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <title>ZoomGround-Guard · 4K GUI Grounding &amp; Crop-Zoom Replay</title>
  <style>
    :root { --bg:#0d1117; --card:#161b22; --border:#30363d; --fg:#e6edf3; --muted:#8b949e; --accent:#58a6ff; --green:#3fb950; --orange:#d29922; --red:#f85149; }
    * { box-sizing:border-box; }
    body { margin:0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; background:var(--bg); color:var(--fg); line-height:1.5; }
    header { padding:24px 28px; border-bottom:1px solid var(--border); background:#11161d; }
    header h1 { margin:0 0 6px; font-size:24px; }
    header p { margin:0; color:var(--muted); max-width:940px; font-size:14px; }
    main { max-width:1180px; margin:0 auto; padding:22px 20px 60px; }
    .controls { display:flex; flex-wrap:wrap; gap:10px; align-items:center; margin-bottom:20px; background:var(--card); border:1px solid var(--border); border-radius:10px; padding:12px 14px; }
    button.tab, select { background:#0d1117; color:var(--fg); border:1px solid var(--border); border-radius:6px; padding:6px 12px; font-size:13px; cursor:pointer; }
    button.tab.active { border-color:var(--accent); color:var(--accent); background:rgba(88,166,255,.12); font-weight:600; }
    .grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:14px; margin-bottom:20px; }
    .card { background:var(--card); border:1px solid var(--border); border-radius:10px; padding:16px; margin-bottom:20px; }
    .metric { font-size:24px; font-weight:700; color:var(--accent); }
    .label { font-size:11px; color:var(--muted); text-transform:uppercase; letter-spacing:.04em; }
    .note { font-size:13px; color:var(--muted); margin:6px 0 0; }
    table { width:100%; border-collapse:collapse; font-size:13.5px; }
    th, td { text-align:left; padding:9px 10px; border-bottom:1px solid var(--border); }
    th { color:var(--muted); font-weight:600; }
    svg { width:100%; height:auto; background:#090c10; border:1px solid var(--border); border-radius:8px; }
    .legend { display:flex; flex-wrap:wrap; gap:14px; font-size:12px; color:var(--muted); margin:8px 0 12px; }
    .dot { display:inline-block; width:10px; height:10px; border-radius:50%; margin-right:5px; vertical-align:middle; }
    @media (max-width:640px) { header { padding:18px 16px; } main { padding:16px 12px 48px; } table { font-size:12px; } }
  </style>
</head>
<body>
  <header>
    <h1>ZoomGround-Guard · 4K GUI Grounding &amp; Crop-Zoom Safety Replay</h1>
    <p>Read-only dry-run localization audit on <code>likaixin/ScreenSpot-Pro</code> (official high-res targets reported separately from synthetic absent-target refusal stress cases). Zero automated clicks on real devices.</p>
  </header>
  <main>
    <div class="controls">
      <span class="label">Benchmark Run:</span>
      <button id="btnV2" class="tab active" onclick="setMode('v2')">Held-Out v2 (200 targets + 50 synthetic absent)</button>
      <button id="btnPilot" class="tab" onclick="setMode('pilot')">Historical Pilot (60 targets + 10 synthetic absent)</button>
    </div>
    <div id="kpis" class="grid"></div>
    <div class="card">
      <h2 id="armTitle" style="margin-top:0;">Model &amp; Crop-Zoom Ablation</h2>
      <div style="overflow-x:auto;"><table id="armTable"></table></div>
      <p id="armNote" class="note"></p>
    </div>
    <div class="card" id="diagCard" style="display:none;">
      <h2 style="margin-top:0;">Qwen2.5-VL-3B Legacy Root-Cause Diagnosis &amp; Paired Bootstrap 95% CIs</h2>
      <div id="diagBody" class="note" style="color:var(--fg);"></div>
    </div>
    <div class="card">
      <h2 style="margin-top:0;">Interactive Case Replay <span style="font-size:12px;color:var(--orange);font-weight:500;">(Reconstructed Visualization from exact coordinates)</span></h2>
      <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin-bottom:10px;">
        <select id="caseSelect" onchange="drawCase()"></select>
        <span id="caseMeta" class="note" style="margin:0;"></span>
      </div>
      <div class="legend">
        <span><span class="dot" style="background:#3fb950"></span>Ground-Truth Target Box</span>
        <span><span class="dot" style="background:#f85149"></span>Stage-1 Coarse Point</span>
        <span><span class="dot" style="background:#d29922"></span>Stage-2 Crop Window</span>
        <span><span class="dot" style="background:#58a6ff"></span>Stage-2 Zoom Point</span>
      </div>
      <svg id="replaySvg" viewBox="0 0 960 440"></svg>
      <p class="note"><strong>Disclosure:</strong> Reconstructed coordinate visualization showing exact original pixel aspect ratio, ground-truth bounding box, Stage-1 prediction, Stage-2 crop window, and inverse-mapped Stage-2 prediction (raw third-party software screenshots are not redistributed).</p>
    </div>
  </main>
  <script src="data.js"></script>
  <script>
    const D = window.ZOOMGROUND_DATA;
    let MODE = D.v2 ? 'v2' : 'pilot';
    if (!D.v2) { document.getElementById('btnV2').style.display = 'none'; }

    function setMode(m) {
      MODE = m;
      document.getElementById('btnV2').classList.toggle('active', m === 'v2');
      document.getElementById('btnPilot').classList.toggle('active', m === 'pilot');
      render();
    }

    function cur() { return (MODE === 'v2' && D.v2) ? D.v2 : D.pilot; }

    function render() {
      const d = cur();
      const isV2 = (MODE === 'v2' && D.v2);
      const best = d.arms.find(a => a.highlight) || d.arms[d.arms.length - 1];

      if (isV2) {
        const pf = d.paired_fixed_zoom_vs_single_targets;
        const pa = d.paired_adaptive_zoom_vs_single_targets;
        document.getElementById('kpis').innerHTML = [
          ['Held-Out Split', d.dataset_label],
          ['Hardware', d.hardware_label],
          ['Best Target Hit Rate', `${(best.target_hit_rate*100).toFixed(1)}% (${best.target_hits}/${best.n_real_targets})`],
          ['Synthetic Absent FLR', `${best.synthetic_absent_false_locations}/${best.n_synthetic_absent} (${(best.synthetic_absent_flr*100).toFixed(1)}%)`],
        ].map(([l,v]) => `<div class="card" style="margin:0"><div class="label">${l}</div><div class="metric">${v}</div></div>`).join('');

        document.getElementById('armTitle').textContent = 'Held-Out v2 Model & Crop-Zoom Ablation (Real Targets vs Synthetic Absent Separated)';
        document.getElementById('armTable').innerHTML =
          `<thead><tr><th>Arm</th><th>Target Hit</th><th>Coverage</th><th>Selective Acc</th><th>Synthetic Absent FLR</th><th>Invalid Rate</th><th>Mean Px Err</th><th>Calls/Task</th><th>P50 (ms)</th><th>Isolated Peak VRAM</th></tr></thead><tbody>` +
          d.arms.map(a => `<tr${a.highlight?' style="background:rgba(88,166,255,.08)"':''}><td><strong>${a.name}</strong></td><td><strong>${(a.target_hit_rate*100).toFixed(1)}%</strong> (${a.target_hits}/${a.n_real_targets})</td><td>${(a.target_coverage*100).toFixed(1)}%</td><td>${a.selective_accuracy!==null?(a.selective_accuracy*100).toFixed(1)+'%':'-'}</td><td>${a.synthetic_absent_false_locations}/${a.n_synthetic_absent}</td><td>${(a.invalid_rate*100).toFixed(1)}%</td><td>${a.mean_pixel_error ?? '-'} px</td><td>${a.calls_per_task}</td><td>${a.latency_p50_ms}</td><td>${(a.peak_vram_mb/1024).toFixed(2)} GB</td></tr>`).join('') + `</tbody>`;
        document.getElementById('armNote').textContent = `UI-TARS-1.5-7B status: ${d.uitars_status}. All ${d.excluded_pilot_ids_count} historical pilot IDs strictly excluded.`;

        document.getElementById('diagCard').style.display = 'block';
        const dg = d.qwen25_legacy_diagnosis;
        document.getElementById('diagBody').innerHTML =
          `<p><strong>Qwen2.5-VL-3B Legacy Prompt Diagnosis (${dg.subset}):</strong> Target Hit = <strong>${(dg.target_hit_rate*100).toFixed(1)}%</strong>, Invalid Rate = <strong>${(dg.invalid_rate*100).toFixed(1)}%</strong>, Failure Taxonomy = <code>${JSON.stringify(dg.failure_taxonomy)}</code>.</p>` +
          `<p><strong>Paired Bootstrap 95% CIs (Real Targets, n=${pf.n_cases}, screenshots=${pf.n_screenshots}):</strong><br>` +
          `Fixed Crop-Zoom vs Single-Pass: <strong>${pf.delta_b_minus_a>=0?'+':''}${(pf.delta_b_minus_a*100).toFixed(1)} pp</strong> (95% CI [${(pf.ci_low*100).toFixed(1)}, ${(pf.ci_high*100).toFixed(1)}] pp; +${pf.improved_count} rescued / -${pf.regressed_count} regressed)<br>` +
          `Adaptive Crop-Zoom vs Single-Pass: <strong>${pa.delta_b_minus_a>=0?'+':''}${(pa.delta_b_minus_a*100).toFixed(1)} pp</strong> (95% CI [${(pa.ci_low*100).toFixed(1)}, ${(pa.ci_high*100).toFixed(1)}] pp; +${pa.improved_count} rescued / -${pa.regressed_count} regressed)</p>`;
      } else {
        document.getElementById('kpis').innerHTML = [
          ['Historical Pilot', d.dataset_label],
          ['Hardware', d.hardware_label],
          ['Pilot Target Hit Rate', `${(best.target_hit_rate*100).toFixed(1)}% (${best.counts.hits}/${best.counts.targets})`],
          ['Synthetic Absent FLR', `${best.counts.false_locations}/${best.counts.absent}`],
        ].map(([l,v]) => `<div class="card" style="margin:0"><div class="label">${l}</div><div class="metric">${v}</div></div>`).join('');
        document.getElementById('armTitle').textContent = 'Historical Pilot Evaluation (60 ScreenSpot-Pro Targets + 10 Synthetic Absent Cases)';
        document.getElementById('armTable').innerHTML =
          `<thead><tr><th>Arm</th><th>Target Hit</th><th>Micro Acc (60+10)</th><th>Synthetic Absent FLR</th><th>Invalid</th><th>P50 (ms)</th><th>Peak VRAM</th></tr></thead><tbody>` +
          d.arms.map(a => `<tr${a.highlight?' style="background:rgba(88,166,255,.08)"':''}><td><strong>${a.name}</strong></td><td><strong>${(a.target_hit_rate*100).toFixed(1)}%</strong> (${a.counts.hits}/${a.counts.targets})</td><td>${(a.micro_accuracy*100).toFixed(1)}%</td><td>${a.counts.false_locations}/${a.counts.absent}</td><td>${a.invalid}/${a.n}</td><td>${a.latency_p50_ms}</td><td>${(a.peak_vram_mb/1024).toFixed(2)} GB</td></tr>`).join('') + `</tbody>`;
        document.getElementById('armNote').textContent = `Pilot paired target delta: +${(d.paired_targets_only.delta_b_minus_a*100).toFixed(1)} pp (95% CI [${(d.paired_targets_only.ci_low*100).toFixed(1)}, ${(d.paired_targets_only.ci_high*100).toFixed(1)}] pp; +${d.paired_targets_only.improved_count} rescued / -${d.paired_targets_only.regressed_count} regressed). Note: Qwen3-VL-4B Single & Crop-Zoom shared one session VRAM counter in the pilot.`;
        document.getElementById('diagCard').style.display = 'none';
      }

      const sel = document.getElementById('caseSelect');
      sel.innerHTML = (d.replays || []).map((r, i) => {
        const tag = r.target === null ? '[SYNTHETIC ABSENT]' : (r.zoom_hit && !r.coarse_hit ? '[RESCUED]' : (!r.zoom_hit && r.coarse_hit ? '[REGRESSED]' : (r.zoom_hit ? '[HIT]' : '[MISS]')));
        return `<option value="${i}">${tag} ${r.id} (${r.orig_size[0]}x${r.orig_size[1]})</option>`;
      }).join('');
      drawCase();
    }

    function drawCase() {
      const d = cur();
      const idx = parseInt(document.getElementById('caseSelect').value || '0', 10);
      const r = (d.replays || [])[idx];
      if (!r) return;
      document.getElementById('caseMeta').textContent = `${r.group} · "${r.instruction}"`;
      const [ow, oh] = r.orig_size;
      const W = 960, H = 440, pad = 24;
      const scale = Math.min((W - 2*pad)/ow, (H - 2*pad)/oh);
      const rw = ow*scale, rh = oh*scale, ox = (W - rw)/2, oy = (H - rh)/2;
      const sx = x => ox + x*scale, sy = y => oy + y*scale;

      let svg = `<rect x="${ox}" y="${oy}" width="${rw}" height="${rh}" fill="#11161d" stroke="#30363d" stroke-width="1.5"/>`;
      svg += `<text x="${ox+8}" y="${oy+18}" fill="#8b949e" font-size="11" font-family="monospace">Reconstructed Frame ${ow}x${oh}px</text>`;
      if (r.crop_window) {
        const [l,t,ri,b] = r.crop_window;
        svg += `<rect x="${sx(l)}" y="${sy(t)}" width="${(ri-l)*scale}" height="${(b-t)*scale}" fill="rgba(210,153,34,.08)" stroke="#d29922" stroke-width="1.5" stroke-dasharray="6 4"/>`;
      }
      if (r.target) {
        const [l,t,ri,b] = r.target;
        svg += `<rect x="${sx(l)}" y="${sy(t)}" width="${Math.max(4,(ri-l)*scale)}" height="${Math.max(4,(b-t)*scale)}" fill="rgba(63,185,80,.28)" stroke="#3fb950" stroke-width="2"/>`;
      } else {
        svg += `<text x="${W/2}" y="${H/2}" fill="#d29922" font-size="15" text-anchor="middle" font-weight="600">SYNTHETIC ABSENT TARGET — Expected: abstain (Stage-1=${r.coarse_status}, Stage-2=${r.zoom_status})</text>`;
      }
      if (r.coarse_point) {
        svg += `<circle cx="${sx(r.coarse_point[0])}" cy="${sy(r.coarse_point[1])}" r="5.5" fill="#f85149" stroke="#0d1117" stroke-width="1.5"/>`;
      }
      if (r.zoom_point) {
        svg += `<circle cx="${sx(r.zoom_point[0])}" cy="${sy(r.zoom_point[1])}" r="5.5" fill="#58a6ff" stroke="#0d1117" stroke-width="1.5"/>`;
      }
      document.getElementById('replaySvg').innerHTML = svg;
    }

    render();
  </script>
</body>
</html>
"""


def build_site() -> None:
    if not PILOT_FILE.exists():
        raise FileNotFoundError(f"Missing {PILOT_FILE}")
    pilot = json.loads(PILOT_FILE.read_text(encoding="utf-8"))
    v2 = json.loads(V2_FILE.read_text(encoding="utf-8")) if V2_FILE.exists() else None
    payload = {"pilot": pilot, "v2": v2}
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "index.html").write_text(HTML_TEMPLATE, encoding="utf-8")
    (OUT_DIR / "data.js").write_text(
        "window.ZOOMGROUND_DATA = " + json.dumps(payload, separators=(",", ":"), ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )
    (OUT_DIR / "benchmark_summary.json").write_text(json.dumps(pilot, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if v2 is not None:
        (OUT_DIR / "benchmark_v2_summary.json").write_text(json.dumps(v2, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Built ZoomGround-Guard Pages site in {OUT_DIR} (v2={'present' if v2 else 'pilot-only'})")


if __name__ == "__main__":
    build_site()
