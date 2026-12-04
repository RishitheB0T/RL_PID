// showcase/ui/chart.js : a small, fast strip chart on <canvas> (no libraries)
// ---------------------------------------------------------------
// new StripChart(canvas, { lanes: [ { series: [...], label, fmt } ], window })
//   each series: { key, color, width, dash, glow, fill, step }
// chart.draw(cols, tNow, events) where cols are the Float64Array columns from sim.series().
// The y-range follows the visible data smoothly so the picture never jumps.
// ---------------------------------------------------------------

const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();

export class StripChart {
  constructor(canvas, opts) {
    this.c = canvas; this.ctx = canvas.getContext('2d');
    this.opts = opts;
    this.ranges = opts.lanes.map(() => null);
    this.window = opts.window || 20;
    this.unit = 's';
    new ResizeObserver(() => this.resize()).observe(canvas);
    this.resize();
  }
  resize() {
    const r = this.c.getBoundingClientRect(), d = Math.min(window.devicePixelRatio || 1, 2);
    this.w = Math.max(10, r.width); this.h = Math.max(10, r.height);
    this.c.width = Math.round(this.w * d); this.c.height = Math.round(this.h * d);
    this.ctx.setTransform(d, 0, 0, d, 0, 0);
  }
  setWindow(seconds, unit) { this.window = seconds; this.unit = unit; this.ranges = this.ranges.map(() => null); }
  resetRanges() { this.ranges = this.ranges.map(() => null); }

