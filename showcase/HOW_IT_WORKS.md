# How the showcase works (viva guide)

This page explains every choice in the browser showcase (`showcase/`) in plain words, so that each
one can be defended in front of a panel. Short version:

> The browser runs **the same maths as the Python project**, with **the same trained networks**,
> and a script proves the numbers match Python to about one part in a million. The pictures only
> *draw* the output; they never change it.

---

## 1. The three parts

| Part | Folder | What it does |
|---|---|---|
| Engine | `showcase/engine/` | Simulates the four processes, runs the PID and the trained agent, scores the response. Plain JavaScript, no libraries. |
| Models | `showcase/models/` | The trained agents, exported from the Python `.zip` files to JSON (weights, input scaling, gain mapping). |
| Dashboard | `showcase/index.html`, `showcase/ui/` | Draws the animation, the plots and the scoreboard, and turns button clicks into engine calls. |

**Why a web page?** It runs on any laptop with a browser: no Python environment, no install, no
internet needed after loading. That makes it safe for a viva or an expo stand.

**Why no libraries?** Every line can be read and explained. The plots and animations are drawn
directly on an HTML `<canvas>`.

---

## 2. How a process is simulated

Each process is simulated **one sample at a time**, exactly like `core/env.py`. In a sample:

1. The sensor reads the output (plus noise, if the noise slider is on).
2. Every 2nd sample, the agent picks new PID gains.
3. The PID computes the control input `u`.
4. The process moves forward one sample with that `u`.

### CS1, CS2, CS3: unstable first-order processes

All three have the form `G(s) = K e^(-θs) / (s − a)` with `a > 0`. A positive pole means the
output grows like `e^(at)` when nothing holds it: that is what "unstable" means.

They are simulated with the **exact discrete-time solution** for a control input that is held
constant over the sample. This is called a zero-order hold. It is the same formula as
`cases/cs1.py`:

```
y[k+1] = A·y[k] + B·u[k − d]      A = e^(a·dt),   B = K·(e^(a·dt) − 1)/a,   d = θ/dt
```

**Why exact and not a numerical method like Euler?** For a first-order process the exact answer
is one line of maths, so it has zero integration error. It is also what Python does, so both give
the same numbers.

| | dt | Pole a | Gain K | Dead time θ | Where it comes from |
|---|---|---|---|---|---|
| CS1 | 0.1 s | 1 | 1 | 0 | the paper's case study 1 |
| CS2 | 0.1 s | 1 | 1 | 0.4 s (d = 4 samples) | a standard benchmark for unstable processes with dead time |
| CS3 | 1 min | 1/3.1 | 0.0247 | 0 | the authors' case study 3 |

- **CS2's dead time** is a queue of the last 4 control inputs. Each input waits 4 samples before
  it reaches the process. In Java terms, it is a `Queue<Double>`. The animation draws this queue
  as pulses travelling down the cable.
- **CS3** uses only the strictly proper part of the authors' transfer function. The authors'
  own simulation code leaves out the direct term `D`, so this is the process their published
  results were actually obtained on. Replaying their recorded gains through our model reproduces
  their saved trajectory (see `REPORT.md`).

### The inverted pendulum (CS4)

A pole hinged on a cart. These are the standard cart-pole equations of motion, the same ones as
gymnasium's CartPole-v1: cart 1 kg, pole 0.1 kg, half-length 0.5 m, g = 9.8 m/s².

```
temp  = (F − friction·v + m·l·w²·sinφ) / (M + m)
alpha = (g·sinφ − cosφ·temp) / (l·(4/3 − m·cos²φ/(M + m)))
acc   = temp − m·l·alpha·cosφ / (M + m)
```

Here `φ` is the tilt, `w` the tilt rate and `v` the cart speed.

- **Integration method: RK4** (4th-order Runge–Kutta), one step per 0.02 s sample, with the
  force held over the sample. This process is nonlinear (it has `sin φ` and `cos φ`), so there is
  no exact one-line solution. RK4 is the standard accurate method for this, and Python
  (`cases/cs4.py`) uses the same one, so the numbers agree.
