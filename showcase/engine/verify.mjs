// verify.mjs : check the JS engine against the Python reference traces
//   node showcase/engine/verify.mjs            (from the project folder)
// The traces come from showcase/tools/export_models.py (showcase/models/ref/<case>.json).
import { readFileSync, existsSync } from 'node:fs';
import { Sim, runStepTest } from './sim.js';

const here = new URL('.', import.meta.url);
const read = (p) => JSON.parse(readFileSync(new URL(p, here), 'utf8'));
let failures = 0;
// Python parameter names (cases/cs4.py) -> engine names
const PARAM_NAMES = { pole_mass: 'mPole', pole_half_length: 'length', cart_mass: 'mCart' };

function compare(label, js, py, tol) {
  const n = Math.min(js.length, py.length);
  let worst = 0;
  for (let i = 0; i < n; i++) worst = Math.max(worst, Math.abs(js[i] - py[i]));
  const ok = worst <= tol && js.length >= py.length;
  if (!ok) failures++;
  console.log(`  ${ok ? 'ok  ' : 'FAIL'} ${label.padEnd(28)} max |JS − Python| = ${worst.toExponential(2)} over ${n} samples` +
    (js.length < py.length ? ` (JS stopped early: ${js.length} < ${py.length})` : ''));
}

function compareMetrics(label, m, ref) {
  const js = [m.overshoot, m.settling, m.ise, m.iae];
  const diff = Math.max(...js.map((v, i) => Math.abs(v - ref[i])));
  const ok = diff < 1e-3;
  if (!ok) failures++;
  console.log(`  ${ok ? 'ok  ' : 'FAIL'} ${label.padEnd(28)} JS ${js.map((v) => v.toFixed(4)).join(' / ')}  Python ${ref.map((v) => v.toFixed(4)).join(' / ')}`);
}

for (const [id, file] of [['cs1', 'cs1'], ['cs2', 'cs2'], ['cs3', 'cs3'], ['pendulum', 'cs4']]) {
  if (!existsSync(new URL(`../models/ref/${file}.json`, here))) {
    console.log(`${id}: no reference trace yet (models/ref/${file}.json), skipped`);
    continue;
  }
  const model = read(`../models/${file}.json`);
  const ref = read(`../models/ref/${file}.json`);
  console.log(`${id} (${ref.agent})`);

  // 1. the step test, RL agent and best fixed PID
  for (const [ctrl, key] of [['rl', 'step_rl'], ['fixed', 'step_fixed']]) {
    if (!ref[key]) continue;
    const { series, metrics } = runStepTest(id, { controller: ctrl, model });
    compare(`step test ${ctrl}: output y`, series.y, ref[key].y, 1e-5);
    compare(`step test ${ctrl}: control u`, series.u.slice(0, -1), ref[key].u.slice(0, -1), 1e-4);
    if (ctrl === 'rl') {
      const decisions = (col) => series[col].filter((_, i) => i % 2 === 0);
      compare('step test rl: Kp', decisions('Kp'), ref[key].gains.map((g) => g[0]), 1e-4);
      if (ref[key].gains[0].length > 3) compare('step test rl: b', decisions('b'), ref[key].gains.map((g) => g[3]), 1e-5);
    }
    compareMetrics(`step test ${ctrl}: metrics`, metrics, ref[key].metrics);
  }

  // 2. the scripted scenario: setpoint changes, kick, load, parameter change
  const sc = ref.scenario;
  const sim = new Sim(id, model, { controller: 'rl', compare: true });
  for (let k = 0; k < sc.n && !sim.ranAway; k++) {
    for (const [kind, value] of sc.events[k] || []) {
      if (kind === 'setpoint') sim.setSetpoint(value, { immediate: true });
      else if (kind === 'kick') sim.kick(value);
      else if (kind === 'load') sim.setLoad(value);
      else if (kind === 'tap') sim.tap(value);
      else if (kind === 'param') for (const [key, v] of Object.entries(value)) sim.setParam(PARAM_NAMES[key] || key, v);
    }
    sim.step();
  }
  const s = sim.series();
  compare('scenario: output y', s.y, sc.rl.y, 1e-5);
  compare('scenario: control u', s.u, sc.rl.u, 1e-4);
  compare('scenario: Kp', s.Kp, sc.rl.Kp, 1e-4);
  if (sc.rl.b) compare('scenario: b', s.b, sc.rl.b, 1e-5);
  if (sc.fixed) {
    compare('scenario fixed twin: y', s.twinY, sc.fixed.y, 1e-5);
    compare('scenario fixed twin: u', s.twinU, sc.fixed.u, 1e-4);
  }
}
console.log(failures ? `\n${failures} check(s) FAILED` : '\nall checks passed');
process.exit(failures ? 1 : 0);
