// physics.js : what each process IS, in words and equations, and its live physical state.
// Used by the browser showcase (showcase/ui) and the live board page (showcase/live), so both
// pages describe the processes identically. The full derivations are in showcase/how/index.html.
//
//   PHYSICS[id]                 static description: what is controlled, by what, the equations
//   describe(id, params)        the equations with the current parameter values filled in
//   liveState(id, sim, cols)    rows [label, value, unit] for the live state panel
//   holdForce(params, phiDeg, v) pendulum: the cart force needed to hold a constant lean
import { byId } from './processes.js';

const G = 9.8;
const RAD = Math.PI / 180;
const f = (v, d = 3) => (Number.isFinite(v) ? (+v).toFixed(d) : '–');

export const PHYSICS = {
  cs1: {
    what: 'An unstable first-order process. Left alone, its output grows exponentially.',
    controlled: { sym: 'y', name: 'process output', unit: '', note: 'a normalised process variable (the picture shows it as the height of a levitated ball)' },
    input: { sym: 'u', name: 'control input', unit: '', note: 'the actuator command from the PID, limited to ±100' },
    continuous: 'dy/dt = a·y(t) + K·u(t)    ⇔    G(s) = Y(s)/U(s) = K / (s − a)',
  },
  cs2: {
    what: 'The same unstable process, but every command reaches it only after a dead time τ.',
    controlled: { sym: 'y', name: 'process output', unit: '', note: 'a normalised process variable' },
    input: { sym: 'u', name: 'control input', unit: '', note: 'the actuator command, limited to ±100, applied τ later' },
    continuous: 'dy/dt = a·y(t) + K·u(t − τ)    ⇔    G(s) = K·e^(−τs) / (s − a)',
  },
  cs3: {
    what: 'The original paper\'s process: slow and unstable, time in minutes.',
    controlled: { sym: 'y', name: 'process output', unit: '', note: 'a normalised process variable (the picture shows it as a reactor temperature)' },
    input: { sym: 'u', name: 'control input', unit: '', note: 'the actuator command, limited to ±100' },
    continuous: 'G(s) = (0.77248·s − 0.1727) / (3.1·s − 1);  simulated: its strictly proper part c / (s − a), as the authors did',
  },
  pendulum: {
    what: 'A pole balanced upright on a cart. Only the tilt is controlled: one PID drives the cart force.',
    controlled: { sym: 'φ', name: 'pole tilt from vertical', unit: '°', note: '+ = leaning right; the setpoint is a lean angle' },
    input: { sym: 'u', name: 'PID output', unit: 'N', note: 'the cart is pushed with F = −u (limited to ±10 N)' },
    continuous: '(M+m)·ẍ + m·l·φ̈·cos φ − m·l·φ̇²·sin φ = F − b·ẋ    ;    (4/3)·l·φ̈ + ẍ·cos φ − g·sin φ = 0',
  },
};

function firstOrder(id, p) {
  if (id === 'cs3') {
    const D = 0.77248 / 3.1;
    const a = (1 / 3.1) * (p.pole ?? 1);
    const c = ((-0.1727 + D) / 3.1) * (p.K ?? 1);
    return { a, K: c, dt: 1, d: 0, unit: 'min' };
  }
  return { a: p.a ?? 1, K: p.K ?? 1, dt: 0.1, d: id === 'cs2' ? Math.round((p.delay ?? 0.4) / 0.1) : 0, unit: 's' };
}

/** The process equations with the current parameter values filled in (plain text lines). */
export function describe(id, params = {}) {
  const info = byId[id];
  const p = { ...Object.fromEntries(info.params.map((q) => [q.key, q.default])), ...params };
  if (id === 'pendulum') {
    const { mCart: M, mPole: m, length: l, friction: b } = p;
    const den = l * (4 / 3 - m / (M + m));
    const pole = Math.sqrt(G / den);
    return {
      lines: [
        `ẍ = T − m·l·φ̈·cos φ/(M+m),   T = (F − b·ẋ + m·l·φ̇²·sin φ)/(M+m)`,
        `φ̈ = (g·sin φ − T·cos φ) / (l·(4/3 − m·cos²φ/(M+m)))`,
        `one RK4 step per sample, dt = 0.02 s, force F = −u held over the sample`,
      ],
      facts: [
        ['Cart mass M', f(M, 2), 'kg'], ['Pole mass m', f(m, 2), 'kg'], ['Pole half-length l', f(l, 2), 'm'],
        ['Cart friction b', f(b, 2), 'N·s/m'], ['Gravity g', '9.8', 'm/s²'],
        ['Unstable pole (linearised)', `±${f(pole, 2)}`, 'rad/s'],
        ['Time to fall ×e (no control)', f(1 / pole, 3), 's'],
      ],
    };
  }
  const { a, K, dt, d, unit } = firstOrder(id, p);
  const A = Math.exp(a * dt), B = (K * (A - 1)) / a;
  const facts = [
    ['Pole a', `+${f(a, 4)}`, `1/${unit}`], ['Gain K', f(K, id === 'cs3' ? 5 : 3), ''], ['Sample time dt', f(dt, dt < 1 ? 1 : 0), unit],
  ];
  if (id === 'cs2') facts.push(['Dead time τ', `${f(p.delay ?? 0.4, 1)} ${unit} = ${d} samples`, '']);
  facts.push(['Doubling time ln2/a', f(Math.LN2 / a, 2), unit], ['A = e^(a·dt)', f(A, 5), ''], ['B = K(A−1)/a', f(B, 5), '']);
  return {
    lines: [
      `exact zero-order-hold solution over one sample (u held constant):`,
      `y[k+1] = ${f(A, 5)}·y[k] + ${f(B, 5)}·(${d ? `u[k−${d}]` : 'u[k]'} + load)`,
    ],
    facts,
  };
}