- **What is controlled:** the tilt `φ`, in degrees. One PID on the tilt sets the cart force,
  `F = −u`. The minus sign is there because, to make the pole lean further right, the cart has to
  move left underneath it.
- **The cart is not position-controlled.** That keeps it a single PID loop, the same structure
  as the other three processes. The cart therefore rolls away over time, so the animation's
  camera follows the cart and the ruler scrolls.
- **The setpoint is a lean angle.** 0° means balance upright. Holding a lean makes the cart keep
  accelerating, like a Segway.

### What is controlled, and by what

| Process | Controlled variable y | Manipulated variable u | Limit | Sample time | Agent decides every |
|---|---|---|---|---|---|
| CS1 | normalised output y | actuator command | ±100 | 0.1 s | 0.2 s |
| CS2 | normalised output y | actuator command, reaches the process 0.4 s later | ±100 | 0.1 s | 0.2 s |
| CS3 | normalised output y | actuator command | ±100 | 1 min | 2 min |
| Pendulum | pole tilt φ (degrees, + = right) | PID output u in N; cart force F = −u | ±10 N | 0.02 s | 0.04 s |

Both pages (the live board page is the showcase page with the board as its data source) show this
in a **Physics** window (button or key P, so the main view stays clean), with the equations filled in with the current
parameter values and the live state (for the pendulum: tilt, tilt rate, cart position and speed,
force on the cart, friction force, and the force needed to hold the lean). The full derivations
below are also a page of their own: `showcase/how/` (linked from the **Physics** window, key P, on both the showcase
and the live board page).

---

## 2a. The derivations in detail

### Exact discretisation of a first-order process (CS1 to CS3)

```
dy/dt = a·y(t) + K·u(t − θ)            ⇔   G(s) = K·e^(−θs)/(s − a)
```

With u held constant over a sample (zero-order hold), solve over one sample of length T with the
integrating factor e^(−a·t):

```
y((k+1)T) = e^(aT)·y(kT) + ∫₀ᵀ e^(a(T−s))·K·u[k] ds
          = e^(aT)·y(kT) + K·(e^(aT) − 1)/a · u[k]
⇒  y[k+1] = A·y[k] + B·u[k−d],     A = e^(aT),  B = K(e^(aT) − 1)/a,  d = θ/T
```

| | A | B | Doubling time ln2/a |
|---|---|---|---|
| CS1, CS2 (a = 1/s, K = 1, T = 0.1 s) | 1.10517 | 0.10517 | 0.69 s |
| CS3 (a = 0.3226/min, c = 0.02467, T = 1 min) | 1.38069 | 0.02912 | 2.15 min |

**Why a controller can hold CS1:** with u = −Kp·y, the closed loop is dy/dt = (a − K·Kp)·y, stable
when K·Kp > a, i.e. Kp > 1.

**CS2, why the gain window is so narrow.** With P control, L(s) = Kp·e^(−0.4s)/(s − 1). Kp > 1 is
needed against the unstable pole; the upper limit is where the phase reaches −180° with gain 1:

```
−0.4ω − (π − atan ω) = −π   ⇔   0.4ω = atan ω   ⇒   ω = 3.16 rad/s
Kp_max = √(ω² + 1) = 3.3                       ⇒   only 1 < Kp < 3.3 works
```

**CS3, splitting the authors' transfer function:**

```
G(s) = (0.77248 s − 0.1727)/(3.1 s − 1) = D + c/(s − a)
D = 0.77248/3.1 = 0.2492
c/(s − a) = (−0.1727 + 0.2492)/(3.1 s − 1) = 0.02467/(s − 0.3226)
```

The authors' simulation leaves out D·u, so this project does the same (like-for-like comparison).

### The cart-pole, derived with Lagrange's equations

