// hardware.js : "live hardware" mode - the same API as createShowcase(), but the four processes and
// their trained agents run on the STM32 board, reached through stm32/multi/bridge/bridge.py.
//
//   const show = await connectHardware();             // ws://localhost:8765 by default
//   show.switchTo('cs2');  show.active.setSetpoint(1.5);  show.active.kick(0.3);
//   requestAnimationFrame loop: const fresh = show.tick(dt);  draw(show.active.series(600));
//
// Differences from the browser engine (everything else is the same, see API.md section 6):
//   - the board keeps the clock: step()/stepN()/advance() do nothing; tick() returns the samples
//     that arrived from the board since the last tick (of the active process);
//   - setters send a command and return a Promise (resolves with the sample index it took effect
//     at, rejects with the board's error); the page may ignore it;
//   - sim.metrics comes from the board (computed on the chip, same definitions as metrics.js);
//   - sim.board = what the chip reports: agent, step test ON THE CHIP, Python's numbers, network time.
import { PROCESSES, byId } from './processes.js';

const COLUMNS = ['k', 't', 'r', 'y', 'ySeen', 'u', 'load', 'Kp', 'Ki', 'Kd', 'tau_i', 'tau_d',
  'twinY', 'twinU', 'twinKp', 'twinKi', 'twinKd', 'x', 'theta', 'b', 'twinB'];

class HardwareSim {
  constructor(hw, proc, historySize) {
    this.hw = hw;
    this.hardware = true;
    this.id = proc.id;
    this.board = proc;                                   // from the chip: agent, stepTest, expected, policyUs
    this.info = { ...byId[proc.id] };
    if (!this.info.published && proc.expected) this.info.published = { ...proc.expected };
    this.cap = historySize;
    this.cols = Object.fromEntries(COLUMNS.map((c) => [c, new Float64Array(this.cap)]));
    this.head = 0;
    this.count = 0;
    this.last = null;
    this.pending = [];
    this.events = [];
    this.state = null;                                   // the board's status of this process
  }

  // ----- the board -> the page
  _add(s) {
    const tw = s.twin;
    const st = s.state;
    const vals = { ...s, twinY: tw ? tw.y : NaN, twinU: tw ? tw.u : NaN, twinKp: tw ? tw.Kp : NaN,
      twinKi: tw ? tw.Ki : NaN, twinKd: tw ? tw.Kd : NaN, twinB: tw ? tw.b : NaN, x: st ? st.x : NaN, theta: st ? st.thetaDeg : NaN };
    if (this.last && s.k < this.last.k) this._clear();   // the process was reset on the board
    for (const key of COLUMNS) this.cols[key][this.head] = vals[key] ?? NaN;
    this.head = (this.head + 1) % this.cap;
    this.count = Math.min(this.count + 1, this.cap);
    this.last = s;
    this.pending.push(s);
    if (this.pending.length > 5000) this.pending.splice(0, this.pending.length - 5000);
  }

  _clear() {
    this.head = 0;
    this.count = 0;
    this.last = null;
    this.events = [];
  }

  _status(st) {
    this.state = st;
    if (!this.info.fixedPid && st.fixedGains) this.info.fixedPid = { ...st.fixedGains };
  }

  // ----- reading (as Sim)
  get k() { return this.state ? this.state.k : 0; }
  get t() { return this.state ? this.state.t : 0; }
  get ranAway() { return !!this.state?.ranAway; }
  get controller() { return this.state?.controller ?? 'rl'; }
  get noise() { return this.state?.noise ?? 0; }
  get load() { return this.state?.load ?? 0; }
  get setpoint() { return this.state?.setpoint ?? 0; }
  get params() { return { ...(this.state?.params || {}) }; }
  get fixedGains() { return { ...(this.state?.fixedGains || this.info.fixedPid || {}) }; }
  get compare() { return !!this.state?.compare; }
  get metrics() {
    const m = this.state?.metrics;
    return m ? { segment: m.segment, total: m.total, twin: m.twin } : null;
  }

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

  // ----- the board keeps the clock
  step() { return this.last; }
  stepN() { return this.last; }
  advance() { return []; }

  // ----- interaction: a command to the board
  _cmd(cmd, extra = {}) { return this.hw.send({ cmd, proc: this.id, ...extra }); }
  setSetpoint(v) { if (this.state) this.state.setpoint = v; return this._cmd('setpoint', { value: v }); }
  kick(amount = this.info.disturbances.kick) { return this._cmd('kick', { value: amount }); }
  tap(amount = this.info.disturbances.tap) { return this._cmd('tap', { value: amount }); }
  impulse(amount = this.info.disturbances.impulse, seconds) { return this._cmd('impulse', { value: amount, seconds }); }
  setLoad(amount) { return this._cmd('load', { value: amount }); }
  disturb(type, amount) {
    if (typeof type === 'number') return this.kick(type);
    if (type === 'kick') return this.kick(amount);
    if (type === 'tap') return this.tap(amount);
    if (type === 'impulse') return this.impulse(amount);
    if (type === 'load') return this.setLoad(amount ?? this.info.disturbances.load);
    return Promise.reject(new Error(`unknown disturbance "${type}"`));
  }
  setNoise(std) { return this._cmd('noise', { value: Math.max(0, +std || 0) }); }
  setParam(key, value) { return this._cmd('param', { key, value }); }
  resetParams() { return this._cmd('resetParams'); }
  setController(name) { return this._cmd('controller', { value: name }); }
  setFixedGains(g) { return this._cmd('fixedGains', { ...this.fixedGains, ...g }); }
  setCompare(on) { return this._cmd('compare', { value: !!on }); }
  reset(opts = {}) {
    this._clear();
    return this._cmd('reset', opts.setpoint !== undefined ? { setpoint: opts.setpoint } : {});
  }
}

