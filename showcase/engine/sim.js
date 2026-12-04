// sim.js : one live simulation (Sim) and the four-process wrapper (Showcase). See API.md.
import { PID } from './pid.js';
import { makeAgent, makeFixed, checkModel } from './agent.js';
import { FirstOrderPlant, PLANT_COEFFS } from './plants.js';
import { Metrics } from './metrics.js';
import { PROCESSES, byId } from './processes.js';
import { makePendulumPlant } from './pendulum.js';

// ----- small helpers -----
function rng(seed) {
  // mulberry32 + Box-Muller: reproducible Gaussian noise
  let s = seed >>> 0;
  const uni = () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  return () => {
    const u1 = uni() || 1e-12;
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * uni());
  };
}

export function defaultParams(info) {
  return Object.fromEntries(info.params.map((p) => [p.key, p.default]));
}

export function makePlant(info, params) {
  if (info.kind === 'first-order') return new FirstOrderPlant(PLANT_COEFFS[info.id], params);
  if (info.kind === 'pendulum') return makePendulumPlant(info, params);
  throw new Error(`unknown process kind ${info.kind}`);
}

/** fetch and check showcase/models/<id>.json */
export async function loadModel(id, url) {
  const file = byId[id]?.caseId || id; // the pendulum's model is cs4.json
  const href = url || new URL(`../models/${file}.json`, import.meta.url);
  const res = await fetch(href);
  if (!res.ok) throw new Error(`model ${id}: HTTP ${res.status} for ${href}`);
  return checkModel(await res.json(), id);
}

const COLUMNS = ['k', 't', 'r', 'y', 'ySeen', 'u', 'load', 'Kp', 'Ki', 'Kd', 'tau_i', 'tau_d', 'b',
  'twinY', 'twinU', 'twinKp', 'twinKi', 'twinKd', 'x', 'theta'];

// ----- one controlled plant: the main run, or the comparison twin -----
class Lane {
  constructor(sim, controllerName) {
    this.sim = sim;
    this.plant = makePlant(sim.info, sim.params);
    this.pid = new PID(sim.info.dt, sim.info.uLimit);
    this.metrics = new Metrics(sim.info);
    this.setController(controllerName);
    this.ySeenPrev = 0;
    this.ranAway = false;
    this.g = null;
    this.last = null;
  }

  setController(name) {
    this.controllerName = name;
    this.decide = this.sim.controllers[name];
    this.untilDecision = 0; // decide on the next sample
  }

  /** One sample: decide (every actionRepeat samples), control, move the plant. */
  sample(k, r, noise, load) {
    const info = this.sim.info;
    const y = this.plant.output();
    const ySeen = y + noise;
    let decided = false;
    if (this.untilDecision === 0) {
      const g = this.decide([r, ySeen, this.ySeenPrev], this.plant);
      this.g = { ...g, Ki: g.Kp / (g.tau_i + 0.01), Kd: g.Kp * g.tau_d };
      decided = true;
    }
    this.untilDecision = (this.untilDecision + 1) % info.actionRepeat;
    const g = this.g;
    const u = this.pid.control(r, ySeen, g.Kp, g.Ki, g.Kd, g.b);
    this.metrics.add(k, r, y, u);
    this.last = { y, ySeen, u, decided, state: this.plant.state() };
    this.plant.step(u, load);
    this.ySeenPrev = ySeen;
    const yNext = this.plant.output();
    if (!Number.isFinite(yNext) || Math.abs(yNext) > info.yLimit) this.ranAway = true;
    return this.last;
  }

  clone(controllerName) {
    const l = Object.create(Lane.prototype);
    Object.assign(l, this, {
      plant: this.plant.clone(),
      pid: this.pid.clone(),
      metrics: this.metrics.clone(),
      g: this.g && { ...this.g },
    });
    l.setController(controllerName);
    return l;
  }
}