x = cart position, φ = tilt from vertical, M = cart mass, m = pole mass, l = half-length,
b = cart friction, F = force on the cart. The pole is a uniform rod: I = m·l²/3 about its centre.

```
pole centre:  x_p = x + l·sin φ,   y_p = l·cos φ
T = ½(M+m)ẋ² + m·l·ẋ·φ̇·cos φ + ½·(4/3)·m·l²·φ̇²
V = m·g·l·cos φ,     L = T − V

x:  (M+m)ẍ + m·l·φ̈·cos φ − m·l·φ̇²·sin φ = F − b·ẋ           (1)
φ:  (4/3)·l·φ̈ + ẍ·cos φ − g·sin φ = 0                        (2)

Let T = (F − b·ẋ + m·l·φ̇²·sin φ)/(M+m). From (1): ẍ = T − m·l·φ̈·cos φ/(M+m). Into (2):
φ̈ = (g·sin φ − T·cos φ) / (l·(4/3 − m·cos²φ/(M+m)))
ẍ = T − m·l·φ̈·cos φ/(M+m)
```

These are exactly the three lines in `pendulum.js`, `hw_core.c` and `cases/cs4.py`.

**RK4, one step per sample:** state s = (x, ẋ, φ, φ̇), h = 0.02 s, F held:
k1 = f(s), k2 = f(s + h/2·k1), k3 = f(s + h/2·k2), k4 = f(s + h·k3), s ← s + h/6·(k1 + 2k2 + 2k3 + k4).

**Why it is unstable.** Linearised around upright (sin φ ≈ φ, cos φ ≈ 1, b = 0):

```
φ̈ = (g·φ − F/(M+m)) / (l·(4/3 − m/(M+m)))     ⇒  poles ±p,  p = √(g / (l·(4/3 − m/(M+m))))
nominal: p = √(9.8/0.621) = 3.97 rad/s  → a tilt grows ×e every 0.25 s if nothing acts
```

**Holding a lean.** With φ̈ = φ̇ = 0, (2) gives ẍ = g·tan φ (0.857 m/s² at 5°), and (1) gives the
force needed: F = (M+m)·g·tan φ + b·ẋ. Without friction this is constant (0.94 N at 5°). With
friction it grows with the cart speed and reaches the 10 N limit at

```
t_fail = (F_max − (M+m)·g·tan φ) / (b·g·tan φ)
e.g. M = 2 kg, m = 0.15 kg, b = 0.55 N·s/m, φ = 5°:  t_fail = 17.3 s
```

After that **no controller** can hold the pole. This is exactly what happened in a live run on the
board (the RL agent fell at t = 17.3 s); it is physics, not a bug: the chip and the browser give
the same trajectory sample by sample. Both controllers fall: without noise at 18.8 s (RL) and
18.7 s (fixed PID); with noise 0.05° at 17.3 s and 17.8 s. Noise only brings it forward, because
noisy readings make u hit the ±10 N limit more often (about 30 % of samples instead of 10 %). To
demonstrate the pendulum for a long time, keep the lean at 0° or the friction at 0.

---

## 3. The PID

This is a line-by-line port of `core/pid.py`:

- `P = Kp·(b·r − y)`. `b` is the **setpoint weight**. It is 1 (a normal PID) for CS1–CS3; the pendulum agent sets it itself (see section 4). A smaller `b` softens the PID's first reaction to a setpoint jump, but it does not change how the PID reacts to disturbances, because a disturbance moves `y`, not `r`.
- `I` = the running sum of `Ki·e·dt`, kept within the actuator limit. This is anti-windup: it
  stops the integral growing while the actuator is already at its limit.
- `D = −Kd·(y − y_prev)/dt`. The derivative is taken **on the measurement, not on the error**, so
  a setpoint jump does not cause a sudden spike in `u` (a "derivative kick").
- `u = P + I + D`, then clipped to ±100 (±10 N for the pendulum).
- `Ki = Kp/(τi + 0.01)` and `Kd = Kp·τd`. These are the paper's formulas; the `+0.01` avoids
  dividing by zero.

