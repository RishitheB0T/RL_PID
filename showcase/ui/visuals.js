// showcase/ui/visuals.js : the animated picture of each process (canvas 2D, no libraries)
// ---------------------------------------------------------------
// CS1  "Magnetic levitation"  : a ball held at a target height by an electromagnet.
//                               Unstable like CS1: a little too close/far and it runs away.
// CS2  same levitation, but the magnet's commands travel down a long cable and arrive 0.4 s
//                               late (the dead time) - you can see the pulses travelling.
// CS3  "Runaway reactor"      : a vessel whose temperature runs away unless the heater/cooler
//                               (the control input) holds it.
// PEND inverted pendulum      : cart and pole; the cart has to move to keep the pole up.
// These are illustrations of the output y, labelled as such; the maths is the transfer function.
// ---------------------------------------------------------------

const C = { rl: '#33e0ff', fx: '#ffb547', sp: '#f4f7ff', bad: '#ff5c7a', good: '#3dffa8', u: '#a98bff', dim: '#66655f', line: 'rgba(236,235,231,0.14)' };
const lerp = (a, b, t) => a + (b - a) * t;
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

export class Stage {
  constructor(canvas) {
    this.c = canvas; this.ctx = canvas.getContext('2d');
    this.disp = {}; this.fx = []; this.time = 0;
    new ResizeObserver(() => this.resize()).observe(canvas); this.resize();
  }
  resize() {
    const r = this.c.getBoundingClientRect(), d = Math.min(window.devicePixelRatio || 1, 2);
    this.W = r.width; this.H = r.height;
    this.c.width = Math.round(r.width * d); this.c.height = Math.round(r.height * d);
    this.ctx.setTransform(d, 0, 0, d, 0, 0);
  }
  setProcess(info) { this.info = info; this.disp = {}; this.fx = []; }
  // a shockwave ring where the disturbance hit
  burst(kind = 'kick') { this.fx.push({ t: 0, kind }); }

  draw(f, wallDt) {
    const { ctx, W, H } = this; if (!this.info || W < 10) return;
    this.time += wallDt;
    // ease the drawn values toward the newest sample, so 10 Hz data still moves at 60 fps
    const k = 1 - Math.exp(-wallDt / Math.max(0.03, Math.min(0.12, (this.info.dt / Math.max(f.speed, 0.25)) * 0.9)));
    const ease = (key, v) => { if (!Number.isFinite(v)) return this.disp[key] ?? 0; const o = this.disp[key]; this.disp[key] = o === undefined ? v : lerp(o, v, k); return this.disp[key]; };
    f.ease = ease;
    ctx.clearRect(0, 0, W, H);
    this.backdrop();
    const id = this.info.id;
    if (id === 'cs1' || id === 'cs2') this.maglev(f, id === 'cs2');
    else if (id === 'cs3') this.reactor(f);
    else this.pendulum(f);
    if (id !== 'pendulum') {   // CS1-3 are transfer functions: the picture only shows y, say so
      ctx.font = '11px "IBM Plex Sans", sans-serif'; ctx.fillStyle = C.dim; ctx.textAlign = 'right'; ctx.textBaseline = 'alphabetic';
      ctx.fillText('illustration · y computed exactly from G(s)', W - 12, H - 10);
    }
    this.fx = this.fx.filter(e => (e.t += wallDt) < 0.9);
  }

  backdrop() {
    const { ctx, W, H } = this;
    ctx.fillStyle = '#0c0d0f'; ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = 'rgba(236,235,231,0.07)';
    for (let x = (W / 2) % 24; x < W; x += 24) for (let y = (H / 2) % 24; y < H; y += 24) ctx.fillRect(x, y, 1, 1);
  }