// ----- the simulation -----
export class Sim {
  constructor(id, model, opts = {}) {
    if (!byId[id]) throw new Error(`unknown process "${id}"`);
    // a copy, completed from the model file where the table leaves blanks (pendulum)
    this.info = { ...byId[id] };
    if (!this.info.fixedPid && model?.fixed_pid) this.info.fixedPid = { ...model.fixed_pid };
    if (!this.info.published && model?.expected) this.info.published = { ...model.expected };
    this.model = model;
    this.opts = { controller: 'rl', compare: true, historySize: 6000, seed: 1, ...opts };
    this.params = defaultParams(this.info);
    this.fixedGains = { ...(model?.fixed_pid || this.info.fixedPid || { Kp: 1, tau_i: 1, tau_d: 0 }) };
    this.controllers = {
      rl: model ? makeAgent(model) : null,
      fixed: makeFixed(this.fixedGains),
    };
    if (!this.controllers.rl) {
      this.controllers.rl = this.controllers.fixed; // no model: both run the fixed PID
      this.noModel = true;
    }
    this.cap = this.opts.historySize;
    this.cols = Object.fromEntries(COLUMNS.map((c) => [c, new Float64Array(this.cap)]));
    this.noise = 0;
    this.setpoint = 0;
    this.reset();
  }

  // ===== stepping =====
  step() {
    if (this.ranAway) return this.last;
    if (this.pendingSetpoint !== null && this.main.untilDecision === 1 % this.info.actionRepeat) {
      this.setSetpoint(this.pendingSetpoint, { immediate: true });
    }
    const { info } = this;
    const k = this.k;
    const t = k * info.dt;
    const noise = this.noise > 0 ? this.noise * this.gauss() : 0;
    const load = this.load + (this.impulseLeft > 0 ? this.impulseAmount : 0);
    if (this.impulseLeft > 0) this.impulseLeft -= 1;
    const r = this.setpoint;
    const m = this.main.sample(k, r, noise, load);
    let twin = null;
    if (this.twin) {
      if (!this.twin.ranAway) this.twin.sample(k, r, noise, load);
      const tl = this.twin.last;
      twin = tl && { y: tl.y, u: tl.u, Kp: this.twin.g.Kp, Ki: this.twin.g.Ki, Kd: this.twin.g.Kd, b: this.twin.g.b,
        ranAway: this.twin.ranAway, state: tl.state };
    }
    const g = this.main.g;
    const s = { k, t, r, y: m.y, ySeen: m.ySeen, u: m.u, load, Kp: g.Kp, Ki: g.Ki, Kd: g.Kd,
      tau_i: g.tau_i, tau_d: g.tau_d, b: g.b, decided: m.decided, controller: this.main.controllerName,
      ranAway: this.main.ranAway, twin, state: m.state };
    this.record(s);
    this.k = k + 1;
    this.ranAway = this.main.ranAway;
    this.last = s;
    return s;
  }

  stepN(n) {
    let s = this.last;
    for (let i = 0; i < n && !this.ranAway; i++) s = this.step();
    return s;
  }

  advance(wallSeconds, speed = 1) {
    this.acc += (wallSeconds * speed) / this.info.dt;
    let n = Math.floor(this.acc);
    this.acc -= n;
    n = Math.min(n, 5000); // e.g. after the tab slept
    const out = [];
    for (let i = 0; i < n && !this.ranAway; i++) out.push(this.step());
    return out;
  }

  // ===== interaction =====
  get t() {
    return this.k * this.info.dt;
  }

  lanes() {
    return this.twin ? [this.main, this.twin] : [this.main];
  }

  event(type, value) {
    this.events.push({ k: this.k, t: this.t, type, value });
    if (this.events.length > 500) this.events.shift();
  }

  /** New setpoint. The agent was trained with setpoint changes that land in the middle of its
   *  move (the second sample after a decision); a change landing on a decision sample can give a
   *  very different response (CS3: 152 % instead of 25 % overshoot). So by default the change waits
   *  for that phase: at most actionRepeat - 1 samples. {immediate: true} applies it now. */
  setSetpoint(v, { immediate = false } = {}) {
    if (!immediate && this.main.untilDecision !== 1 % this.info.actionRepeat) {
      this.pendingSetpoint = v;
      return;
    }
    this.pendingSetpoint = null;
    const step = v - this.setpoint;
    this.setpoint = v;
    for (const l of this.lanes()) l.metrics.begin('setpoint', this.k, this.t, v, step);
    this.event('setpoint', v);
  }