---

## 4. The agent in the browser

The networks were trained in Python with Stable-Baselines3 PPO. For the browser,
`showcase/tools/export_models.py` copied out everything the trained agent uses to make a
decision. **No retraining or approximation is involved.**

1. **Inputs:** the setpoint, the output now and the output one sample ago. These are exactly the
   agent's observation in `core/env.py`.
2. **Input scaling:** `(x − mean)/√(var + 1e-8)`, clipped to ±10, using the saved `VecNormalize`
   statistics.
3. **Network:** 3 inputs, then 64 tanh units, then 64 tanh units, then 3 outputs (4 for the
   pendulum: the extra one is the setpoint weight `b`). The output used
   is the action **mean**, which is PPO's deterministic action at test time. It is then clipped
   to −1…+1.
4. **Sliders to gains (the "anchor" mapping of `improved_v6b`):** slider value 0 gives the best
   fixed PID exactly.
   - `Kp = Kp0·2^a1`, so Kp ranges from half to double.
   - `τi = τi0·3^a2`, so τi ranges from a third to three times.
   - `τd = max(0, τd0 + a3·span)`.
   - Pendulum only: `b = (a4 + 1)/2`, so b ranges from 0 to 1.

The arithmetic is done in 32-bit floats (`Math.fround`), like PyTorch, so the results match to
rounding.

---

## 5. Proof that it matches Python

`node showcase/engine/verify.mjs` replays Python reference runs and compares every sample.
Each reference run (exported to `showcase/models/ref/`) is a step test with the agent, a step
test with the fixed PID, and a scripted scenario. The scenario contains setpoint changes, a kick,
a load disturbance and a change to the process parameters.

| Process | Largest difference, output y | Step test (JS = Python): overshoot / settling / ISE |
|---|---|---|
| CS1 | below 1e-6 | 15.1 % / 0.9 s / 0.106 |
| CS2 | 1.4e-8 | 83.2 % / 5.7 s / 1.214 |
| CS3 | 2.0e-8 | 25.1 % / 7 min / 1.122 |
| Pendulum | below 1e-6 | 0.0 % / 0.32 s / 1.812 |

The tiny differences come from float rounding. The metrics agree to all printed digits.

---

## 6. Timing and the clock

- **The engine has no clock of its own.** The page calls it from the browser's frame loop and
  advances `wall-clock time × speed` worth of samples. The speed buttons only change how many
  samples run per real second. The maths does not change.
- **Default playback speed:** 1× for CS1 and the pendulum, 2× for CS2, 10× for CS3. CS3's time
  unit is minutes, so at 1× a single step response would take several real minutes to watch.
- **Smooth animation:** CS1 has only 10 samples per second, so the *drawing* slides between
  samples. The plots and the scoreboard always use the raw samples; only the picture is smoothed.
- **Switching processes:** the process you leave is paused exactly where it is, and nothing is
  lost. That is why switching is instant.

### Why a setpoint change waits up to one sample

The agent picks new gains every 2 samples. In training and in the Python step test, a setpoint
change always landed at the same point of that 2-sample cycle: one sample after a decision.

While testing the showcase we found that the agent is **sensitive to this timing**. The same step
landing one sample earlier in the cycle gave CS1 28.7 % overshoot instead of 15.1 %, and CS3 152 %
instead of 25 %. CS2 was not affected. The agent was simply never trained on the other timing.

So the engine applies a new setpoint at the trained point of the cycle. The wait is at most one
sample: 0.1 s for CS1 and CS2, 0.02 s for the pendulum, 1 min for CS3. Thanks to this, the
dashboard reproduces the published numbers exactly. **This is a real limitation to mention
honestly:** a future version should be trained with setpoint changes at random points of the
cycle.

