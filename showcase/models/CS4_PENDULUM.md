# CS4: inverted pendulum on a cart (showcase model notes)

`cs4.json` uses the same `rlpid-model/1` format as CS1-3 (see `README.md`), plus two blocks:
`plant` (the cart-pole equations, parameters, integration, disturbances, fail condition) and
`controller` (one PID on the tilt). Written by `showcase/tools/export_pendulum.py`; the process is
`cases/cs4.py`.

## The process in one paragraph
A 1 m pole (0.1 kg) is hinged on a 1 kg cart (gymnasium CartPole-v1 numbers, no friction). State
`(x, v, phi, w)`: cart position (m, + right), cart speed, tilt (rad, + = leaning right), tilt rate.
One RK4 step per sample, dt = 0.02 s, force held constant over the sample:

```
total = M + m
temp  = (F + m*l*w^2*sin(phi)) / total
alpha = (g*sin(phi) - cos(phi)*temp) / (l*(4/3 - m*cos(phi)^2/total))
acc   = temp - m*l*alpha*cos(phi)/total
d/dt (x, v, phi, w) = (v, acc, w, alpha)          g = 9.8, M = 1.0, m = 0.1, l = 0.5 (half-length)
```

## Controller
- Output y = tilt in **degrees**; the agent sees `[r, y, y_prev]` in degrees.
- One PID on the tilt (the same PID as CS1-3: derivative on the measurement, integral and output
  clipped to +-10). Force on the cart **F = -u + load** (u > 0 pushes the cart left, which tips the pole right).
- New gains every 2 samples (0.04 s), anchor gain map around Kp 8.0 N/deg, tau_i 0.1 s, tau_d 0.08 s.
- Start: all zero (upright, at rest). Fail: |tilt| > 45 degrees.
- No cart-position loop: the cart drifts (about 12 m in the scenario), so follow it with the camera.
- Setpoint = wanted tilt: 0 = balance upright. Holding a lean keeps the cart accelerating (like a Segway).

## Disturbances (as in the reference scenario)
`kick`: phi += value deg; `tap`: w += value deg/s; `load`: constant force on the cart (N, + right);
`param`: change cart_mass / pole_mass / pole_half_length / gravity.

## Reference traces: `ref/cs4.json`
`step_rl`, `step_fixed`: `{r, y, u, gains, metrics, state}`, index 0 = the last warm-up sample (201
samples). `scenario`: `events` (act before sample k), `rl` and `fixed`, each with per-sample
`r, y, u, Kp, Ki, Kd, state, obs`.