  draw(cols, tNow, events = []) {
    const ctx = this.ctx, W = this.w, H = this.h, lanes = this.opts.lanes;
    ctx.clearRect(0, 0, W, H);
    const titled = lanes.some((l) => l.yTitle);
    const padL = titled ? 58 : 44, padR = 8, padT = 6, padB = 18, gap = 10;
    const laneH = (H - padT - padB - gap * (lanes.length - 1)) / lanes.length;
    const t1 = Math.max(tNow, this.window), t0 = t1 - this.window;
    const X = (t) => padL + (t - t0) / (t1 - t0) * (W - padL - padR);
    const n = cols ? cols.t.length : 0;
    // first visible index
    let i0 = 0; if (n) { while (i0 < n - 1 && cols.t[i0] < t0) i0++; i0 = Math.max(0, i0 - 1); }

    const grid = 'rgba(236,235,231,0.06)', axis = css('--dim') || '#56627f';
    ctx.font = '10px "IBM Plex Mono", monospace';

    lanes.forEach((lane, li) => {
      const top = padT + li * (laneH + gap), bot = top + laneH;
      // ---- y range from visible data (plus fixed extras), eased ----
      let lo = Infinity, hi = -Infinity;
      for (const s of lane.series) {
        const a = cols?.[s.key]; if (!a) continue;
        for (let i = i0; i < n; i++) { const v = a[i]; if (Number.isFinite(v)) { if (v < lo) lo = v; if (v > hi) hi = v; } }
      }
      if (lane.include) for (const v of lane.include) { lo = Math.min(lo, v); hi = Math.max(hi, v); }
      if (!Number.isFinite(lo)) { lo = 0; hi = 1; }
      if (lane.clip) { lo = Math.max(lo, lane.clip[0]); hi = Math.min(hi, lane.clip[1]); }
      let span = hi - lo; if (span < (lane.minSpan || 1e-6)) { const m = (hi + lo) / 2; span = lane.minSpan || 1; lo = m - span / 2; hi = m + span / 2; }
      lo -= span * 0.12; hi += span * 0.12;
      const prev = this.ranges[li];
      const cur = prev ? { lo: prev.lo + (lo - prev.lo) * 0.12, hi: prev.hi + (hi - prev.hi) * 0.12 } : { lo, hi };
      // never cut data off: expand immediately, shrink slowly
      if (lo < cur.lo) cur.lo = lo; if (hi > cur.hi) cur.hi = hi;
      this.ranges[li] = cur;
      const Y = (v) => bot - (v - cur.lo) / (cur.hi - cur.lo) * laneH;

      // ---- grid + labels ----
      const ticks = niceTicks(cur.lo, cur.hi, laneH < 70 ? 2 : Math.round(laneH / 34));
      let lastLabelY = -1e9;
      ctx.lineWidth = 1; ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
      for (const tv of ticks) {
        const y = Math.round(Y(tv)) + 0.5; if (y < top - 1 || y > bot + 1) continue;
        ctx.strokeStyle = Math.abs(tv) < 1e-12 ? 'rgba(236,235,231,0.16)' : grid;
        ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(W - padR, y); ctx.stroke();
        if (Math.abs(y - lastLabelY) >= 12 && y > top + 4 && y < bot - 2) { ctx.fillStyle = axis; ctx.fillText(fmtTick(tv), padL - 6, y); lastLabelY = y; }
      }
      if (lane.yTitle) {                       // axis title with units, written up the left edge
        ctx.save(); ctx.translate(9, top + laneH / 2); ctx.rotate(-Math.PI / 2);
        ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillStyle = axis;
        ctx.font = '10px "IBM Plex Sans", sans-serif'; ctx.fillText(lane.yTitle, 0, 0); ctx.restore();
        ctx.font = '10px "IBM Plex Mono", monospace';
      }
      if (lane.label) {
        ctx.textAlign = 'left'; ctx.textBaseline = 'top'; ctx.font = '600 10px "IBM Plex Sans", sans-serif';
        ctx.fillStyle = lane.labelColor || axis; ctx.fillText(lane.label, padL + 6, top + 2);
        ctx.font = '10px "IBM Plex Mono", monospace';
      }

      // ---- event markers ----
      if (li === 0 || lane.markers) for (const ev of events) {
        if (ev.t < t0 || ev.t > t1) continue;
        const x = Math.round(X(ev.t)) + 0.5;
        const col = ev.type === 'setpoint' ? 'rgba(244,247,255,0.22)' : ev.type === 'param' || ev.type === 'noise' || ev.type === 'controller' ? 'rgba(255,181,71,0.25)' : 'rgba(255,92,122,0.4)';
        ctx.strokeStyle = col; ctx.setLineDash([2, 4]);
        ctx.beginPath(); ctx.moveTo(x, top); ctx.lineTo(x, bot); ctx.stroke(); ctx.setLineDash([]);
        if (li === 0 && ev.type !== 'setpoint' && ev.type !== 'param' && ev.type !== 'noise') {
          ctx.fillStyle = '#ff5c7a'; ctx.beginPath(); ctx.arc(x, top + 3, 3, 0, 7); ctx.fill();
        }
      }

      // ---- series ----
      ctx.save(); ctx.beginPath(); ctx.rect(padL, top - 2, W - padL - padR, laneH + 4); ctx.clip();
      for (const s of lane.series) {
        const a = cols?.[s.key]; if (!a || n < 2) continue;
        ctx.beginPath(); let pen = false;
        for (let i = i0; i < n; i++) {
          const v = a[i]; if (!Number.isFinite(v)) { pen = false; continue; }
          const x = X(cols.t[i]), y = Y(v);
          if (!pen) { ctx.moveTo(x, y); pen = true; }
          else if (s.step) { ctx.lineTo(x, Y(a[i - 1])); ctx.lineTo(x, y); }
          else ctx.lineTo(x, y);
        }
        if (s.fill) {
          // soft area under the line, down to the lane bottom
          ctx.save(); const g = ctx.createLinearGradient(0, top, 0, bot);
          g.addColorStop(0, s.fill); g.addColorStop(1, 'rgba(0,0,0,0)');
          ctx.lineTo(X(cols.t[n - 1]), bot); ctx.lineTo(X(cols.t[i0]), bot); ctx.closePath();
          ctx.fillStyle = g; ctx.fill(); ctx.restore();
          // redraw stroke path (fill closed it)
          ctx.beginPath(); pen = false;
          for (let i = i0; i < n; i++) { const v = a[i]; if (!Number.isFinite(v)) { pen = false; continue; }
            const x = X(cols.t[i]), y = Y(v); if (!pen) { ctx.moveTo(x, y); pen = true; } else ctx.lineTo(x, y); }
        }
        ctx.strokeStyle = s.color; ctx.lineWidth = s.width || 1.6; ctx.setLineDash(s.dash || []);
        ctx.lineJoin = 'round'; ctx.lineCap = 'round';
        if (s.glow) { ctx.shadowColor = s.color; ctx.shadowBlur = s.glow; }
        ctx.stroke(); ctx.shadowBlur = 0; ctx.setLineDash([]);
        // live dot at the newest point
        if (s.dot && Number.isFinite(a[n - 1])) {
          const x = X(cols.t[n - 1]), y = Y(a[n - 1]);
          ctx.fillStyle = s.color;
          ctx.beginPath(); ctx.arc(x, y, 3.2, 0, 7); ctx.fill(); ctx.shadowBlur = 0;
        }
      }
      ctx.restore();
    });

    // ---- time axis ----
    ctx.fillStyle = axis; ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';
    for (const tv of niceTicks(t0, t1, Math.max(3, Math.round(W / 90)))) {
      if (tv < t0 || tv > t1 || X(tv) > W - padR - 62) continue;
      ctx.fillText(fmtTick(tv), X(tv), H - 4);
    }
    ctx.textAlign = 'right'; ctx.fillText(`time (${this.unit})`, W - padR, H - 4);
  }
}