  // vertical ruler with the output scale; returns the value -> pixel map
  ruler(x, top, bot, lo, hi, label) {
    const { ctx } = this, Y = (v) => bot - (v - lo) / (hi - lo) * (bot - top);
    ctx.strokeStyle = C.line; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(x + .5, top); ctx.lineTo(x + .5, bot); ctx.stroke();
    ctx.font = '10px "IBM Plex Mono", monospace'; ctx.fillStyle = C.dim; ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
    const step = (hi - lo) > 4 ? 1 : 0.5;
    for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) {
      const y = Math.round(Y(v)) + .5;
      ctx.beginPath(); ctx.moveTo(x - 4, y); ctx.lineTo(x + 4, y); ctx.stroke();
      ctx.fillText(v.toFixed(1), x - 8, y);
    }
    if (label) { ctx.save(); ctx.translate(x - 34, (top + bot) / 2); ctx.rotate(-Math.PI / 2); ctx.textAlign = 'center'; ctx.fillText(label, 0, 0); ctx.restore(); }
    return Y;
  }

  targetLine(x0, x1, y, text) {
    const { ctx } = this;
    ctx.save(); ctx.strokeStyle = 'rgba(244,247,255,0.7)'; ctx.setLineDash([6, 6]); ctx.lineDashOffset = -this.time * 20; ctx.lineWidth = 1.2;
    ctx.beginPath(); ctx.moveTo(x0, y); ctx.lineTo(x1, y); ctx.stroke(); ctx.restore();
    ctx.font = '600 10px "IBM Plex Sans", sans-serif'; ctx.fillStyle = 'rgba(244,247,255,0.8)'; ctx.textAlign = 'left'; ctx.textBaseline = 'bottom';
    ctx.fillText(text, x1 + 6, y + 4);
  }

  rings(x, y, color) {
    const { ctx } = this;
    for (const e of this.fx) {
      const p = e.t / 0.9;
      ctx.strokeStyle = color || C.bad; ctx.globalAlpha = 1 - p; ctx.lineWidth = 2.5 * (1 - p) + .5;
      ctx.beginPath(); ctx.arc(x, y, 14 + p * 70, 0, Math.PI * 2); ctx.stroke();
      ctx.beginPath(); ctx.arc(x, y, 8 + p * 40, 0, Math.PI * 2); ctx.stroke();
    }
    ctx.globalAlpha = 1;
  }

  glowBall(x, y, r, color, alpha = 1, dead = false) {
    const { ctx } = this;
    ctx.save(); ctx.globalAlpha = alpha;
    const col = dead ? C.bad : color;
    const halo = ctx.createRadialGradient(x, y, r * 0.4, x, y, r * 3);
    halo.addColorStop(0, col + '66'); halo.addColorStop(1, col + '00');
    ctx.fillStyle = halo; ctx.beginPath(); ctx.arc(x, y, r * 3, 0, 7); ctx.fill();
    const body = ctx.createRadialGradient(x - r * .35, y - r * .4, r * .1, x, y, r);
    body.addColorStop(0, '#ffffff'); body.addColorStop(0.35, col); body.addColorStop(1, shade(col, -0.55));
    ctx.fillStyle = body; ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.fill();
    ctx.restore();
  }

  // ===================== CS1 / CS2: magnetic levitation =====================
  maglev(f, delayed) {
    const { ctx, W, H, info } = this, s = f.s;
    const lo = -0.6, hi = 2.6;
    const cx = delayed ? W * 0.6 : W * 0.5;
    const magTop = 66, magH = 50, top = magTop + magH + 26, bot = H - 26;
    const Y = this.ruler(cx - 190, top, bot, lo, hi, 'output y');
    const uMax = info.uLimit;
    // the command that is acting on the magnet now (CS2: the one sent `delay` ago)
    const uNow = delayed ? (s?.pipe?.length ? s.pipe[0] : (f.uDelayed ?? s?.u ?? 0)) : (s?.u ?? 0);
    const power = clamp(Math.abs(f.ease('u', uNow)) / (uMax * 0.25), 0, 1);

    // field lines
    ctx.save();
    for (let i = 0; i < 6; i++) {
      const ph = (this.time * 0.6 + i / 6) % 1, ry = top + (bot - top) * ph * 0.9;
      ctx.strokeStyle = uNow >= 0 ? C.rl : C.u; ctx.globalAlpha = (1 - ph) * 0.22 * (0.25 + power);
      ctx.lineWidth = 1.2; ctx.beginPath(); ctx.ellipse(cx, magTop + magH, 40 + ph * 120, ry - magTop - magH + 8, 0, 0, Math.PI); ctx.stroke();
    }
    ctx.restore();

    // electromagnet: iron core + coil, glowing with the current
    const mx = cx - 60, mw = 120;
    ctx.fillStyle = '#1a2440'; roundRect(ctx, mx, magTop, mw, magH, 10); ctx.fill();
    ctx.strokeStyle = 'rgba(140,170,255,0.3)'; ctx.stroke();
    for (let i = 0; i < 9; i++) {
      const x = mx + 10 + i * (mw - 20) / 8;
      ctx.strokeStyle = `rgba(255,${Math.round(150 + 60 * power)},${Math.round(80 + 40 * power)},${0.35 + 0.65 * power})`;
      ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(x, magTop + 8); ctx.lineTo(x, magTop + magH - 8); ctx.stroke();
    }
    ctx.save(); ctx.shadowColor = C.rl; ctx.shadowBlur = 30 * power;
    ctx.fillStyle = '#2c3a63'; roundRect(ctx, cx - 24, magTop + magH, 48, 12, 4); ctx.fill(); ctx.restore();
    ctx.font = '600 10px "IBM Plex Sans", sans-serif'; ctx.fillStyle = C.dim; ctx.textAlign = 'center';
    ctx.fillText('ELECTROMAGNET', cx, magTop - 8);

    // target height
    const r = s?.r ?? 0;
    this.targetLine(cx - 140, cx + 120, Y(f.ease('r', r)), 'target');

    // ghost ball: the fixed PID
    if (f.compare && s?.twin) {
      const ty = f.ease('ty', clamp(s.twin.y, lo - 1, hi + 1));
      this.glowBall(cx - 64, Y(ty), 13, C.fx, s.twin.ranAway ? 0.35 : 0.8, s.twin.ranAway);
      ctx.fillStyle = C.fx; ctx.font = '600 10px "IBM Plex Sans", sans-serif'; ctx.textAlign = 'right';
      ctx.fillText('fixed PID', cx - 84, Y(ty) + 4);
    }
    // trail + ball: the RL agent
    const y = f.ease('y', clamp(s?.y ?? 0, lo - 1, hi + 1)), by = Y(y);
    if (f.cols && f.cols.y.length > 2) {
      const a = f.cols.y, n = a.length, m = Math.min(n, 30);
      for (let i = 0; i < m; i++) {
        const v = a[n - m + i]; if (!Number.isFinite(v)) continue;
        ctx.fillStyle = C.rl; ctx.globalAlpha = (i / m) * 0.25;
        ctx.beginPath(); ctx.arc(cx + (m - i) * 2.2, Y(clamp(v, lo - 1, hi + 1)), 2 + i / m * 3, 0, 7); ctx.fill();
      }
      ctx.globalAlpha = 1;
    }
    this.glowBall(cx, by, 18, C.rl, 1, s?.ranAway);
    ctx.fillStyle = C.rl; ctx.font = '700 11px "IBM Plex Mono", monospace'; ctx.textAlign = 'left';
    ctx.fillText('RL  y = ' + (s?.y ?? 0).toFixed(2), cx + 28, by - 16);
    this.rings(cx, by);

    // CS2: controller -> long cable -> magnet, with the command pulses in flight
    if (delayed) {
      const bx = W * 0.06, bw = Math.min(150, W * 0.2), byy = magTop + 2;
      ctx.fillStyle = 'rgba(169,139,255,0.12)'; ctx.strokeStyle = C.u; ctx.lineWidth = 1.2;
      roundRect(ctx, bx, byy, bw, 46, 10); ctx.fill(); ctx.stroke();
      ctx.fillStyle = C.u; ctx.font = '700 12px "IBM Plex Sans", sans-serif'; ctx.textAlign = 'center';
      ctx.fillText('RL + PID', bx + bw / 2, byy + 20);
      ctx.font = '10px "IBM Plex Mono", monospace'; ctx.fillStyle = C.dim;
      ctx.fillText(`sends u = ${fmt(s?.u ?? 0)}`, bx + bw / 2, byy + 36);
      // cable: a meander from the box to the magnet
      const x0 = bx + bw, x1 = mx, yC = byy + 23;
      const path = []; const seg = 6;
      for (let i = 0; i <= 120; i++) { const t = i / 120; path.push([lerp(x0, x1, t), yC + Math.sin(t * Math.PI * seg) * 14]); }
      ctx.strokeStyle = 'rgba(169,139,255,0.35)'; ctx.lineWidth = 3; ctx.beginPath();
      path.forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)); ctx.stroke();
      // pulses: the last `d` commands, oldest at the magnet end
      const pipe = s?.pipe || f.pipe || [];
      const d = pipe.length;
      for (let j = 0; j < d; j++) {
        // pipe[0] arrives next (at the magnet); pipe[d-1] was just sent
        const frac = 1 - (j + (f.subStep || 0)) / Math.max(1, d);
        const p = path[Math.round(clamp(frac, 0, 1) * 120)];
        const mag = clamp(Math.abs(pipe[j]) / (uMax * 0.2), 0.15, 1);
        ctx.save(); ctx.shadowColor = C.u; ctx.shadowBlur = 14;
        ctx.fillStyle = pipe[j] >= 0 ? C.u : C.ki || '#ff6fb5';
        ctx.beginPath(); ctx.arc(p[0], p[1], 3 + 5 * mag, 0, 7); ctx.fill(); ctx.restore();
      }
      ctx.font = '600 11px "IBM Plex Sans", sans-serif'; ctx.fillStyle = C.u; ctx.textAlign = 'center';
      const dl = (f.params?.delay ?? 0.4);
      ctx.fillText(`⏱  commands arrive ${dl.toFixed(1)} s late`, (x0 + x1) / 2, yC + 38);
    }
  }

  // ===================== CS3: runaway reactor =====================
  reactor(f) {
    const { ctx, W, H, info } = this, s = f.s;
    const lo = -0.6, hi = 2.6;
    const vx = W * 0.5 - 90, vw = 180, vy = 74, vh = H - 140;
    const y = f.ease('y', clamp(s?.y ?? 0, lo - 1, hi + 1));
    const heat = clamp((y - lo) / (hi - lo), 0, 1);
    const u = f.ease('u', s?.u ?? 0), power = clamp(Math.abs(u) / (info.uLimit * 0.6), 0, 1);
    // liquid colour: cool blue -> hot orange -> red
    const liquid = mix3('#2b6cff', '#ff9a3c', '#ff3355', heat);

    // flames (u > 0 heats) or frost (u < 0 cools) under the vessel
    const fy = vy + vh + 8;
    for (let i = 0; i < 9; i++) {
      const x = vx + 18 + i * (vw - 36) / 8, flick = 0.6 + 0.4 * Math.sin(this.time * 14 + i * 1.7);
      const hgt = 6 + 30 * power * flick;
      const col = u >= 0 ? '#ff8a3c' : '#7fd8ff';
      const g = ctx.createLinearGradient(0, fy + 34, 0, fy + 34 - hgt);
      g.addColorStop(0, col + 'ff'); g.addColorStop(1, col + '00');
      ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(x - 7, fy + 34); ctx.quadraticCurveTo(x, fy + 34 - hgt * 1.4, x + 7, fy + 34); ctx.fill();
    }
    ctx.fillStyle = C.dim; ctx.font = '600 10px "IBM Plex Sans", sans-serif'; ctx.textAlign = 'center';
    ctx.fillText(u >= 0 ? `HEATER  ${fmt(u)}` : `COOLER  ${fmt(u)}`, vx + vw / 2, fy + 50);

    // vessel
    ctx.save();
    roundRect(ctx, vx, vy, vw, vh, 26); ctx.clip();
    ctx.fillStyle = '#0b1222'; ctx.fillRect(vx, vy, vw, vh);
    const lvl = vy + vh * 0.18;
    const g = ctx.createLinearGradient(0, lvl, 0, vy + vh);
    g.addColorStop(0, liquid + 'cc'); g.addColorStop(1, shade(liquid, -0.5) + 'ee');
    ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(vx, lvl);
    for (let x = vx; x <= vx + vw; x += 6) ctx.lineTo(x, lvl + Math.sin(x * 0.08 + this.time * 3) * 3);
    ctx.lineTo(vx + vw, vy + vh); ctx.lineTo(vx, vy + vh); ctx.fill();
    // bubbles: more and faster when hot
    const nb = Math.round(6 + 26 * heat);
    for (let i = 0; i < nb; i++) {
      const seed = i * 97.13, speed = 0.15 + 0.5 * heat + (i % 5) * 0.03;
      const p = (this.time * speed + (seed % 1)) % 1;
      const bx = vx + 14 + ((seed * 13.7) % (vw - 28)) + Math.sin(this.time * 2 + i) * 4;
      const byy = vy + vh - 8 - p * (vy + vh - 8 - lvl);
      ctx.fillStyle = 'rgba(255,255,255,0.35)'; ctx.beginPath(); ctx.arc(bx, byy, 1.5 + (i % 3), 0, 7); ctx.fill();
    }
    // stirrer
    const ang = this.time * (2 + 6 * heat);
    ctx.strokeStyle = 'rgba(220,230,255,0.55)'; ctx.lineWidth = 3;
    ctx.beginPath(); ctx.moveTo(vx + vw / 2, vy - 10); ctx.lineTo(vx + vw / 2, vy + vh - 60); ctx.stroke();
    const sw = 40 * Math.cos(ang);
    ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(vx + vw / 2 - sw, vy + vh - 60); ctx.lineTo(vx + vw / 2 + sw, vy + vh - 60); ctx.stroke();
    ctx.restore();
    ctx.save(); ctx.shadowColor = liquid; ctx.shadowBlur = 30 * heat;
    ctx.strokeStyle = s?.ranAway ? C.bad : 'rgba(180,200,255,0.45)'; ctx.lineWidth = 2.5;
    roundRect(ctx, vx, vy, vw, vh, 26); ctx.stroke(); ctx.restore();
    ctx.fillStyle = C.dim; ctx.font = '600 10px "IBM Plex Sans", sans-serif'; ctx.textAlign = 'center';
    ctx.fillText('REACTOR', vx + vw / 2, vy - 16);
    this.rings(vx + vw / 2, vy + vh / 2, C.bad);

    // thermometer gauge on the right: the output y
    const gx = vx + vw + 80, top = vy + 6, bot = vy + vh - 6;
    const Y = this.ruler(gx - 24, top, bot, lo, hi, '');
    ctx.fillStyle = '#0b1222'; roundRect(ctx, gx - 9, top - 6, 18, bot - top + 12, 9); ctx.fill();
    ctx.strokeStyle = 'rgba(180,200,255,0.3)'; ctx.lineWidth = 1; ctx.stroke();
    const yy = clamp(Y(y), top - 4, bot + 4);
    const tg = ctx.createLinearGradient(0, bot, 0, top); tg.addColorStop(0, '#2b6cff'); tg.addColorStop(0.55, '#ff9a3c'); tg.addColorStop(1, '#ff3355');
    ctx.save(); ctx.shadowColor = C.rl; ctx.shadowBlur = 10; ctx.fillStyle = tg; roundRect(ctx, gx - 5, yy, 10, bot + 4 - yy, 5); ctx.fill(); ctx.restore();
    ctx.fillStyle = C.rl; ctx.beginPath(); ctx.moveTo(gx + 12, yy); ctx.lineTo(gx + 22, yy - 6); ctx.lineTo(gx + 22, yy + 6); ctx.fill();
    ctx.font = '700 11px "IBM Plex Mono", monospace'; ctx.textAlign = 'left'; ctx.fillText('RL ' + (s?.y ?? 0).toFixed(2), gx + 26, yy + 4);
    if (f.compare && s?.twin) {
      const ty = clamp(Y(f.ease('ty', clamp(s.twin.y, lo - 1, hi + 1))), top - 4, bot + 4);
      ctx.fillStyle = C.fx; ctx.globalAlpha = s.twin.ranAway ? .4 : 1;
      ctx.beginPath(); ctx.moveTo(gx - 12 - 22, ty); ctx.lineTo(gx - 22 - 22, ty - 6); ctx.lineTo(gx - 22 - 22, ty + 6); ctx.fill();
      ctx.textAlign = 'right'; ctx.font = '600 10px "IBM Plex Sans", sans-serif'; ctx.fillText('fixed', gx - 50, ty + 4); ctx.globalAlpha = 1;
    }
    this.targetLine(gx - 20, gx + 14, Y(f.ease('r', s?.r ?? 0)), '');
    ctx.fillStyle = 'rgba(244,247,255,0.8)'; ctx.font = '600 10px "IBM Plex Sans", sans-serif'; ctx.textAlign = 'left';
    ctx.fillText('target', gx + 26, Y(f.ease('r', s?.r ?? 0)) - 10);
    ctx.fillStyle = C.dim; ctx.textAlign = 'center'; ctx.fillText('TEMPERATURE  (output y)', gx, vy - 16);

    // left: how hot is it running away? a mini note
    ctx.textAlign = 'left'; ctx.font = '11px "IBM Plex Sans", sans-serif'; ctx.fillStyle = C.dim;
    const lx = Math.max(16, vx - 220);
    wrap(ctx, 'Like an exothermic reaction: the hotter it gets, the faster it heats itself. Left alone it runs away.', lx, vy + 20, 170, 15);
  }

  // ===================== Inverted pendulum =====================
  // The cart is free to roll (only the tilt is controlled), so the camera follows the cart.
  pendulum(f) {
    const { ctx, W, H, info } = this, s = f.s;
    const st = s?.state || { x: 0, theta: 0 };
    const len = (f.params?.length ?? 0.5) * 2;                 // full pole length (m)
    const trackY = H - 64;
    const scale = Math.min(W / 5, (H - 170) / (len * 1.05));   // px per metre
    const cam = f.ease('cam', st.x);                           // camera centre (m)
    const X = (m) => W / 2 + (m - cam) * scale;
    // track: endless rail with metre marks that scroll past
    ctx.strokeStyle = 'rgba(180,200,255,0.35)'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(0, trackY); ctx.lineTo(W, trackY); ctx.stroke();
    ctx.font = '10px "IBM Plex Mono", monospace'; ctx.textAlign = 'center';
    const m0 = Math.floor(cam - W / 2 / scale) - 1, m1 = Math.ceil(cam + W / 2 / scale) + 1;
    for (let m = m0; m <= m1; m += 0.5) {
      const x = X(m), major = Math.abs(m % 1) < 1e-9;
      ctx.strokeStyle = major ? 'rgba(140,170,255,0.3)' : C.line; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(x, trackY + 5); ctx.lineTo(x, trackY + (major ? 14 : 9)); ctx.stroke();
      if (major) { ctx.fillStyle = m === 0 ? C.sp : C.dim; ctx.fillText(m + ' m', x, trackY + 26); }
    }
    // the start position
    const x0 = X(0); if (x0 > -20 && x0 < W + 20) { ctx.fillStyle = 'rgba(244,247,255,0.5)'; ctx.fillRect(x0 - 1, trackY - 10, 2, 10); }

    const sign = /−u|-u/.test(info.controlLabel || '') ? -1 : 1;   // engine: cart force = −u
    const poleLen = len * scale;
    const drawCart = (state, color, alpha, dead, key) => {
      const x = X(f.ease(key + 'x', state.x)), th = f.ease(key + 'th', state.theta);
      ctx.save(); ctx.globalAlpha = alpha;
      const cw = Math.max(70, 0.35 * scale), ch = 28, cy = trackY - ch - 8;
      ctx.fillStyle = '#0b1222'; ctx.strokeStyle = color; ctx.lineWidth = 2;
      const spin = (state.x * scale) / 7;
      for (const dx of [-cw / 2 + 14, cw / 2 - 14]) {
        ctx.beginPath(); ctx.arc(x + dx, trackY - 6, 7, 0, 7); ctx.fill(); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(x + dx, trackY - 6); ctx.lineTo(x + dx + Math.cos(spin) * 6, trackY - 6 + Math.sin(spin) * 6); ctx.stroke();
      }
      const g = ctx.createLinearGradient(0, cy, 0, cy + ch); g.addColorStop(0, shade(color, -0.2)); g.addColorStop(1, shade(color, -0.65));
      ctx.fillStyle = g; roundRect(ctx, x - cw / 2, cy, cw, ch, 8); ctx.fill(); ctx.strokeStyle = color; ctx.lineWidth = 1.5; ctx.stroke();
      const px = x, py = cy + 4, tx = px + Math.sin(th) * poleLen, ty = py - Math.cos(th) * poleLen;
      ctx.shadowColor = dead ? C.bad : color; ctx.shadowBlur = 16;
      ctx.strokeStyle = dead ? C.bad : '#e8eeff'; ctx.lineWidth = 6; ctx.lineCap = 'round';
      ctx.beginPath(); ctx.moveTo(px, py); ctx.lineTo(tx, ty); ctx.stroke();
      ctx.shadowBlur = 0; ctx.fillStyle = '#0b1222'; ctx.strokeStyle = color; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(px, py, 6, 0, 7); ctx.fill(); ctx.stroke();
      ctx.restore();
      if (alpha === 1) this.glowBall(tx, ty, 13, color, 1, dead);
      else { ctx.save(); ctx.globalAlpha = alpha; ctx.fillStyle = color; ctx.beginPath(); ctx.arc(tx, ty, 10, 0, 7); ctx.fill(); ctx.restore(); }
      return { x, py, tx, ty, th, cy, cw };
    };
    // the fixed PID's cart: drawn where it is; if it rolled off screen, an arrow at the edge
    if (f.compare && s?.twin?.state) {
      const tx = X(s.twin.state.x);
      if (tx > -60 && tx < W + 60) drawCart(s.twin.state, C.fx, s.twin.ranAway ? 0.25 : 0.4, s.twin.ranAway, 't');
      else {
        const ex = tx < 0 ? 16 : W - 16, dir = tx < 0 ? -1 : 1;
        ctx.fillStyle = C.fx; ctx.beginPath(); ctx.moveTo(ex + dir * 8, trackY - 40); ctx.lineTo(ex - dir * 4, trackY - 48); ctx.lineTo(ex - dir * 4, trackY - 32); ctx.fill();
        ctx.font = '600 10px "IBM Plex Sans", sans-serif'; ctx.textAlign = tx < 0 ? 'left' : 'right';
        ctx.fillText(`fixed PID ${Math.abs(s.twin.state.x - st.x).toFixed(1)} m ${tx < 0 ? 'behind' : 'ahead'}`, ex + (tx < 0 ? 12 : -12), trackY - 54);
      }
    }
    const me = drawCart(st, C.rl, 1, s?.ranAway, 'm');
    // target lean (the setpoint) and the actual tilt
    const rDeg = f.ease('r', s?.r ?? 0), rRad = rDeg * Math.PI / 180;
    ctx.save(); ctx.strokeStyle = 'rgba(244,247,255,0.55)'; ctx.setLineDash([5, 6]); ctx.lineDashOffset = -this.time * 20; ctx.lineWidth = 1.2;
    ctx.beginPath(); ctx.moveTo(me.x, me.py); ctx.lineTo(me.x + Math.sin(rRad) * poleLen * 1.08, me.py - Math.cos(rRad) * poleLen * 1.08); ctx.stroke(); ctx.restore();
    ctx.fillStyle = 'rgba(244,247,255,0.8)'; ctx.font = '600 10px "IBM Plex Sans", sans-serif'; ctx.textAlign = 'center';
    ctx.fillText('target', me.x + Math.sin(rRad) * poleLen * 1.14, me.py - Math.cos(rRad) * poleLen * 1.14 - 4);
    ctx.strokeStyle = C.ki; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(me.x, me.py, 34, -Math.PI / 2, -Math.PI / 2 + me.th, me.th < 0); ctx.stroke();
    ctx.fillStyle = C.ki; ctx.font = '700 11px "IBM Plex Mono", monospace'; ctx.textAlign = 'left';
    ctx.fillText(`φ ${(me.th * 180 / Math.PI).toFixed(1)}°`, me.x + 40, me.py - 30);
    // the cart force
    const F = sign * f.ease('u', s?.u ?? 0), L = clamp(F / info.uLimit, -1, 1) * 110;
    if (Math.abs(L) > 2) {
      const ay = me.cy + 14, sx = me.x + Math.sign(L) * (me.cw / 2 + 6);
      ctx.save(); ctx.strokeStyle = C.u; ctx.fillStyle = C.u; ctx.shadowColor = C.u; ctx.shadowBlur = 12; ctx.lineWidth = 4;
      ctx.beginPath(); ctx.moveTo(sx, ay); ctx.lineTo(sx + L, ay); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(sx + L + Math.sign(L) * 10, ay); ctx.lineTo(sx + L, ay - 7); ctx.lineTo(sx + L, ay + 7); ctx.fill(); ctx.restore();
      ctx.fillStyle = C.u; ctx.font = '600 10px "IBM Plex Mono", monospace'; ctx.textAlign = 'center';
      ctx.fillText(`F ${F.toFixed(1)} N`, sx + L / 2, ay - 10);
    }
    // cart position readout
    ctx.fillStyle = C.dim; ctx.font = '10px "IBM Plex Mono", monospace'; ctx.textAlign = 'right';
    ctx.fillText(`cart x = ${st.x.toFixed(2)} m · camera follows the cart`, W - 14, H - 8);
    this.rings(me.tx, me.ty);
  }
}