  disturbanceSegment() {
    for (const l of this.lanes()) l.metrics.begin('disturbance', this.k, this.t, this.setpoint, 0);
  }

  kick(amount = this.info.disturbances.kick) {
    for (const l of this.lanes()) l.plant.kick(amount);
    this.disturbanceSegment();
    this.event('kick', amount);
  }

  /** Pendulum only: a tap on the pole, its tilt rate jumps by `amount` deg/s. */
  tap(amount = this.info.disturbances.tap) {
    if (!this.main.plant.tap) throw new Error(`${this.info.id} has no tap (pendulum only)`);
    for (const l of this.lanes()) l.plant.tap(amount);
    this.disturbanceSegment();
    this.event('tap', amount);
  }

  impulse(amount = this.info.disturbances.impulse, seconds) {
    const sec = seconds ?? this.info.impulseSeconds ?? (this.info.dt >= 1 ? 5 : 0.5);
    this.impulseAmount = amount;
    this.impulseLeft = Math.max(1, Math.round(sec / this.info.dt));
    this.disturbanceSegment();
    this.event('impulse', amount);
  }

  setLoad(amount) {
    this.load = amount;
    this.disturbanceSegment();
    this.event('load', amount);
  }

  disturb(type, amount) {
    if (typeof type === 'number') return this.kick(type); // disturb(amount) = kick
    if (type === 'kick') return this.kick(amount);
    if (type === 'impulse') return this.impulse(amount);
    if (type === 'tap') return this.tap(amount);
    if (type === 'load') return this.setLoad(amount ?? this.info.disturbances.load);
    throw new Error(`unknown disturbance "${type}"`);
  }

  setNoise(std) {
    this.noise = Math.max(0, +std || 0);
    this.event('noise', this.noise);
  }

  setParam(key, value) {
    if (!(key in this.params)) throw new Error(`${this.info.id} has no parameter "${key}"`);
    this.params = { ...this.params, [key]: value };
    for (const l of this.lanes()) l.plant.setParams({ [key]: value });
    this.event('param', { key, value });
  }

  resetParams() {
    this.params = defaultParams(this.info);
    for (const l of this.lanes()) l.plant.setParams(this.params);
    this.event('param', { ...this.params });
  }

  get controller() {
    return this.main.controllerName;
  }

  other(name) {
    return name === 'rl' ? 'fixed' : 'rl';
  }

  setController(name) {
    if (!(name in this.controllers)) throw new Error(`controller must be 'rl' or 'fixed'`);
    this.main.setController(name);
    if (this.twin) this.twin.setController(this.other(name));
    this.event('controller', name);
  }

  setFixedGains(g) {
    this.fixedGains = { ...this.fixedGains, ...g };
    this.controllers.fixed = makeFixed(this.fixedGains);
    if (this.noModel) this.controllers.rl = this.controllers.fixed;
    for (const l of this.lanes()) l.setController(l.controllerName);
  }

  setCompare(on) {
    if (on && !this.twin) this.twin = this.main.clone(this.other(this.main.controllerName));
    if (!on) this.twin = null;
  }

  /** Back to rest at t = 0. Keeps params, noise, controller and the setpoint (so a reset with
   *  setpoint 1 replays the step test); pass {setpoint: 0} to start level. */
  reset(opts = {}) {
    if (this.pendingSetpoint != null) this.setpoint = this.pendingSetpoint;
    this.pendingSetpoint = null;
    if (opts.setpoint !== undefined) this.setpoint = opts.setpoint;
    this.k = 0;
    this.acc = 0;
    this.load = 0;
    this.impulseLeft = 0;
    this.impulseAmount = 0;
    this.ranAway = false;
    this.last = null;
    this.gauss = rng(this.opts.seed);
    this.events = [];
    this.head = 0;
    this.count = 0;
    const ctrl = this.main ? this.main.controllerName : this.opts.controller;
    const compare = this.main ? !!this.twin : this.opts.compare;
    this.main = new Lane(this, ctrl);
    this.twin = compare ? new Lane(this, this.other(ctrl)) : null;
    if (this.setpoint !== 0) {
      // replay the step test exactly (runStepTest): one sample at rest with setpoint 0, then the step
      const sp = this.setpoint;
      this.setpoint = 0;
      this.step();
      this.setSetpoint(sp, { immediate: true });
    }
  }