// ---- helpers ----
export function niceTicks(lo, hi, count) {
  const span = hi - lo; if (!(span > 0)) return [lo];
  const raw = span / count, mag = Math.pow(10, Math.floor(Math.log10(raw)));
  const step = [1, 2, 2.5, 5, 10].map(m => m * mag).find(s => s >= raw) || 10 * mag;
  const out = []; for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) out.push(Math.abs(v) < 1e-12 ? 0 : +v.toPrecision(12));
  return out;
}
export function fmtTick(v) {
  const a = Math.abs(v);
  if (a >= 1000) return (v / 1000).toFixed(a >= 10000 ? 0 : 1) + 'k';
  if (a >= 100 || Number.isInteger(v)) return String(Math.round(v * 100) / 100);
  if (a >= 1) return v.toFixed(1).replace(/\.0$/, '');
  return v.toFixed(2);
}

// tiny sparkline for the process tabs
export function sparkline(canvas, ys, rs, color, ok) {
  const r = canvas.getBoundingClientRect(), d = Math.min(window.devicePixelRatio || 1, 2);
  const W = r.width, H = r.height; if (W < 2) return;
  if (canvas.width !== Math.round(W * d)) { canvas.width = Math.round(W * d); canvas.height = Math.round(H * d); }
  const ctx = canvas.getContext('2d'); ctx.setTransform(d, 0, 0, d, 0, 0); ctx.clearRect(0, 0, W, H);
  const n = ys.length; if (n < 2) return;
  let lo = Infinity, hi = -Infinity;
  for (let i = 0; i < n; i++) { for (const v of [ys[i], rs[i]]) if (Number.isFinite(v)) { lo = Math.min(lo, v); hi = Math.max(hi, v); } }
  if (hi - lo < 0.2) { const m = (hi + lo) / 2; lo = m - 0.1; hi = m + 0.1; }
  const X = (i) => i / (n - 1) * W, Y = (v) => H - 2 - (v - lo) / (hi - lo) * (H - 4);
  ctx.strokeStyle = 'rgba(244,247,255,0.25)'; ctx.setLineDash([2, 3]); ctx.lineWidth = 1;
  ctx.beginPath(); for (let i = 0; i < n; i++) i ? ctx.lineTo(X(i), Y(rs[i])) : ctx.moveTo(X(i), Y(rs[i])); ctx.stroke();
  ctx.setLineDash([]);
  ctx.strokeStyle = ok ? color : '#ff5c7a'; ctx.lineWidth = 1.3;
  ctx.beginPath(); for (let i = 0; i < n; i++) i ? ctx.lineTo(X(i), Y(ys[i])) : ctx.moveTo(X(i), Y(ys[i])); ctx.stroke();
  ctx.shadowBlur = 0;
}
