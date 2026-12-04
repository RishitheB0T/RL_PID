# Showcase engine API

A dependency-free ES module that simulates the four processes in the browser, with the trained
agent choosing PID gains live. No build step, no backend: `import` it from a static page.

```js
import { PROCESSES, createSim, createShowcase } from './engine/index.js';
```

**The pendulum** (Python case `cs4`, model file `models/cs4.json`): a cart-pole with one PID on
the pole tilt. Output `y` is the tilt in **degrees** (0 = upright, + = leaning right/+x), the
setpoint is a lean angle (0 = balance), `u` is the PID output in N and the force on the cart is
`−u + load`. The cart position is not controlled and can drift for metres: follow it with the
camera (`sample.state.x`) or wrap the track. Falls (run-away) at |tilt| > 45°. `kick` tilts the
pole by `amount` degrees; `impulse`/`load` are forces on the cart in N. `info.fixedPid` and
`info.published` are filled from the model file, so read them from `sim.info`, not `PROCESSES`.

Everything below is plain JavaScript (ES2020). Numbers are SI units of the case study:
CS1/CS2 in seconds, CS3 in samples (the authors' time unit, `timeUnit: 'min'`), pendulum in seconds.

---

## 1. The process list: `PROCESSES`

An array (fixed order: cs1, cs2, cs3, pendulum) of plain objects:

```js
{
  id: 'cs1',                          // 'cs1' | 'cs2' | 'cs3' | 'pendulum'
  name: 'Easy: unstable first order',
  tf: 'G(s) = 1 / (s − 1)',           // display string (Unicode, no LaTeX)
  kind: 'first-order',                // 'first-order' | 'pendulum'
  dt: 0.1,                            // sample time
  timeUnit: 's',                      // 's' | 'min'
  actionRepeat: 2,                    // the agent picks new gains every actionRepeat samples
  uLimit: 100, yLimit: 100,           // actuator limit, run-away limit on |y|
  outputLabel: 'Output y', controlLabel: 'Control u',
  setpointRange: [0, 2],              // what the agent was trained on (slider range)
  testStep: 1,                        // size of the standard step test (scale for disturbances)
  defaultSpeed: 1,                    // suggested sim-seconds per wall-second (CS3: 10)
  params: [                           // plant parameters the UI can tweak
    { key: 'a', label: 'Unstable pole a', min: 0.5, max: 1.5, step: 0.05, default: 1, unit: '1/s' },
    { key: 'K', label: 'Process gain K',  min: 0.5, max: 1.5, step: 0.05, default: 1, unit: '' },
  ],
  disturbances: { kick: 0.3, impulse: 5, load: 2 },   // sensible default amounts per type
  fixedPid: { Kp: 10.5, tau_i: 1.15, tau_d: 0 },      // the best fixed PID (the comparison controller)
  published: { overshoot: 15.1, settling: 0.9, ise: 0.106, iae: 0.164 }, // Python step test of this agent
}
```

Plant parameters per process:

| id | keys |
|---|---|
| cs1 | `a` (pole), `K` (gain) |
| cs2 | `a`, `K`, `delay` (dead time, seconds, rounded to whole samples) |
| cs3 | `pole` (× the authors' pole), `K` (× the authors' gain) |
| pendulum | `mPole` (kg), `length` (half-length, m), `mCart` (kg), `friction` (N·s/m, default 0) |

---

## 2. One simulation: `createSim(id, options)` → `Promise<Sim>`

```js
const sim = await createSim('cs1', {
  controller: 'rl',      // 'rl' (trained agent) | 'fixed' (best fixed PID). Default 'rl'.
  compare: true,         // also run a "twin" with the other controller in lock-step: same
                         // setpoints, disturbances, noise and parameters. Default true.
  modelUrl: undefined,   // default: new URL('../models/<id>.json', import.meta.url)
  model: undefined,      // or pass an already-loaded model object (skips fetch)
  historySize: 6000,     // samples kept in the ring buffer
  seed: 1,               // noise random seed (noise is reproducible)
});
```

The engine has **no clock of its own**. The page calls `sim.step()` (or `sim.advance()`) from
`requestAnimationFrame`. A sim that is not stepped simply keeps its state, so switching between
processes is instant and nothing is lost.

### Stepping

| call | does |
|---|---|
| `sim.step()` | advance one sample; returns the new `Sample` (below) |
| `sim.stepN(n)` | advance n samples; returns the last `Sample` |
| `sim.advance(wallSeconds, speed = 1)` | advance `wallSeconds × speed` of sim time, keeping the fractional remainder for next call; returns the samples produced (array, may be empty) |

After a run-away (`|y| > yLimit`, or the pendulum falls) the sim stops advancing and
`sim.ranAway` is `true` until `reset()`. The twin stops on its own run-away independently.

### `Sample` (what `step()` returns, and what each history slot holds)

```js
{
  k: 123, t: 12.3,             // sample index and time since reset
  r: 1.0,                      // setpoint
  y: 1.02, ySeen: 1.03,        // true output, measured output (with noise)
  u: 4.1,                      // control input sent to the plant (after the limit)
  load: 0,                     // load disturbance acting this sample (sustained + impulse)
  Kp: 10.5, Ki: 9.06, Kd: 0,   // gains in use (Ki = Kp/(tau_i+0.01), Kd = Kp*tau_d)
  tau_i: 1.15, tau_d: 0,
  b: 1,                        // setpoint weight in the P term, P = Kp*(b*r − y); 1 unless the agent sets it
  decided: true,               // true on samples where the agent picked new gains
  controller: 'rl',            // which controller drove the main sim
  ranAway: false,
  twin: { y, u, Kp, Ki, Kd, ranAway } | null,   // the comparison controller (if compare)
  state: { x, xDot, theta, thetaDot, thetaDeg } | undefined // pendulum only (x m, theta rad), for the drawing
}
```

### Interaction

| call | effect |
|---|---|
| `sim.setSetpoint(v, {immediate}?)` | new setpoint. By default it waits (at most `actionRepeat − 1` samples) until the phase of the agent's decision cycle it was trained with: the change lands on the second sample of a move, exactly as in the Python step test, so a live step from rest reproduces the published numbers. Until then `sim.pendingSetpoint` holds it. `{immediate: true}` applies it on the next sample whatever the phase. Starts a new metrics segment. |
| `sim.kick(amount)` | sudden bump on the output (y += amount; pendulum: angle += amount rad) |
| `sim.tap(amount)` | pendulum only: a tap on the pole, tilt rate += amount deg/s (default 30) |
| `sim.impulse(amount, seconds?)` | short load pulse at the plant input (default 0.5 s; CS3 5 samples) |
| `sim.setLoad(amount)` | sustained load disturbance at the plant input until set back to 0 |
| `sim.disturb(type, amount)` | same as the three above: `type` = `'kick'` \| `'tap'` \| `'impulse'` \| `'load'` |
| `sim.setNoise(std)` | measurement noise (std dev) on what the PID and agent see; 0 = off |
| `sim.setParam(key, value)` | change a plant parameter live (state is kept) |
| `sim.resetParams()` | all plant parameters back to default |
| `sim.setController('rl' \| 'fixed')` | swap the controller live (the twin takes the other one) |
| `sim.setFixedGains({Kp, tau_i, tau_d})` | change the fixed PID used by `'fixed'` |
| `sim.setCompare(bool)` | twin on/off (turning on starts it from the main sim's current state) |
| `sim.reset()` | back to rest at t = 0, history and metrics cleared. Keeps params, noise, controller and setpoint; with a non-zero setpoint it replays the step test (one sample at rest, then the step at t = dt). |

Disturbances (`kick`, `impulse`, `load`) and setpoint changes are logged as events.

### Reading state

| property / call | returns |
|---|---|
| `sim.info` | the `PROCESSES` entry for this sim |
| `sim.last` | the last `Sample` (null before the first step) |
| `sim.k`, `sim.t`, `sim.ranAway`, `sim.controller`, `sim.noise`, `sim.load`, `sim.setpoint` | current values |
| `sim.params` | current plant parameters `{key: value}` |
| `sim.events` | `[{k, t, type, value}]`, type = `'setpoint'` \| `'kick'` \| `'tap'` \| `'impulse'` \| `'load'` \| `'param'` \| `'noise'` \| `'controller'` (for plot markers) |
| `sim.series(n?)` | last n samples (default all kept) as columns, oldest first: `{k, t, r, y, ySeen, u, load, Kp, Ki, Kd, tau_i, tau_d, b, twinY, twinU, twinKp, twinKi, twinKd}`, each a `Float64Array` (twin columns are `NaN` when compare is off; pendulum adds `x, theta`) |
| `sim.metrics` | see below |

### Metrics: `sim.metrics`

```js
{
  segment: {                 // since the last setpoint change or disturbance
    kind: 'setpoint' | 'disturbance' | 'start',
    start: 12.0,             // time the segment started
    elapsed: 3.4,
    step: 1.0,               // size of the setpoint change (0 for a disturbance)
    overshoot: 15.1,         // % of the step (setpoint segments; null otherwise)
    peakDeviation: 0.31,     // largest |r − y| after the start (disturbance segments)
    riseTime: 0.3,           // 10 → 90 % of the step (null until reached)
    settling: 0.9,           // time from the segment start to the last moment outside the
                             // 2 % band (band = 2 % of the step, or of testStep for disturbances)
    settled: true,           // inside the band right now
    iae: 0.164, ise: 0.106,  // integral of |e| and e² over the segment
  },
  total: { iae, ise, effort },   // since reset; effort = Σ|Δu|
  twin: { segment: {...}, total: {...} } | null,
}
```

For a 0 → 1 step from rest, `segment` reproduces the Python step-test numbers
(`overshoot`, `settling`, `ise`, `iae`) of `core/tools.py:score`.

---

## 3. All four at once: `createShowcase(options)` → `Promise<Showcase>`

Convenience wrapper that loads all four sims up front so switching is instant.

```js
const show = await createShowcase({ compare: true });   // same options as createSim, for all
show.sims            // { cs1: Sim, cs2: Sim, cs3: Sim, pendulum: Sim }
show.active          // the active Sim;  show.activeId -> 'cs1'
show.switchTo('cs2') // instant; the others keep their state (frozen)
show.speed = 2;      // sim-seconds per wall-second multiplier (on top of info.defaultSpeed)
show.paused = true;
show.tick(wallDt)    // call from requestAnimationFrame with seconds since last frame;
                     // advances the active sim (or all, if show.runAll = true); returns new samples
show.failed          // { pendulum: Error } for any model that failed to load; others still work
```

---

## 4. Offline helpers

| call | does |
|---|---|
| `loadModel(id, url?)` | fetch and check a model JSON (`showcase/models/<id>.json`) |
| `runStepTest(id, {controller, model})` | the Python step test (0 → 1 from rest) without a clock: `{series, metrics}`; used by the verification script and handy for a "paper results" panel |

---

## 5. Files

```
showcase/engine/index.js        public entry (everything above)
showcase/engine/sim.js          Sim, Showcase
showcase/engine/pid.js          PID (port of core/pid.py)
showcase/engine/agent.js        network forward pass + gain mapping (port of core/versions.py)
showcase/engine/plants.js       the four plants
showcase/engine/metrics.js      segment metrics
showcase/engine/verify.mjs      node script: compares against Python reference traces
showcase/models/<id>.json       trained agents (format: showcase/models/README.md)
showcase/models/ref/<id>.json   Python reference traces used by verify.mjs
```

---

## 6. Live hardware: `connectHardware(options)` → `Promise<Showcase-like>`

The same four processes and agents running on the STM32 board (`stm32/multi`), reached through
`stm32/multi/bridge/bridge.py`. The returned object has the `Showcase` API (`sims`, `active`,
`activeId`, `switchTo`, `speed`, `paused`, `runAll`, `tick`, `failed`) and each sim the `Sim` API,
so a page can offer "simulated in the browser" and "live on the STM32" with one code path:

```js
import { createShowcase, connectHardware } from './engine/index.js';
const show = live ? await connectHardware({ url: 'ws://localhost:8765' }) : await createShowcase();
```

Differences: the board keeps the clock (`step`, `stepN`, `advance` do nothing; `tick()` returns the
samples that arrived since the last call); setters return a Promise (the sample index the change
took effect at); `sim.metrics` is computed on the chip; `sim.board` holds what the chip reports
(`agent`, `stepTest.rl/fixed` run on the chip at start-up, `expected` from Python, `policyUs`);
`show.status` has the board's CPU load and timing; `show.on('status'|'error'|'close'|'event', fn)`.
Example page: `showcase/index.html?board` (`showcase/ui/app.js` in board mode; `showcase/live/` redirects there).