  // ===== reading =====
  get metrics() {
    const m = this.main.metrics;
    return {
      segment: m.snapshot(),
      total: { ...m.total },
      twin: this.twin ? { segment: this.twin.metrics.snapshot(), total: { ...this.twin.metrics.total },
        controller: this.twin.controllerName, ranAway: this.twin.ranAway } : null,
    };
  }

  record(s) {
    const i = this.head;
    const c = this.cols;
    const tw = s.twin;
    const st = s.state;
    const vals = { k: s.k, t: s.t, r: s.r, y: s.y, ySeen: s.ySeen, u: s.u, load: s.load, Kp: s.Kp,
      Ki: s.Ki, Kd: s.Kd, tau_i: s.tau_i, tau_d: s.tau_d, b: s.b, twinY: tw ? tw.y : NaN, twinU: tw ? tw.u : NaN,
      twinKp: tw ? tw.Kp : NaN, twinKi: tw ? tw.Ki : NaN, twinKd: tw ? tw.Kd : NaN,
      x: st ? st.x : NaN, theta: st ? st.thetaDeg : NaN };
    for (const key of COLUMNS) c[key][i] = vals[key];
    this.head = (i + 1) % this.cap;
    this.count = Math.min(this.count + 1, this.cap);
  }

  /** The last n samples as columns (Float64Array each), oldest first. */
  series(n = this.count) {
    n = Math.min(n, this.count);
    const start = (this.head - n + this.cap) % this.cap;
    const out = {};
    for (const key of COLUMNS) {
      const src = this.cols[key];
      const dst = new Float64Array(n);
      const first = Math.min(n, this.cap - start);
      dst.set(src.subarray(start, start + first), 0);
      if (first < n) dst.set(src.subarray(0, n - first), first);
      out[key] = dst;
    }
    return out;
  }
}

export async function createSim(id, opts = {}) {
  let model = opts.model;
  if (!model && opts.model !== null) model = await loadModel(id, opts.modelUrl);
  return new Sim(id, model ? checkModel(model, id) : null, opts);
}

// ----- all four processes -----
export class Showcase {
  constructor(sims, failed) {
    this.sims = sims;
    this.failed = failed;
    this.activeId = Object.keys(sims)[0];
    this.speed = 1;
    this.paused = false;
    this.runAll = false;
  }

  get active() {
    return this.sims[this.activeId];
  }

  switchTo(id) {
    if (!this.sims[id]) throw new Error(`no sim "${id}"${this.failed[id] ? `: ${this.failed[id].message}` : ''}`);
    this.activeId = id;
    return this.active;
  }

  tick(wallDt) {
    if (this.paused) return [];
    const dt = Math.min(wallDt, 0.25);
    const run = (s) => s.advance(dt, this.speed * s.info.defaultSpeed);
    if (this.runAll) {
      let out = [];
      for (const s of Object.values(this.sims)) {
        const o = run(s);
        if (s === this.active) out = o;
      }
      return out;
    }
    return run(this.active);
  }
}

export async function createShowcase(opts = {}) {
  const ids = opts.ids || PROCESSES.map((p) => p.id);
  const results = await Promise.allSettled(ids.map((id) => createSim(id, { ...opts, ...(opts.per?.[id] || {}) })));
  const sims = {};
  const failed = {};
  results.forEach((res, i) => {
    if (res.status === 'fulfilled') sims[ids[i]] = res.value;
    else failed[ids[i]] = res.reason;
  });
  return new Showcase(sims, failed);
}

/** The Python step test (0 -> 1 from rest, setpoint changes at sample 1) without a clock. */
export function runStepTest(id, { controller = 'rl', model = null, samples } = {}) {
  const sim = new Sim(id, model, { controller, compare: false, historySize: 4000 });
  sim.setpoint = 0;
  sim.step(); // the last warm-up sample (setpoint still 0)
  sim.setSetpoint(sim.info.testStep);
  sim.stepN(samples ?? 200);
  return { series: sim.series(), metrics: sim.metrics.segment, ranAway: sim.ranAway };
}