// ---------- helpers ----------
function roundRect(ctx, x, y, w, h, r) {
  ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath();
}
function hex(c) { const n = parseInt(c.slice(1), 16); return [n >> 16 & 255, n >> 8 & 255, n & 255]; }
function toHex([r, g, b]) { return '#' + [r, g, b].map(v => Math.round(clamp(v, 0, 255)).toString(16).padStart(2, '0')).join(''); }
function shade(c, amt) { const [r, g, b] = hex(c); return toHex(amt < 0 ? [r * (1 + amt), g * (1 + amt), b * (1 + amt)] : [r + (255 - r) * amt, g + (255 - g) * amt, b + (255 - b) * amt]); }
function mix(a, b, t) { const A = hex(a), B = hex(b); return toHex(A.map((v, i) => lerp(v, B[i], t))); }
function mix3(a, b, c, t) { return t < 0.5 ? mix(a, b, t * 2) : mix(b, c, (t - 0.5) * 2); }
function fmt(v) { return (v >= 0 ? '+' : '') + v.toFixed(Math.abs(v) >= 10 ? 1 : 2); }
function wrap(ctx, text, x, y, maxW, lh) {
  let line = ''; for (const w of text.split(' ')) { const t = line ? line + ' ' + w : w;
    if (ctx.measureText(t).width > maxW && line) { ctx.fillText(line, x, y); y += lh; line = w; } else line = t; }
  if (line) ctx.fillText(line, x, y);
}
C.ki = '#ff6fb5';
