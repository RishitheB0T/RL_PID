// showcase/ui/mock-engine.js : a stand-in for showcase/engine until the real engine is merged.
// ---------------------------------------------------------------
// Implements the same API as showcase/engine/API.md, so the UI does not care which one it gets.
// The three process models are the real ones from cases/cs1.py, cs2.py, cs3.py and the PID is
// core/pid.py. The "RL" controller here is NOT the trained agent: it is a small hand-written gain
// schedule around the best fixed PID, only so the dashboard moves. The UI shows a "mock engine"
// badge whenever this file is in use.
// ---------------------------------------------------------------

export const IS_MOCK = true;

const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

// small seeded random generator (mulberry32) + Box-Muller, so RL and twin see the same noise
function rng(seed) {
  let a = seed >>> 0;
  const uni = () => { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  return () => { let u = 0; while (u === 0) u = uni(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * uni()); };
}

// ----- the PID of core/pid.py -----
class PID {
  constructor(dt, limit) { this.dt = dt; this.limit = limit; this.reset(); }
  reset() { this.integral = 0; this.yPrev = null; }
  control(r, y, Kp, Ki, Kd) {
    const e = r - y, dy = this.yPrev === null ? 0 : y - this.yPrev;
    this.integral = clamp(this.integral + Ki * e * this.dt, -this.limit, this.limit);
    this.yPrev = y;
    return clamp(Kp * (r - y) + this.integral - Kd * dy / this.dt, -this.limit, this.limit);
  }
}

export const PROCESSES = [
  {
    id: 'cs1', name: 'Unstable first order', tf: 'G(s) = 1 / (s − 1)', kind: 'first-order',
    dt: 0.1, timeUnit: 's', actionRepeat: 2, uLimit: 100, yLimit: 100,
    outputLabel: 'Output y', controlLabel: 'Control u', setpointRange: [0, 2], testStep: 1, defaultSpeed: 1,
    params: [
      { key: 'a', label: 'Unstable pole a', min: 0.5, max: 1.5, step: 0.05, default: 1, unit: '1/s' },
      { key: 'K', label: 'Process gain K', min: 0.5, max: 1.5, step: 0.05, default: 1, unit: '' },
    ],
    disturbances: { kick: 0.3, impulse: 5, load: 2 },
    fixedPid: { Kp: 10.5, tau_i: 1.15, tau_d: 0 },
    published: { overshoot: 15.1, settling: 0.9, ise: 0.106, iae: 0.164 },
  },
  {
    id: 'cs2', name: 'Unstable with dead time', tf: 'G(s) = e^(−0.4s) / (s − 1)', kind: 'first-order',
    dt: 0.1, timeUnit: 's', actionRepeat: 2, uLimit: 100, yLimit: 100,
    outputLabel: 'Output y', controlLabel: 'Control u', setpointRange: [0, 2], testStep: 1, defaultSpeed: 1,
    params: [
      { key: 'a', label: 'Unstable pole a', min: 0.8, max: 1.2, step: 0.05, default: 1, unit: '1/s' },
      { key: 'K', label: 'Process gain K', min: 0.7, max: 1.3, step: 0.05, default: 1, unit: '' },
      { key: 'delay', label: 'Dead time', min: 0.2, max: 0.6, step: 0.1, default: 0.4, unit: 's' },
    ],
    disturbances: { kick: 0.2, impulse: 2, load: 0.5 },
    fixedPid: { Kp: 2.375, tau_i: 2.4, tau_d: 0.275 },
    published: { overshoot: 78.9, settling: 7.9, ise: 1.183, iae: 1.988 },
  },
  {
    id: 'cs3', name: "Authors' hard process", tf: 'G(s) = (0.772s − 0.173) / (3.1s − 1)', kind: 'first-order',
    dt: 1.0, timeUnit: 'min', actionRepeat: 2, uLimit: 100, yLimit: 50,
    outputLabel: 'Output y', controlLabel: 'Control u', setpointRange: [0, 2], testStep: 1, defaultSpeed: 10,
    params: [
      { key: 'pole', label: 'Pole (× authors)', min: 0.7, max: 1.3, step: 0.05, default: 1, unit: '×' },
      { key: 'K', label: 'Gain (× authors)', min: 0.7, max: 1.3, step: 0.05, default: 1, unit: '×' },
    ],
    disturbances: { kick: 0.3, impulse: 20, load: 5 },
    fixedPid: { Kp: 42.5, tau_i: 3.75, tau_d: 0.15 },
    published: { overshoot: 32.1, settling: 5, ise: 1.136, iae: 1.599 },
  },
  {
    id: 'pendulum', name: 'Inverted pendulum', tf: 'cart–pole · θ = 0 is upright', kind: 'pendulum',
    dt: 0.02, timeUnit: 's', actionRepeat: 2, uLimit: 40, yLimit: 2.4,
    outputLabel: 'Cart position x (m)', controlLabel: 'Force (N)', setpointRange: [-1.5, 1.5], testStep: 1, defaultSpeed: 1,
    params: [
      { key: 'mPole', label: 'Pole mass', min: 0.05, max: 0.3, step: 0.01, default: 0.1, unit: 'kg' },
      { key: 'length', label: 'Pole half-length', min: 0.3, max: 0.8, step: 0.05, default: 0.5, unit: 'm' },
      { key: 'mCart', label: 'Cart mass', min: 0.5, max: 2, step: 0.1, default: 1, unit: 'kg' },
      { key: 'friction', label: 'Cart friction', min: 0, max: 1, step: 0.05, default: 0.1, unit: '' },
    ],
    disturbances: { kick: 0.15, impulse: 10, load: 3 },
    fixedPid: { Kp: 74.6, tau_i: 1e9, tau_d: 0.247 },
    published: null,
  },
];

// ----- plants -----
class FirstOrderPlant {
  constructor(info, params) { this.info = info; this.params = params; this.reset(); }
  coeffs() {
    const p = this.params, dt = this.info.dt;
    let a, K;
    if (this.info.id === 'cs3') { const d = 0.77248 / 3.1; a = p.pole / 3.1; K = (-0.1727 + d) / 3.1 * p.K; }
    else { a = p.a; K = p.K; }
    this.A = Math.exp(a * dt); this.B = K * (Math.exp(a * dt) - 1) / a;
    const d = Math.round((p.delay ?? 0) / dt);
    while (this.pipe.length < d) this.pipe.unshift(0);
    while (this.pipe.length > d) this.pipe.shift();
  }
  reset() { this.y = 0; this.pipe = []; this.coeffs(); }
  step(u, load) { this.pipe.push(u + load); const ud = this.pipe.shift(); this.y = this.A * this.y + this.B * ud; }
  kick(a) { this.y += a; }
  get out() { return this.y; }
  get dead() { return Math.abs(this.y) > this.info.yLimit; }
  copyFrom(o) { this.y = o.y; this.pipe = o.pipe.slice(); }
}

class PendulumPlant {
  constructor(info, params) { this.info = info; this.params = params; this.reset(); }
  coeffs() {}
  reset() { this.x = 0; this.v = 0; this.th = 0.03; this.w = 0; }
  step(u, load) {
    const p = this.params, g = 9.81, M = p.mCart, m = p.mPole, l = p.length, h = this.info.dt / 4;
    for (let i = 0; i < 4; i++) {
      const s = Math.sin(this.th), c = Math.cos(this.th);
      const tmp = (u + load - p.friction * this.v + m * l * this.w * this.w * s) / (M + m);
      const al = (g * s - c * tmp) / (l * (4 / 3 - m * c * c / (M + m)));
      const acc = tmp - m * l * al * c / (M + m);
      this.v += h * acc; this.x += h * this.v; this.w += h * al; this.th += h * this.w;
    }
  }
  kick(a) { this.th += a; }
  get out() { return this.x; }
  get dead() { return Math.abs(this.th) > 0.8 || Math.abs(this.x) > this.info.yLimit; }
  copyFrom(o) { Object.assign(this, { x: o.x, v: o.v, th: o.th, w: o.w }); }
}

// ----- one controller + plant ("loop") -----
class Loop {
  constructor(info, params, controller, fixed) {
    this.info = info; this.controller = controller; this.fixed = fixed;
    this.plant = info.kind === 'pendulum' ? new PendulumPlant(info, params) : new FirstOrderPlant(info, params);
    this.reset();
  }
  reset() {
    this.plant.reset(); this.pid = new PID(this.info.dt, this.info.uLimit);
    this.k = 0; this.u = 0; this.ranAway = false; this.gains = this.pick(0);
  }
  pick(e) {
    const f = this.fixed; let Kp = f.Kp, ti = f.tau_i, td = f.tau_d;
    if (this.controller === 'rl') {      // MOCK schedule: stiffer when far off, gentler when close
      const s = Math.tanh((this.info.kind === 'pendulum' ? 8 : 4) * Math.abs(e));
      if (this.info.kind === 'pendulum') { Kp *= 1 + 0.4 * s; td *= 0.9 + 0.2 * s; }
      else { Kp *= 0.95 + 0.15 * s; ti *= 1.1 - 0.15 * s; td *= 1 + 0.2 * (1 - s); }
    }
    return { Kp, Ki: ti > 1e8 ? 0 : Kp / (ti + 0.01), Kd: Kp * td, tau_i: ti, tau_d: td };
  }
  step(r, noise, load) {
    if (this.ranAway) return false;
    const pl = this.plant;
    let decided = false;
    if (this.info.kind === 'pendulum') {
      const x = pl.x + noise, th = pl.th + noise * 0.2;
      if (this.k % 2 === 0) { this.gains = this.pick(th); decided = true; }
      const ex = clamp(x - r, -0.6, 0.6);
      this.u = clamp(8.48 * ex + 11.25 * pl.v + this.gains.Kp * th + this.gains.Kd * pl.w, -this.info.uLimit, this.info.uLimit);
      this.ySeen = x;
    } else {
      this.ySeen = pl.y + noise;
      if (this.k % 2 === 0) { this.gains = this.pick(r - this.ySeen); decided = true; }
      this.u = this.pid.control(r, this.ySeen, this.gains.Kp, this.gains.Ki, this.gains.Kd);
    }
    pl.step(this.u, load);
    this.k++;
    if (pl.dead) this.ranAway = true;
    return decided;
  }
}

// ----- live metrics of one loop -----
class Meter {
  constructor(info) { this.info = info; this.total = { iae: 0, ise: 0, effort: 0 }; this.start('start', 0, 0, 0, 0); }
  start(kind, t, r, rPrev, y) {
    const step = kind === 'setpoint' ? r - rPrev : 0;
    this.seg = { kind, start: t, elapsed: 0, step: Math.abs(step), dir: Math.sign(step) || 1, overshoot: kind === 'setpoint' ? 0 : null,
      peakDeviation: 0, riseTime: null, settling: 0, settled: true, iae: 0, ise: 0, y0: y };
  }
  add(t, r, y, du) {
    const s = this.seg, dt = this.info.dt, e = r - y;
    s.elapsed = t - s.start; s.iae += Math.abs(e) * dt; s.ise += e * e * dt;
    this.total.iae += Math.abs(e) * dt; this.total.ise += e * e * dt; this.total.effort += Math.abs(du);
    s.peakDeviation = Math.max(s.peakDeviation, Math.abs(e));
    if (s.kind === 'setpoint' && s.step > 0) {
      s.overshoot = Math.max(s.overshoot, 100 * Math.max(0, (y - r) * s.dir) / s.step);
      if (s.riseTime === null && (y - s.y0) * s.dir >= 0.9 * s.step) s.riseTime = s.elapsed;
    }
    const band = 0.02 * (s.step || this.info.testStep);
    s.settled = Math.abs(e) <= band;
    if (!s.settled) s.settling = s.elapsed;
  }
}

// ----- the Sim of API.md -----
class Sim {
  constructor(info, { controller = 'rl', compare = true, historySize = 6000, seed = 1 } = {}) {
    this.info = info; this.controller = controller; this.compare = compare;
    this.params = Object.fromEntries(info.params.map(p => [p.key, p.default]));
    this.fixedGains = { ...info.fixedPid };
    this.noise = 0; this.load = 0; this.setpoint = info.kind === 'pendulum' ? 0 : 0;
    this.N = historySize; this.seed = seed;
    this.cols = ['k', 't', 'r', 'y', 'ySeen', 'u', 'load', 'Kp', 'Ki', 'Kd', 'tau_i', 'tau_d', 'twinY', 'twinU', 'twinKp', 'twinKi', 'twinKd', 'x', 'theta', 'twinTheta'];
    this.reset();
  }
  _other() { return this.controller === 'rl' ? 'fixed' : 'rl'; }
  reset() {
    this.main = new Loop(this.info, this.params, this.controller, this.fixedGains);
    this.twin = this.compare ? new Loop(this.info, this.params, this._other(), this.fixedGains) : null;
    this.buf = Object.fromEntries(this.cols.map(c => [c, new Float64Array(this.N)]));
    this.len = 0; this.head = 0; this.k = 0; this.t = 0; this.last = null; this.events = [];
    this.impulseLeft = 0; this.impulseAmt = 0; this.rand = rng(this.seed); this._acc = 0;
    this.meterMain = new Meter(this.info); this.meterTwin = new Meter(this.info);
    this.rPrev = this.setpoint;
  }
  get ranAway() { return this.main.ranAway; }
  _event(type, value) { this.events.push({ k: this.k, t: this.t, type, value }); if (this.events.length > 200) this.events.shift(); }
  _segment(kind, rPrev) {
    this.meterMain.start(kind, this.t, this.setpoint, rPrev, this.main.plant.out);
    if (this.twin) this.meterTwin.start(kind, this.t, this.setpoint, rPrev, this.twin.plant.out);
  }
  setSetpoint(v) { if (v === this.setpoint) return; const p = this.setpoint; this.setpoint = v; this._event('setpoint', v); this._segment('setpoint', p); }
  kick(a) { this.main.plant.kick(a); this.twin?.plant.kick(a); this._event('kick', a); this._segment('disturbance', this.setpoint); }
  impulse(a, sec) { this.impulseAmt = a; this.impulseLeft = Math.max(1, Math.round((sec ?? (this.info.id === 'cs3' ? 5 : 0.5)) / this.info.dt)); this._event('impulse', a); this._segment('disturbance', this.setpoint); }
  setLoad(a) { this.load = a; this._event('load', a); this._segment('disturbance', this.setpoint); }
  disturb(type, amount) {
    if (typeof type === 'number') return this.kick(type);
    return ({ kick: () => this.kick(amount), impulse: () => this.impulse(amount), load: () => this.setLoad(amount) })[type]();
  }
  setNoise(s) { this.noise = s; this._event('noise', s); }
  setParam(key, v) { this.params[key] = v; this.main.plant.coeffs(); this.twin?.plant.coeffs(); this._event('param', v); }
  resetParams() { for (const p of this.info.params) this.params[p.key] = p.default; this.main.plant.coeffs(); this.twin?.plant.coeffs(); }
  setController(c) { this.controller = c; this.main.controller = c; if (this.twin) this.twin.controller = this._other(); this._event('controller', c); }
  setFixedGains(g) { Object.assign(this.fixedGains, g); }
  setCompare(on) {
    this.compare = on;
    if (on && !this.twin) { this.twin = new Loop(this.info, this.params, this._other(), this.fixedGains); this.twin.plant.copyFrom(this.main.plant); this.twin.k = this.main.k; }
    if (!on) this.twin = null;
  }
  step() {
    if (this.main.ranAway) return this.last;
    const n = this.noise > 0 ? this.noise * this.rand() : 0;
    let load = this.load; if (this.impulseLeft > 0) { load += this.impulseAmt; this.impulseLeft--; }
    const r = this.setpoint, uPrevM = this.main.u, uPrevT = this.twin?.u ?? 0;
    const decided = this.main.step(r, n, load);
    if (this.twin) this.twin.step(r, n, load);
    this.k++; this.t = this.k * this.info.dt;
    const m = this.main, tw = this.twin, g = m.gains;
    this.meterMain.add(this.t, r, m.plant.out, m.u - uPrevM);
    if (tw && !tw.ranAway) this.meterTwin.add(this.t, r, tw.plant.out, tw.u - uPrevT);
    const s = {
      k: this.k, t: this.t, r, y: m.plant.out, ySeen: m.ySeen, u: m.u, load,
      Kp: g.Kp, Ki: g.Ki, Kd: g.Kd, tau_i: g.tau_i, tau_d: g.tau_d, decided, controller: this.controller, ranAway: m.ranAway,
      twin: tw ? { y: tw.plant.out, u: tw.u, Kp: tw.gains.Kp, Ki: tw.gains.Ki, Kd: tw.gains.Kd, ranAway: tw.ranAway,
        state: this.info.kind === 'pendulum' ? { x: tw.plant.x, xDot: tw.plant.v, theta: tw.plant.th, thetaDot: tw.plant.w } : undefined } : null,
      state: this.info.kind === 'pendulum' ? { x: m.plant.x, xDot: m.plant.v, theta: m.plant.th, thetaDot: m.plant.w } : undefined,
      pipe: m.plant.pipe ? m.plant.pipe.slice() : undefined,
    };
    const b = this.buf, i = this.head, nan = NaN;
    b.k[i] = s.k; b.t[i] = s.t; b.r[i] = r; b.y[i] = s.y; b.ySeen[i] = s.ySeen; b.u[i] = s.u; b.load[i] = load;
    b.Kp[i] = g.Kp; b.Ki[i] = g.Ki; b.Kd[i] = g.Kd; b.tau_i[i] = g.tau_i; b.tau_d[i] = g.tau_d;
    b.twinY[i] = tw ? (tw.ranAway ? nan : s.twin.y) : nan; b.twinU[i] = tw ? s.twin.u : nan;
    b.twinKp[i] = tw ? s.twin.Kp : nan; b.twinKi[i] = tw ? s.twin.Ki : nan; b.twinKd[i] = tw ? s.twin.Kd : nan;
    b.x[i] = s.state ? s.state.x : nan; b.theta[i] = s.state ? s.state.theta : nan; b.twinTheta[i] = s.twin?.state ? s.twin.state.theta : nan;
    this.head = (i + 1) % this.N; this.len = Math.min(this.len + 1, this.N);
    this.last = s;
    return s;
  }
  stepN(n) { let s = this.last; for (let i = 0; i < n; i++) s = this.step(); return s; }
  advance(wall, speed = 1) {
    this._acc += wall * speed; const out = [];
    while (this._acc >= this.info.dt) { this._acc -= this.info.dt; if (this.main.ranAway) { this._acc = 0; break; } out.push(this.step()); }
    return out;
  }
  series(n = this.len) {
    n = Math.min(n, this.len); const out = {};
    for (const c of this.cols) {
      const src = this.buf[c], dst = new Float64Array(n);
      for (let j = 0; j < n; j++) dst[j] = src[(this.head - n + j + this.N) % this.N];
      out[c] = dst;
    }
    return out;
  }
  get metrics() {
    return { segment: this.meterMain.seg, total: this.meterMain.total, twin: this.twin ? { segment: this.meterTwin.seg, total: this.meterTwin.total, ranAway: this.twin.ranAway } : null };
  }
}

export async function createSim(id, opts = {}) {
  const info = PROCESSES.find(p => p.id === id);
  if (!info) throw new Error('unknown process ' + id);
  return new Sim(info, opts);
}
