// pid.js : the PID controller, a line-by-line port of core/pid.py
//   P = Kp*(b*r - y)   I = running sum of Ki*e*dt (kept inside ±limit)   D = -Kd*(y - y_prev)/dt
//   u = P + I + D, kept inside ±limit
const clip = (v, lo, hi) => (v < lo ? lo : v > hi ? hi : v);

export class PID {
  constructor(dt, limit) {
    this.dt = dt;
    this.limit = limit;
    this.reset();
  }

  reset() {
    this.integral = 0;
    this.yPrev = null; // no previous measurement yet
  }

  control(r, y, Kp, Ki, Kd, b = 1) {
    const e = r - y;
    const dy = this.yPrev === null ? 0 : y - this.yPrev;
    this.integral = clip(this.integral + Ki * e * this.dt, -this.limit, this.limit);
    const u = Kp * (b * r - y) + this.integral - (Kd * dy) / this.dt;
    this.yPrev = y;
    return clip(u, -this.limit, this.limit);
  }

  clone() {
    const p = new PID(this.dt, this.limit);
    p.integral = this.integral;
    p.yPrev = this.yPrev;
    return p;
  }
}

export { clip };
