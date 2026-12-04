// engine_cli.mjs : the same text commands as hw_cli.c, run on the browser engine (showcase/engine)
//   node stm32/multi/host/engine_cli.mjs < commands.txt
import { readFileSync } from 'node:fs';
import { Sim, runStepTest } from '../../../showcase/engine/sim.js';
import { byId } from '../../../showcase/engine/processes.js';

const models = {};
const model = (id) => {
  const file = byId[id].caseId || id;
  if (!(id in models)) {
    try { models[id] = JSON.parse(readFileSync(new URL(`../../../showcase/models/${file}.json`, import.meta.url))); }
    catch { models[id] = null; }
  }
  return models[id];
};
const g = (v) => (v === null || v === undefined ? NaN : v);
const tok = readFileSync(0, 'utf8').split(/\s+/).filter(Boolean);
let i = 0;
let sim = null;
const out = [];
while (i < tok.length) {
  const cmd = tok[i++];
  if (cmd === 'sim') {
    const id = tok[i++]; const c = +tok[i++]; const cmp = +tok[i++]; const seed = +tok[i++];
    sim = new Sim(id, model(id), { controller: c ? 'fixed' : 'rl', compare: !!cmp, seed });
  } else if (cmd === 'step') {
    const n = +tok[i++];
    for (let j = 0; j < n && !sim.ranAway; j++) {
      const s = sim.step();
      const t = s.twin;
      out.push(['s', s.k, s.r, s.y, s.ySeen, s.u, s.load, s.Kp, s.tau_i, s.tau_d, s.decided ? 1 : 0,
        t ? t.y : NaN, t ? t.u : NaN, t ? t.Kp : NaN, s.state ? s.state.x : 0, s.state ? s.state.theta : 0,
        s.b ?? 1, t ? (t.b ?? 1) : NaN].join(' '));
    }
  } else if (cmd === 'setpoint') sim.setSetpoint(+tok[i++]);
  else if (cmd === 'setpointnow') sim.setSetpoint(+tok[i++], { immediate: true });
  else if (cmd === 'kick') sim.kick(+tok[i++]);
  else if (cmd === 'tap') sim.tap(+tok[i++]);
  else if (cmd === 'load') sim.setLoad(+tok[i++]);
  else if (cmd === 'noise') sim.setNoise(+tok[i++]);
  else if (cmd === 'impulse') { const a = +tok[i++]; const sec = +tok[i++]; sim.impulse(a, sec > 0 ? sec : undefined); }
  else if (cmd === 'param') { const k = tok[i++]; sim.setParam(k, +tok[i++]); }
  else if (cmd === 'controller') sim.setController(+tok[i++] ? 'fixed' : 'rl');
  else if (cmd === 'compare') sim.setCompare(!!+tok[i++]);
  else if (cmd === 'fixed') sim.setFixedGains({ Kp: +tok[i++], tau_i: +tok[i++], tau_d: +tok[i++] });
  else if (cmd === 'reset') sim.reset();
  else if (cmd === 'resetparams') sim.resetParams();
  else if (cmd === 'metrics') {
    const m = sim.metrics.segment; const tt = sim.metrics.total;
    const kind = { start: 0, setpoint: 1, disturbance: 2 }[m.kind];
    out.push(['m', kind, m.start, m.elapsed, m.step, g(m.overshoot), m.peakDeviation, g(m.riseTime), m.settling,
      m.settled ? 1 : 0, m.iae, m.ise, tt.iae, tt.ise, tt.effort].join(' '));
  } else if (cmd === 'steptest') {
    const id = tok[i++]; const c = +tok[i++];
    const r = runStepTest(id, { controller: c ? 'fixed' : 'rl', model: model(id) });
    out.push(['t', r.metrics.overshoot, r.metrics.settling, r.metrics.ise, r.metrics.iae, r.ranAway ? 1 : 0].join(' '));
  } else throw new Error(`unknown command ${cmd}`);
}
console.log(out.join('\n'));
