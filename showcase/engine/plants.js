// plants.js : the processes, simulated exactly as in cases/cs1.py, cs2.py, cs3.py
//
// First-order plants:  y[k+1] = A*y[k] + B*(u[k-d] + load[k])
//   A = e^(a*dt), B = K*(e^(a*dt) - 1)/a, d = delay/dt samples.
//   The load disturbance acts at the process input, after the dead time.
//
// Every plant has the same small interface, used by sim.js:
//   reset(), output(), step(u, load), kick(amount), setParams(params), clone(), state()

export class FirstOrderPlant {
  /** coeffs(params) -> {A, B, d} */
  constructor(coeffs, params) {
    this.coeffs = coeffs;
    this.params = { ...params };
    Object.assign(this, coeffs(this.params));
    this.reset();
  }

  reset() {
    this.y = 0;
    this.pipe = new Array(this.d).fill(0); // control inputs still travelling through the delay
  }

  output() {
    return this.y;
  }

  step(u, load = 0) {
    this.pipe.push(u);
    const uDelayed = this.pipe.shift();
    this.y = this.A * this.y + this.B * (uDelayed + load);
    return this.y;
  }

  kick(amount) {
    this.y += amount;
  }

  /** Change parameters live; the output and the inputs already in the delay line are kept. */
  setParams(params) {
    this.params = { ...this.params, ...params };
    const { A, B, d } = this.coeffs(this.params);
    this.A = A;
    this.B = B;
    while (this.pipe.length < d) this.pipe.unshift(this.pipe.length ? this.pipe[0] : 0); // hold oldest longer
    while (this.pipe.length > d) this.pipe.shift(); // drop oldest
    this.d = d;
  }

  clone() {
    const p = Object.create(FirstOrderPlant.prototype);
    Object.assign(p, this, { params: { ...this.params }, pipe: this.pipe.slice() });
    return p;
  }

  state() {
    return undefined;
  }
}

// ----- the three case studies -----
const discretise = (a, K, dt) => {
  const e = Math.exp(a * dt);
  return { A: e, B: (K * (e - 1)) / a };
};

export const PLANT_COEFFS = {
  // CS1: K/(s - a), dt 0.1
  cs1: ({ a, K }) => ({ ...discretise(a, K, 0.1), d: 0 }),
  // CS2: K e^(-delay s)/(s - a), dt 0.1
  cs2: ({ a, K, delay }) => ({ ...discretise(a, K, 0.1), d: Math.round(delay / 0.1) }),
  // CS3: the strictly proper part of (0.77248 s - 0.1727)/(3.1 s - 1), dt 1; pole and K are factors
  cs3: ({ pole, K }) => {
    const NUM = [0.77248, -0.1727];
    const DEN = [3.1, -1.0];
    const direct = NUM[0] / DEN[0];
    const a = (-DEN[1] / DEN[0]) * pole;
    const c = ((NUM[1] - direct * DEN[1]) / DEN[0]) * K;
    return { ...discretise(a, c, 1.0), d: 0 };
  },
};
