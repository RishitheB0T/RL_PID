// metrics.js : live performance numbers, per "segment" (since the last setpoint change or
// disturbance). For a 0 -> 1 step from rest they equal core/tools.py:score.
export class Metrics {
  constructor(info) {
    this.info = info;
    this.total = { iae: 0, ise: 0, effort: 0 };
    this.uPrev = null;
    this.begin('start', 0, 0, 0, 0);
  }

  /** Start a new segment at sample k. step = setpoint change (0 for a disturbance). */
  begin(kind, k, t, r, step) {
    const band = 0.02 * (step !== 0 ? Math.abs(step) : this.info.testStep);
    this.s = { kind, k0: k, t0: t, r, step, band, dir: Math.sign(step) || 1, peak: null, maxDev: 0,
      lastOutside: -1, iae: 0, ise: 0, rise10: null, rise90: null, n: 0, inside: true, y0: r - step };
  }

  /** Add one sample (error measured on the true output). */
  add(k, r, y, u) {
    const dt = this.info.dt;
    const s = this.s;
    const e = r - y;
    s.iae += Math.abs(e) * dt;
    s.ise += e * e * dt;
    s.n += 1;
    this.total.iae += Math.abs(e) * dt;
    this.total.ise += e * e * dt;
    if (this.uPrev !== null && Number.isFinite(u)) this.total.effort += Math.abs(u - this.uPrev);
    if (Number.isFinite(u)) this.uPrev = u;
    s.inside = Math.abs(e) <= s.band;
    if (!s.inside) s.lastOutside = k;
    s.maxDev = Math.max(s.maxDev, Math.abs(e));
    s.peak = s.peak === null ? y : s.dir > 0 ? Math.max(s.peak, y) : Math.min(s.peak, y);
    if (s.kind === 'setpoint' && s.step !== 0) {
      const frac = (y - s.y0) / s.step;
      if (s.rise10 === null && frac >= 0.1) s.rise10 = k;
      if (s.rise90 === null && frac >= 0.9) s.rise90 = k;
    }
  }

  snapshot() {
    const s = this.s;
    const dt = this.info.dt;
    const isStep = s.kind === 'setpoint' && s.step !== 0;
    return {
      kind: s.kind,
      start: s.t0,
      elapsed: s.n * dt,
      step: s.step,
      overshoot: isStep ? Math.max(0, ((s.peak - s.r) / s.step) * 100) : null,
      peakDeviation: s.maxDev,
      riseTime: isStep && s.rise10 !== null && s.rise90 !== null ? (s.rise90 - s.rise10) * dt : null,
      settling: s.lastOutside < 0 ? 0 : (s.lastOutside + 1 - s.k0) * dt,
      settled: s.inside,
      iae: s.iae,
      ise: s.ise,
    };
  }

  clone() {
    const m = Object.create(Metrics.prototype);
    m.info = this.info;
    m.total = { ...this.total };
    m.uPrev = this.uPrev;
    m.s = { ...this.s };
    return m;
  }
}