**Restart (R, or the ↻ button)** replays the step test exactly: one
sample at rest with setpoint 0, then the step. So right after a restart the scoreboard shows the
step-test numbers (CS1 15.1 %, CS2 83.2 %, CS3 25.1 %, pendulum 16.2 %). The STM32 firmware does
the same, with the same setpoint timing, so the board and the browser agree sample by sample.

Disturbances (kicks, load) are **not** delayed. Real disturbances arrive whenever they like, so
that response is shown exactly as it happens.

---

## 7. What it is compared against, and why

- **Best fixed PID (the orange "ghost").** This is the best single set of gains found by
  `grid_search.py` for each process, using the same PID structure and the same process. The
  agent's gain mapping is centred on exactly this PID. So the comparison measures one thing only:
  *what is gained by re-tuning the gains live instead of fixing them*.
  - **For the pendulum, the opponent is the best fixed 2-DOF PID** (Kp 8.0, τi 3.1 s, τd 0.06 s,
    b 0.95, from the same grid search). The pendulum agent also chooses `b`, so the fair opponent
    is the best fixed controller that has a `b` too. This is a stronger opponent than a normal
    fixed PID (4.8 % overshoot instead of 15.9 %).
  - It runs **side by side in lock-step**: the same setpoints, kicks, parameter changes and even
    the *same noise samples* (the noise generator is seeded). Any difference on screen therefore
    comes from the controller, not from luck.
- **The authors' agent** (CS1 and CS3, shown in the text). Its numbers are from the paper's own
  files: CS1 57.8 % overshoot and 1.70 s settling, CS3 99.7 % and 58 min. CS2 and the pendulum are
  our additions, so there are no authors' numbers for them.

### What the scores mean

They are computed for each segment, starting from the last setpoint change or disturbance. The
definitions are the same as `core/tools.py:score`.

| Score | Plain meaning |
|---|---|
| Overshoot % | How far the output went past the new setpoint, as a % of the step size |
| Settling time | Time until the output stays within ±2 % of the step size for good |
| ISE | Sum of error² × dt. It punishes big errors heavily. |
| IAE | Sum of \|error\| × dt. This is the total area between the output and the setpoint. |

The scores use the **true** output. Sensor noise only affects what the controller sees, which is
also how `core/env.py` scores.

---

## 8. Why each picture looks the way it does

The rule for every picture: **one visible quantity is the output `y`**, and the picture never
feeds anything back into the simulation.

| Process | Picture | Why this picture | What maps to what |
|---|---|---|---|
| CS1 | ball held by an electromagnet | Magnetic levitation is the textbook example of an unstable process: without control the ball either falls or flies up to the magnet. **It is an analogy.** A real maglev is second order; CS1 is first order. The page says "illustration · y computed exactly from G(s)". | ball height = y; coil glow = \|u\| |
| CS2 | the same, plus a long cable | It is the same process plus dead time. The cable makes the dead time *visible*: you can see that the magnet is reacting to commands sent 0.4 s ago. | each pulse on the cable = one control input still in the delay queue |
| CS3 | reactor and thermometer | A runaway exothermic reaction is the classic unstable process in chemical engineering: the hotter it gets, the faster it heats itself. **It is an analogy**, labelled as such. | thermometer = y; flames (u > 0) or coolant (u < 0) = u |
| Pendulum | cart and pole | This is the real physical system, drawn to scale from the simulated state. | pole angle = φ, cart position = x, arrow = cart force |

**Colours.** Each signal always has the same colour on every screen: RL agent cyan, fixed PID
orange, setpoint white dashed, control effort purple, Kp/Ki/Kd cyan/pink/green. The page itself
is neutral grey so that only the data carries colour.

**Plots.** Each plot shows a fixed time window that scrolls. The y-axis adjusts to the data but
never cuts off a value. Dotted vertical lines mark setpoint changes and disturbances.

---

## 9. What each control does