/** Pendulum: the force on the cart needed to hold a constant lean phi (deg) at cart speed v. */
export function holdForce(params, phiDeg, v = 0) {
  const { mCart: M = 1, mPole: m = 0.1, friction: b = 0 } = params || {};
  return (M + m) * G * Math.tan(phiDeg * RAD) + b * v;
}

/** Rows [label, value, unit] describing the process right now (from the newest samples). */
export function liveState(id, sim, cols) {
  const s = sim.last;
  if (!s) return [];
  const info = sim.info;
  const n = cols?.t?.length ?? 0;
  const params = { ...Object.fromEntries(info.params.map((q) => [q.key, q.default])), ...(sim.params || {}) };
  const rows = [];
  if (id === 'pendulum') {
    const dt = info.dt;
    const back = Math.min(5, n - 1);
    const diff = (key) => (back > 0 ? (cols[key][n - 1] - cols[key][n - 1 - back]) / (back * dt) : NaN);
    const v = diff('x');
    const F = -s.u;
    const hold = holdForce(params, s.r, Math.abs(v));
    rows.push(
      ['Tilt φ (true)', f(s.y, 2), '°'], ['Tilt setpoint', f(s.r, 2), '°'], ['Tilt measured (with noise)', f(s.ySeen, 2), '°'],
      ['Tilt rate φ̇', f(diff('theta'), 1), '°/s'],
      ['Cart position x', f(cols.x[n - 1], 2), 'm'], ['Cart speed ẋ', f(v, 2), 'm/s'],
      ['Force on cart F = −u', f(F, 2), 'N'], ['Friction force b·ẋ', f(params.friction * v, 2), 'N'],
      ['Force needed to hold this lean', f(hold, 2), `N of ${info.uLimit} N`],
    );
  } else {
    rows.push(
      ['Setpoint r', f(s.r, 3), ''], ['Output y (true)', f(s.y, 3), ''], ['Output measured (with noise)', f(s.ySeen, 3), ''],
      ['Error e = r − y', f(s.r - s.y, 3), ''], ['Control input u', f(s.u, 2), `of ±${info.uLimit}`],
    );
    if (id === 'cs2') {
      const d = Math.round((params.delay ?? 0.4) / info.dt);
      rows.push(['Commands still in the dead time', String(d), `(${f(d * info.dt, 1)} ${info.timeUnit})`]);
    }
  }
  rows.push(['Gains in use Kp / Ki / Kd', `${f(s.Kp, 2)} / ${f(s.Ki, 2)} / ${f(s.Kd, 3)}`, '']);
  return rows;
}

/** Plain-words reason for a run-away, or '' if the process is fine. */
export function runAwayReason(id, sim, cols) {
  if (!sim.ranAway) return '';
  const info = sim.info;
  if (id === 'pendulum') {
    const params = { ...Object.fromEntries(info.params.map((q) => [q.key, q.default])), ...(sim.params || {}) };
    const n = cols?.t?.length ?? 0;
    const v = n > 5 ? Math.abs((cols.x[n - 1] - cols.x[n - 6]) / (5 * info.dt)) : 0;
    const hold = holdForce(params, sim.setpoint ?? 0, v);
    if (params.friction > 0 && Math.abs(sim.setpoint ?? 0) > 0.5 && Math.abs(hold) > 0.8 * info.uLimit) {
      return `The pole fell. To hold a lean the cart must keep accelerating, so its speed grows; with cart friction the force needed (${f(hold, 1)} N) became larger than the ${info.uLimit} N the controller may use. No controller can hold this; set the lean to 0 or the friction to 0, then restart.`;
    }
    return `The pole fell past ${info.yLimit}°. Restart the run.`;
  }
  return `The output left the safe range (|y| > ${info.yLimit}). Restart the run.`;
}
