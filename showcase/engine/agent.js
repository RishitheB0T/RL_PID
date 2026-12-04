// agent.js : the trained network as a controller (port of core/tools.py:load_agent + core/versions.py)
//   observation -> input scaling (VecNormalize) -> 3 -> 64 -> 64 -> 3 network (tanh)
//   -> sliders in -1..+1 -> PID gains (Kp, tau_i, tau_d)
import { clip } from './pid.js';

const f32 = Math.fround;

/** Check a model JSON (showcase/models/README.md) and return it, or throw a clear error. */
export function checkModel(m, id = '?') {
  if (!m || typeof m !== 'object') throw new Error(`model ${id}: not a JSON object`);
  if (!String(m.format || '').startsWith('rlpid-model/')) throw new Error(`model ${id}: unknown format "${m.format}"`);
  for (const key of ['obs', 'layers', 'gain_map', 'pid']) {
    if (!(key in m)) throw new Error(`model ${id}: missing "${key}"`);
  }
  let width = m.obs.mean.length;
  for (const [i, L] of m.layers.entries()) {
    if (L.W[0].length !== width) throw new Error(`model ${id}: layer ${i} expects ${L.W[0].length} inputs, gets ${width}`);
    width = L.W.length;
  }
  return m;
}

/** Make a decide(obs) -> {Kp, tau_i, tau_d, b, action} function from a model JSON. */
export function makeAgent(model) {
  const { mean, var: variance, eps, clip: obsClip } = model.obs;
  const scale = variance.map((v) => Math.sqrt(v + eps));
  // Float32Array weights: the same numbers torch used
  const layers = model.layers.map((L) => ({
    W: L.W.map((row) => Float32Array.from(row)),
    b: Float32Array.from(L.b),
    tanh: L.act === 'tanh',
  }));
  const [aLo, aHi] = model.action_clip || [-1, 1];
  const toGains = gainMapper(model.gain_map);

  function forward(obs) {
    // VecNormalize: (obs - mean)/sqrt(var + eps), clipped; obs arrives as float32 (as in the env)
    let x = obs.map((o, i) => f32(clip((f32(o) - mean[i]) / scale[i], -obsClip, obsClip)));
    for (const L of layers) {
      const out = new Array(L.W.length);
      for (let j = 0; j < L.W.length; j++) {
        const row = L.W[j];
        let s = L.b[j];
        for (let i = 0; i < row.length; i++) s += row[i] * x[i];
        out[j] = f32(L.tanh ? Math.tanh(s) : s);
      }
      x = out;
    }
    return x.map((a) => clip(a, aLo, aHi)); // deterministic action, clipped to the action space
  }

  return function decide(obs) {
    const action = forward(obs);
    return { ...toGains(action), action };
  };
}

/** Sliders (-1..+1) -> gains, as core/versions.py:Version.to_gains. */
export function gainMapper(g) {
  if (g.type === 'anchor') {
    const [Kp0, ti0, td0] = g.anchor;
    // optional 4th slider: setpoint weight b, linear from low (a = -1) to high (a = +1)
    const bMap = g.b ? (a3) => g.b.low + ((a3 + 1) / 2) * (g.b.high - g.b.low) : () => 1;
    return (a) => ({
      Kp: Kp0 * Math.pow(g.kp_factor, a[0]),
      tau_i: ti0 * Math.pow(g.ti_factor, a[1]),
      tau_d: Math.max(0, td0 + a[2] * g.td_span),
      b: a.length > 3 ? bMap(a[3]) : 1,
    });
  }
  if (g.type === 'linear') {
    return (a) => {
      const v = g.low.map((lo, i) => lo + ((a[i] + 1) / 2) * (g.high[i] - lo));
      return { Kp: v[0], tau_i: v[1], tau_d: v[2], b: a.length > 3 ? (a[3] + 1) / 2 : 1 };
    };
  }
  throw new Error(`unknown gain_map type "${g.type}"`);
}

/** A fixed-gain controller with the same interface. */
export function makeFixed(gains) {
  const g = { Kp: gains.Kp, tau_i: gains.tau_i, tau_d: gains.tau_d, b: gains.b ?? 1 };
  return () => ({ ...g, action: null });
}
