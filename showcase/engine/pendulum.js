// pendulum.js : the inverted pendulum on a cart (case cs4, cases/cs4.py)
//
// Standard cart-pole (gymnasium CartPole-v1 numbers): cart M = 1.0 kg, pole m = 0.1 kg,
// half-length l = 0.5 m, g = 9.8. State (x, v, phi, w), phi in rad, + = pole leans right (+x).
//   temp  = (F - friction*v + m*l*w^2*sin phi) / (M + m)
//   alpha = (g*sin phi - cos phi*temp) / (l*(4/3 - m*cos^2 phi/(M + m)))
//   acc   = temp - m*l*alpha*cos phi/(M + m)
// One classic RK4 step per sample (dt = 0.02 s), force held over the sample.
// One PID on the tilt only. Output y = phi in DEGREES. Force on the cart F = -u + load
// (u > 0 pushes the cart left, so the PID is direct-acting; load is an extra force in N).
// The cart position is not controlled: it may drift (the page follows it with the camera).
const DEG = 180 / Math.PI;
const G = 9.8;

function deriv(s, F, p) {
  const [, v, phi, w] = s;
  const { mCart: M, mPole: m, length: l, friction } = p;
  const sin = Math.sin(phi);
  const cos = Math.cos(phi);
  const temp = (F - friction * v + m * l * w * w * sin) / (M + m);
  const alpha = (G * sin - cos * temp) / (l * (4 / 3 - (m * cos * cos) / (M + m)));
  const acc = temp - (m * l * alpha * cos) / (M + m);
  return [v, acc, w, alpha];
}

export class PendulumPlant {
  constructor(dt, params) {
    this.dt = dt;
    this.params = { ...params };
    this.reset();
  }

  reset() {
    this.s = [0, 0, 0, 0]; // x, v, phi, w: upright, at rest
  }

  output() {
    return this.s[2] * DEG;
  }

  step(u, load = 0) {
    const F = -u + load;
    const h = this.dt;
    const p = this.params;
    const s = this.s;
    const add = (a, b, k) => a.map((v, i) => v + k * b[i]);
    const k1 = deriv(s, F, p);
    const k2 = deriv(add(s, k1, h / 2), F, p);
    const k3 = deriv(add(s, k2, h / 2), F, p);
    const k4 = deriv(add(s, k3, h), F, p);
    this.s = s.map((v, i) => v + (h / 6) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]));
    return this.output();
  }

  /** A sudden push: the tilt jumps by `amount` degrees. */
  kick(amount) {
    this.s[2] += amount / DEG;
  }

  /** A tap on the pole: its tilt rate jumps by `amount` degrees per second. */
  tap(amount) {
    this.s[3] += amount / DEG;
  }

  setParams(params) {
    this.params = { ...this.params, ...params };
  }

  clone() {
    const p = new PendulumPlant(this.dt, this.params);
    p.s = this.s.slice();
    return p;
  }

  state() {
    const [x, xDot, theta, thetaDot] = this.s;
    return { x, xDot, theta, thetaDot, thetaDeg: theta * DEG };
  }
}

export function makePendulumPlant(info, params) {
  return new PendulumPlant(info.dt, params);
}