| Control | In the simulation |
|---|---|
| Setpoint slider / chips | A new setpoint (see section 6 for the one-sample timing). The range is the training range. |
| Kick + / − | The output jumps instantly (pendulum: the tilt jumps by 3°). It is a sudden disturbance, like `live_demo.py`. |
| Sensor noise | Gaussian noise on the *measured* output, i.e. what the PID and the agent see. |
| Tweak the process | Changes the plant parameters live. The agent was trained only on the nominal plant, so this tests robustness to a plant that differs from the model. |
| Preset buttons | Change the process, then replay the standard step test from rest on it. They are the robustness scenarios of the Python study (`ROBUSTNESS` in `cases/cs*.py`, results in `results/cs*_robustness.txt`); the pendulum's "heavy cart + long pole" is a corner of the cart-mass × pole-length test grid (`results/cs4_stress_test.txt`). |
| Race against the best fixed PID | Shows or hides the orange twin. |
| Auto tour (T) | A scripted demo: for each process a step, a kick and a second step, then the next process. |

---

## 10. Honest limitations (say them before they are asked)

1. **Timing sensitivity** (section 6): the agent expects setpoint changes at one point of its
   0.2 s decision cycle.
2. **Pendulum: how big the win is depends on the opponent.** The showcase agent is
   `improved_v7b_seed2`. It took four training rounds; `showcase/models/CS4_TRAINING_LOG.md` lists
   every change and why.
   - Against a **normal fixed PID** (b = 1) the 5 agents win clearly: 3.1 % average overshoot instead
     of 15.9 % on the standard pendulum, and a lower ISE on all 49 pendulums of the cart-mass ×
     pole-length grid.
   - Against the **best fixed 2-DOF PID** (the opponent on screen) it is closer. The showcase agent
     has 0.0 % overshoot against 4.8 %, but the 2-DOF PID settles faster (0.20 s vs 0.32 s) and has a
     slightly lower ISE (1.733 vs 1.812). On 200 random pendulums the agents halve the typical
     overshoot (7.4 % vs 14.7 %), and ISE is a tie.
   - The agent's clearest wins are on heavy carts with long poles. With a 1.8 kg cart and a 0.7 m
     half-length it gets 14.2 % overshoot against 38.4 %.
   - **Why ISE cannot improve much:** the cart's motor is limited to 10 N, and every good controller
     already uses all of it during the step. Tuning cannot beat a physical limit.
3. **CS2 still overshoots a lot** (83 %), even though that beats the best fixed PID's 123 %. Dead
   time on an unstable process is hard for any PID.
4. **The pendulum cart drifts**, because only the tilt is controlled. Holding the cart's position
   would need a second loop.
5. **The CS1–CS3 pictures are analogies.** The numbers are exact; the drawings are illustrations.

---

## 11. Likely questions, short answers

- **"Is the browser using the real trained agent?"** Yes. The weights and scaling were exported
  from the trained files, and `verify.mjs` shows the browser matches Python to about 1e-6.
- **"How is the process simulated?"** CS1 to CS3 use the exact discrete solution with a
  zero-order hold. The pendulum uses RK4 at 0.02 s. Both are the same methods as the Python code.
- **"Why compare with the best fixed PID?"** It is the strongest fixed-gain controller of the same
  structure. It is also the agent's starting point, so the comparison isolates the benefit of live
  re-tuning.
- **"Is the race fair?"** Both controllers get identical setpoints, disturbances, parameter
  changes and noise samples.
- **"Why does the setpoint wait?"** See section 6. It reproduces the conditions the agent was
  tested under, and it is a limitation we found and disclose.
- **"Could this run on hardware?"** Yes, and it does. All four agents run together on
  the STM32F407 board: 0.56 to 0.58 ms per decision at 168 MHz, about 25 % CPU, with step tests
  identical to Python. The live page (`showcase/live`) drives the board over the debug cable (see
  `stm32/multi/README.md`).

---

## 12. Run and check it yourself

```
cd showcase
python -m http.server 8000        # then open http://localhost:8000
node engine/verify.mjs            # browser maths vs Python, sample by sample
```

On Windows, `showcase/run_showcase.bat` does the first line and opens the browser.