class HardwareShowcase {
  constructor(ws, hello, opts) {
    this.ws = ws;
    this.hardware = true;
    this.link = hello.link;                             // 'pyocd' | 'openocd' | 'cubeprog' | 'host' | 'renode'
    this.boardInfo = hello.board;
    this.sims = {};
    this.failed = {};
    for (const p of hello.processes) {
      if (byId[p.id]) this.sims[p.id] = new HardwareSim(this, p, opts.historySize);
    }
    for (const p of PROCESSES) if (!this.sims[p.id]) this.failed[p.id] = new Error(`${p.id} is not on the board`);
    this.status = null;
    this.connected = true;
    this.listeners = { status: [], error: [], close: [], event: [] };
    this.nextId = 1;
    this.waiting = new Map();
    this._activeId = Object.keys(this.sims)[0];
    for (const [id, list] of Object.entries(hello.history || {})) for (const s of list) this.sims[id]?._add(s);
    for (const s of Object.values(this.sims)) s.pending = [];
    for (const [id, list] of Object.entries(hello.events || {})) if (this.sims[id]) this.sims[id].events = list.slice();
    if (hello.status) this._status(hello.status);
    ws.onmessage = (e) => this._message(JSON.parse(e.data));
    ws.onclose = () => {
      this.connected = false;
      for (const [, w] of this.waiting) w.reject(new Error('bridge disconnected'));
      this.waiting.clear();
      this._emit('close');
    };
  }

  on(name, fn) { this.listeners[name].push(fn); return this; }
  _emit(name, arg) { for (const fn of this.listeners[name]) fn(arg); }

  _message(m) {
    if (m.type === 'tick') {
      for (const s of m.samples) this.sims[s.proc]?._add(s);
      this._status(m.status);
    } else if (m.type === 'ack') {
      const w = this.waiting.get(m.id);
      if (w) {
        this.waiting.delete(m.id);
        if (m.ok) w.resolve(m.k); else w.reject(new Error(m.error));
      }
    } else if (m.type === 'event') {             // setpoint change, disturbance, ... (plot markers)
      const sim = this.sims[m.proc];
      if (sim) sim.events.push({ k: m.k, t: m.k * sim.info.dt, type: m.kind, value: m.value });
      this._emit('event', m);
    } else if (m.type === 'error') {
      this._emit('error', new Error(m.message));
    }
  }

  _status(st) {
    if (!st) return;
    this.status = st;
    if (st.active && this.sims[st.active] && !this.switching) this._activeId = st.active;
    for (const [id, ps] of Object.entries(st.procs)) this.sims[id]?._status(ps);
    this._emit('status', st);
  }

  send(msg) {
    if (!this.connected) return Promise.reject(new Error('bridge disconnected'));
    const id = this.nextId++;
    return new Promise((resolve, reject) => {
      this.waiting.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, ...msg }));
    });
  }

  get activeId() { return this._activeId; }
  get active() { return this.sims[this._activeId]; }

  switchTo(id) {
    if (!this.sims[id]) throw new Error(`no sim "${id}"${this.failed[id] ? `: ${this.failed[id].message}` : ''}`);
    this._activeId = id;                                // instant on the page; the board follows
    this.switching = true;
    this.send({ cmd: 'switch', proc: id }).finally(() => { this.switching = false; });
    for (const s of Object.values(this.sims)) s.pending = [];
    return this.active;
  }

  get speed() { return this.status?.speed ?? 1; }
  set speed(v) { this.send({ cmd: 'speed', value: v }).catch(() => {}); }
  get paused() { return !!this.status?.paused; }
  set paused(v) { this.send({ cmd: 'pause', value: !!v }).catch(() => {}); }
  get runAll() { return !!this.status?.runAll; }
  set runAll(v) { this.send({ cmd: 'runAll', value: !!v }).catch(() => {}); }

  /** The samples of the active process that arrived since the last tick (the board keeps the time). */
  tick() {
    const sim = this.active;
    const out = sim.pending;
    sim.pending = [];
    for (const s of Object.values(this.sims)) if (s !== sim) s.pending = [];
    return out;
  }

  close() { this.ws.close(); }
}

/** Connect to the bridge (stm32/multi/bridge/bridge.py). Resolves once the board's processes are known. */
export function connectHardware({ url = 'ws://localhost:8765', historySize = 6000, timeout = 5000 } = {}) {
  return new Promise((resolve, reject) => {
    let ws;
    try { ws = new WebSocket(url); } catch (e) { reject(e); return; }
    const timer = setTimeout(() => { ws.close(); reject(new Error(`no bridge at ${url} (is bridge.py running?)`)); }, timeout);
    ws.onerror = () => { clearTimeout(timer); reject(new Error(`no bridge at ${url} (is bridge.py running?)`)); };
    ws.onmessage = (e) => {
      const m = JSON.parse(e.data);
      if (m.type !== 'hello') return;
      clearTimeout(timer);
      ws.onerror = null;
      resolve(new HardwareShowcase(ws, m, { historySize }));
    };
  });
}
