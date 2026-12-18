"""Build the static GitHub Pages interactive replay explorer from verified results/ JSON."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS_FILE = ROOT / "results" / "benchmark_summary.json"
OUT_DIR = ROOT / "build" / "site"


HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <title>ZoomGround-Guard · Interactive High-Res GUI Grounding Explorer</title>
  <style>
    :root { --bg:#0d1117; --card:#161b22; --border:#30363d; --fg:#e6edf3; --muted:#8b949e; --accent:#58a6ff; --green:#3fb950; --orange:#d29922; --red:#f85149; }
    * { box-sizing:border-box; }
    body { margin:0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; background:var(--bg); color:var(--fg); line-height:1.5; }
    header { padding:24px 28px; border-bottom:1px solid var(--border); background:#11161d; }
    header h1 { margin:0 0 6px; font-size:24px; }
    header p { margin:0; color:var(--muted); max-width:900px; }
    main { max-width:1180px; margin:0 auto; padding:24px 20px 60px; }
    .grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:14px; margin-bottom:22px; }
    .card { background:var(--card); border:1px solid var(--border); border-radius:10px; padding:16px; }
    .metric { font-size:28px; font-weight:700; color:var(--accent); }
    .label { font-size:12px; color:var(--muted); text-transform:uppercase; letter-spacing:.04em; }
    table { width:100%; border-collapse:collapse; font-size:14px; }
    th, td { text-align:left; padding:10px 12px; border-bottom:1px solid var(--border); }
    th { color:var(--muted); font-weight:600; }
    .badge { display:inline-block; padding:2px 8px; border-radius:999px; font-size:12px; font-weight:600; }
    .ok { background:rgba(63,185,80,.15); color:var(--green); }
    .warn { background:rgba(210,153,34,.15); color:var(--orange); }
    .bad { background:rgba(248,81,73,.15); color:var(--red); }
    .controls { display:flex; gap:10px; flex-wrap:wrap; margin:16px 0; align-items:center; }
    select, button { background:#0d1117; color:var(--fg); border:1px solid var(--border); padding:8px 12px; border-radius:8px; cursor:pointer; }
    svg { width:100%; height:auto; background:#090c10; border:1px solid var(--border); border-radius:8px; }
    .legend { display:flex; gap:16px; flex-wrap:wrap; font-size:13px; color:var(--muted); margin-top:8px; }
    .dot { display:inline-block; width:10px; height:10px; border-radius:2px; margin-right:6px; }
  </style>
</head>
<body>
  <header>
    <h1>ZoomGround-Guard · Interactive Grounding &amp; Crop-Zoom Explorer</h1>
    <p>Read-only GUI localization audit on real high-resolution screenshots. Inspect Stage-1 coarse predictions, Stage-2 Crop-Zoom windows, inverse-projected final points, and retained failure cases without API keys or live device clicks.</p>
  </header>
  <main>
    <div id="kpis" class="grid"></div>
    <div class="card" style="margin-bottom:22px;">
      <h2 style="margin-top:0;">Verified Model &amp; Architecture Comparison</h2>
      <div style="overflow-x:auto;"><table id="summaryTable"></table></div>
    </div>
    <div class="card">
      <h2 style="margin-top:0;">Auditable Spatial Replay (Ground Truth vs Coarse vs Stage-2 Crop-Zoom)</h2>
      <div class="controls">
        <label>Case: <select id="caseSelect"></select></label>
        <span id="caseMeta" style="color:var(--muted);font-size:13px;"></span>
      </div>
      <svg id="replaySvg" viewBox="0 0 960 540"></svg>
      <div class="legend">
        <span><i class="dot" style="background:#3fb950"></i>Ground-Truth Target Box</span>
        <span><i class="dot" style="background:#d29922"></i>Stage-1 Coarse Point</span>
        <span><i class="dot" style="background:#58a6ff"></i>Stage-2 Zoom Crop Window</span>
        <span><i class="dot" style="background:#f85149"></i>Stage-2 Refined Point</span>
      </div>
    </div>
  </main>
  <script src="data.js"></script>
  <script>
    const d = window.ZOOMGROUND_DATA;
    const kpiBox = document.getElementById('kpis');
    const topArm = d.arms.find(a => a.highlight) || d.arms[0];
    const kpis = [
      ['Dataset', d.dataset_label],
      ['Hardware', d.hardware_label],
      ['Best Micro Acc', (topArm.micro_accuracy * 100).toFixed(1) + '%'],
      ['Zoom Gain (Paired)', d.paired_zoom_gain_label || 'N/A'],
    ];
    kpiBox.innerHTML = kpis.map(([l,v]) => `<div class="card"><div class="label">${l}</div><div class="metric">${v}</div></div>`).join('');

    const tbl = document.getElementById('summaryTable');
    tbl.innerHTML = `<thead><tr><th>Arm</th><th>Space</th><th>n</th><th>Micro Acc</th><th>Macro Acc</th><th>Invalid</th><th>P50 (ms)</th><th>Peak VRAM (MB)</th></tr></thead><tbody>` +
      d.arms.map(a => `<tr><td><strong>${a.name}</strong></td><td><code>${a.space}</code></td><td>${a.n}</td><td><span class="badge ${a.micro_accuracy>=0.7?'ok':a.micro_accuracy>=0.4?'warn':'bad'}">${(a.micro_accuracy*100).toFixed(1)}%</span></td><td>${(a.macro_accuracy*100).toFixed(1)}%</td><td>${a.invalid}</td><td>${a.latency_p50_ms ?? '-'}</td><td>${a.peak_vram_mb ?? '-'}</td></tr>`).join('') +
      `</tbody>`;

    const sel = document.getElementById('caseSelect');
    const svg = document.getElementById('replaySvg');
    const meta = document.getElementById('caseMeta');
    d.replays.forEach((r, i) => {
      const opt = document.createElement('option');
      opt.value = i;
      opt.textContent = `${r.id} [${r.group}] (${r.coarse_hit?'coarse HIT':'coarse MISS'} -> ${r.zoom_hit?'zoom HIT':'zoom MISS'})`;
      sel.appendChild(opt);
    });
    function renderCase(idx) {
      const r = d.replays[idx];
      if (!r) return;
      const [W, H] = r.orig_size;
      const sx = 960 / W, sy = 540 / H;
      meta.textContent = `Resolution ${W}x${H} | Instruction: ${r.instruction}`;
      let html = '';
      for (let x=0; x<=960; x+=96) html += `<line x1="${x}" y1="0" x2="${x}" y2="540" stroke="#1f2630" stroke-width="1"/>`;
      for (let y=0; y<=540; y+=54) html += `<line x1="0" y1="${y}" x2="960" y2="${y}" stroke="#1f2630" stroke-width="1"/>`;
      if (r.crop_window) {
        const [cl,ct,cr,cb] = r.crop_window;
        html += `<rect x="${cl*sx}" y="${ct*sy}" width="${(cr-cl)*sx}" height="${(cb-ct)*sy}" fill="rgba(88,166,255,0.08)" stroke="#58a6ff" stroke-dasharray="6,4" stroke-width="2"/>`;
      }
      if (r.target) {
        const [l,t,ri,b] = r.target;
        html += `<rect x="${l*sx}" y="${t*sy}" width="${Math.max(4,(ri-l)*sx)}" height="${Math.max(4,(b-t)*sy)}" fill="rgba(63,185,80,0.22)" stroke="#3fb950" stroke-width="2.5"/>`;
      }
      if (r.coarse_point) {
        const [cx,cy] = r.coarse_point;
        html += `<circle cx="${cx*sx}" cy="${cy*sy}" r="6" fill="none" stroke="#d29922" stroke-width="3"/>`;
      }
      if (r.zoom_point) {
        const [zx,zy] = r.zoom_point;
        html += `<circle cx="${zx*sx}" cy="${zy*sy}" r="5" fill="#f85149" stroke="#ffffff" stroke-width="1.5"/>`;
      }
      svg.innerHTML = html;
    }
    sel.addEventListener('change', e => renderCase(Number(e.target.value)));
    renderCase(0);
  </script>
</body>
</html>
"""


def build_site() -> None:
    if not RESULTS_FILE.exists():
        raise FileNotFoundError(f"Missing {RESULTS_FILE}")
    data = json.loads(RESULTS_FILE.read_text(encoding="utf-8"))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "index.html").write_text(HTML_TEMPLATE, encoding="utf-8")
    (OUT_DIR / "data.js").write_text(
        "window.ZOOMGROUND_DATA = " + json.dumps(data, separators=(",", ":"), ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )
    (OUT_DIR / "benchmark_summary.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Built GitHub Pages site in {OUT_DIR} ({len(data.get('arms', []))} arms, {len(data.get('replays', []))} replays)")


if __name__ == "__main__":
    build_site()
