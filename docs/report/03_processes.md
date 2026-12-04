
# Methodology

## Overall methodology

The project has two phases: design in simulation (Phase I), then edge deployment and real-time validation (Phase II). In Phase I the three unstable processes and the PID loop are modelled, the RL agent is designed (its inputs, gain outputs and reward), trained with PPO on random setpoints, and evaluated with step tests, noise and random-process stress tests. In Phase II the trained network is converted to C code for the microcontroller and the controller is validated in real time.

![Overall methodology of the project](figures/methodology.png){width=92%}

## Control loop and training loop

The PID computes the control input u from the error (setpoint minus output). Every two samples (0.2 s for CS1 and CS2) the RL agent looks at the setpoint and the last two outputs and picks three sliders, which become the gains Kp, τi and τd; the PID then uses those gains until the agent chooses again.

![Control loop with the RL agent](figures/control_loop.png){width=75%}

The agent learns by trial and error [9], using PPO [10] from the Stable-Baselines3 library [11]. The simulation environment (process, PID and reward) produces states and rewards, which are normalised and passed to the PPO agent; the agent's actor selects the gains and its critic estimates the future reward. After every 2,048 agent steps the network is updated in 10 passes with clipped policy updates. The network is small: 4,611 numbers.

![Training loop of the agent](figures/training_loop.png){width=75%}

## Test processes and their models

The project uses four processes, chosen to step up in difficulty. The first three are first-order unstable transfer functions; the fourth is a nonlinear mechanical system.

| Case | Process | Sample time | What makes it hard |
|---|---|---|---|
| CS1 (easy) | G(s) = 1/(s − 1) | 0.1 s | one unstable pole, no dead time (the base paper's case study 1) |
| CS2 (medium) | G(s) = e^−0.4s^/(s − 1) | 0.1 s | the same pole plus 0.4 s dead time: only a narrow band of gains works |
| CS3 (hard) | G(s) = (0.77248 s − 0.1727)/(3.1 s − 1) | 1 time unit | the base paper's hardest case: small gain, slow unstable pole, coarse sampling |
| CS4 (nonlinear) | inverted pendulum on a cart | 0.02 s | nonlinear equations, falls in a fraction of a second, force limited to ±10 N |

: The four processes used in this project

For CS1 to CS3 the control input is limited to ±100, and a run is stopped ("ran away") when |y| exceeds 100.

**Why these processes.** CS1 and CS3 are the base paper's own case studies, so results can be compared directly with the authors' agent. CS2 adds the single feature that classical control theory says is most dangerous for an unstable process, dead time, while keeping everything else equal to CS1, so any change in difficulty is caused by the delay alone. CS4 tests whether the method carries over from transfer functions to a real-looking nonlinear system that anyone can picture.

### CS1: exact discrete model

The controller is digital: it measures the output and sets the input once per sample, and holds the input constant in between (a zero-order hold). For a first-order process the exact solution over one sample can be written in closed form, so there is no need for a numerical integration method.

Starting from dy/dt = a·y + K·u with u constant over a sample of length T, multiply by the integrating factor e^−at^ and integrate over one sample:

$$y((k+1)T) = e^{aT}\,y(kT) + \int_0^T e^{a(T-s)}\,K\,u[k]\,ds = e^{aT}\,y(kT) + \frac{K\,(e^{aT}-1)}{a}\,u[k]$$

so that

$$y[k+1] = A\,y[k] + B\,u[k], \qquad A = e^{aT}, \quad B = \frac{K\,(e^{aT} - 1)}{a}$$

For CS1 (a = 1, K = 1, T = 0.1 s): **A = 1.10517, B = 0.10517.** Because A > 1, any output that is not corrected grows by about 10.5 % every sample.

**Decision: exact discretisation instead of a numerical solver (Euler or RK4).** For a first-order process the exact answer is a single line, has zero integration error, and is what the base paper's code computes, so both simulations agree number for number.

### CS2: adding dead time

CS2 is CS1 with the input delayed by θ = 0.4 s, which at T = 0.1 s is exactly d = 4 samples:

$$y[k+1] = A\,y[k] + B\,u[k-d], \qquad d = \theta/T = 4$$

In code the delay is a queue of the last four control inputs; each input waits four samples before it reaches the process.

**Why the gain window is narrow.** With proportional control the loop transfer function is L(s) = Kp·e^−0.4s^/(s − 1). The lower limit, Kp > 1, comes from the unstable pole (Section 2.3). The upper limit is where the phase of L(jω) reaches −180° while its magnitude is 1:

$$-0.4\,\omega - (\pi - \arctan\omega) = -\pi \;\Longleftrightarrow\; 0.4\,\omega = \arctan\omega \;\Rightarrow\; \omega \approx 3.16\ \text{rad/s}$$

$$K_{p,\max} = \sqrt{\omega^2 + 1} \approx 3.3$$

So a proportional controller only works for **1 < Kp < 3.3**, whereas CS1 tolerated Kp up to about 20. This one number explains most of what happened on CS2 later in the project (Section 5.1.3).

**Decision: why 0.4 s.** It is a whole number of samples (so the delay is exact in discrete time), and it is large enough to make the problem clearly harder than CS1 while still leaving a window of stable PID gains.

### CS3: the authors' hardest case, and what their code really simulates

The base paper's CS3 is G(s) = (0.77248 s − 0.1727)/(3.1 s − 1). This transfer function has a numerator of the same order as the denominator, so it can be split into a direct term D and a strictly proper part:

$$G(s) = D + \frac{c}{s - a}, \qquad D = \frac{0.77248}{3.1} = 0.2492, \qquad \frac{c}{s-a} = \frac{0.02467}{s - 0.3226}$$

When we studied the authors' simulation code (which uses the python-control functions `tf2ss` and `c2d`), we found that it computes the output as y = C·x only, so the direct term D·u is never added. The process their published results were actually obtained on is therefore c/(s − a) with **a = 1/3.1 = 0.3226 and c = 0.02467**.

**Decision: simulate CS3 exactly as the authors did.** The aim was a like-for-like comparison with their agent, so we used the same process they used. We verified this choice: replaying the gains their agent chose, through our PID and our CS3 model, reproduces their recorded output to within **1.3 × 10⁻¹⁵** and their control input to within **5.7 × 10⁻¹⁴** (the same check holds for CS1). With T = 1: A = 1.38069 and B = 0.02912. The output doubles in about 2.15 time units if nothing acts on it.

CS3 is hard for three reasons: the process gain is small (so large control inputs are needed and the ±100 limit is reached), the sampling is coarse relative to the instability (the output grows by 38 % in one sample), and the authors' agent itself struggled on it (99.7 % overshoot).

### CS4: the inverted pendulum on a cart

**The idea:** balancing a stick upright on your hand. Here the hand is a cart on a track, the stick is a pole hinged on the cart, and the PID decides how hard to push the cart.

**Decision: use the standard benchmark numbers rather than our own.** The parameters are exactly those of the classic cart-pole benchmark (Barto, Sutton and Anderson, 1983 [13]), which is also gymnasium's `CartPole-v1`, the library already used for training. Anyone can check the model against a well-known reference.

| Quantity | Value |
|---|---|
| Cart mass M | 1.0 kg |
| Pole mass m | 0.1 kg |
| Pole half-length l (centre of mass) | 0.5 m |
| Gravity g | 9.8 m/s² |
| Force limit | ±10 N |
| Sample time | 0.02 s |
| Friction | none (nominal) |

: Cart-pole benchmark parameters [13]

#### Equations of motion (Lagrange)

Let x be the cart position, φ the tilt from vertical, F the force on the cart and b~f~ the cart friction. The pole is a uniform rod with moment of inertia m·l²/3 about its centre. Its centre is at (x + l sin φ, l cos φ). The kinetic and potential energies are

$$T = \tfrac{1}{2} (M+m)\dot x^2 + m\,l\,\dot x\,\dot\varphi\cos\varphi + \tfrac{1}{2}\cdot\tfrac{4}{3}\,m\,l^2\dot\varphi^2, \qquad V = m\,g\,l\cos\varphi$$

and Lagrange's equations for x and φ give

$$(M+m)\ddot x + m\,l\,\ddot\varphi\cos\varphi - m\,l\,\dot\varphi^2\sin\varphi = F - b_f\,\dot x$$

$$\tfrac{4}{3}\,l\,\ddot\varphi + \ddot x\cos\varphi - g\sin\varphi = 0$$

Solving these two equations for the two accelerations gives the form used in the code:

$$\text{temp} = \frac{F - b_f\dot x + m\,l\,\dot\varphi^2\sin\varphi}{M+m}, \quad \ddot\varphi = \frac{g\sin\varphi - \cos\varphi\cdot\text{temp}}{l\left(\tfrac{4}{3} - \dfrac{m\cos^2\varphi}{M+m}\right)}, \quad \ddot x = \text{temp} - \frac{m\,l\,\ddot\varphi\cos\varphi}{M+m}$$

These are the benchmark's own equations; the same three lines appear in the Python model, the browser engine and the C firmware.

#### Stepping forward in time: RK4

This process is nonlinear (it contains sin φ and cos φ), so there is no exact one-line solution as for CS1–CS3. **Decision: one fourth-order Runge–Kutta (RK4) step per 0.02 s sample, with the force held over the sample.** RK4 evaluates the slope at four points inside the step and averages them, which makes it far more accurate than a simple Euler step while still being only a few lines of code that the browser and the microcontroller can copy exactly. An automatic test checks that one RK4 step agrees with 2,000 tiny Euler steps to within 10⁻⁶.

#### Why it is unstable

Linearising around upright (sin φ ≈ φ, cos φ ≈ 1, no friction):

$$\ddot\varphi = \frac{g\,\varphi - F/(M+m)}{l\left(\tfrac{4}{3} - \dfrac{m}{M+m}\right)} \;\Rightarrow\; \text{poles at } \pm p, \quad p = \sqrt{\frac{g}{l\left(\tfrac{4}{3} - \frac{m}{M+m}\right)}} = 3.97\ \text{rad/s}$$

Without control, a small tilt grows by a factor e every 0.25 s, about 53 times per second. A test checks this number against the formula.

#### Holding a lean

The test asks the pendulum to lean 5° and hold it. With φ̈ = φ̇ = 0 the second equation gives ẍ = g·tan φ (0.857 m/s² at 5°), and the first gives the force needed, F = (M+m)·g·tan φ + b~f~·ẋ. Without friction this is a constant 0.94 N. With friction the force grows as the cart speeds up and reaches the 10 N limit at

$$t_{\text{fail}} = \frac{F_{\max} - (M+m)\,g\tan\varphi}{b_f\,g\tan\varphi}$$

For example, with M = 2 kg, m = 0.15 kg, b~f~ = 0.55 N·s/m and φ = 5°, t_fail = 17.3 s. After that, no controller can hold the pole. We found this during a live run on the board, where the RL agent's pole fell at t = 17.3 s; the formula showed that this was physics and not a bug, and the fixed PID falls at almost the same time (Section 5.5.8).

#### How the PID is connected to the pendulum

| Choice | Reason |
|---|---|
| One PID on the tilt angle, the same PID code as CS1–CS3 | The project is about an RL agent tuning one PID; reusing it unchanged means the pendulum tests the same method. |
| Tilt measured in degrees (0 = upright, + = leaning right) | Easier to read on plots and for an audience. |
| Cart force F = −u | To tip the pole further right, the cart must move left under it. With the minus sign, a larger PID output gives a larger tilt, which is the direction the PID expects. |
| The run stops when the tilt passes 45° | Beyond that, a 10 N push can no longer bring the pole back. |
| No second loop for the cart position | Without friction the cart position does not affect the tilt, so the cart may roll away. A second loop would be a second controller, and it would be unclear which one deserves the credit. The demonstration's camera follows the cart instead. |
| Agent sees setpoint, tilt now and tilt one sample ago, and picks new gains every 2 samples (0.04 s) | Identical to CS1–CS3. |

: How the PID is connected to the pendulum

### Summary of the discrete models

| | A | B | Delay d | Doubling time if uncontrolled |
|---|---|---|---|---|
| CS1 | 1.10517 | 0.10517 | 0 | 0.69 s |
| CS2 | 1.10517 | 0.10517 | 4 samples | 0.69 s |
| CS3 | 1.38069 | 0.02912 | 0 | 2.15 time units |
| CS4 | (nonlinear, RK4) | | 0 | tilt grows ×e every 0.25 s |

: Discrete models of the four processes

## The PID implementation

Every case study uses one PID class (`core/pid.py`). Each implementation detail was a deliberate choice:

| Choice | What it means | Why |
|---|---|---|
| **Positional form** | u is computed in full every sample (not as a change from the last u) | Simple to read, and the gains can change at any sample without upsetting the controller's memory |
| **Derivative on the measurement**, not on the error | D = −Kd·(y~k~ − y~k−1~)/Δt | A sudden setpoint jump would otherwise cause a huge one-sample spike in u (the "derivative kick") |
| **Anti-windup by clamping the integral** to ±limit | the integral can never exceed what the actuator can deliver | Without it, the integral keeps growing while the actuator is saturated and then causes a large overshoot |
| **Output limit** ±100 (±10 N for the pendulum) | u is clipped | A real actuator has limits; the base paper uses ±100 |
| **Setpoint weight b** in the P term | P = Kp·(b·r − y) | b = 1 is a normal PID. A smaller b softens the first reaction to a setpoint step but does not change disturbance rejection, because a disturbance moves y and not r. Used in improved_v3 and for the pendulum (improved_v7, v7b). |
| **Gain formulas** Ki = Kp/(τi + 0.01), Kd = Kp·τd | the base paper's formulas | Keeps the comparison with the authors' agent like-for-like |
| Works with arrays of gains | the same code can simulate tens of thousands of PIDs side by side | Makes the grid search of the best fixed PID fast (68,921 gain sets in a few seconds) |

: Implementation choices of the PID controller

## The training environment

The environment (`core/env.py`) is a standard gymnasium environment [14]. One class serves every case study: the process and all its numbers come from the case file (`cases/cs1.py` … `cases/cs4.py`), so adding a new process does not touch the learning code.

| Element | Setting | Reason |
|---|---|---|
| **Observation** | setpoint now, measured output now, measured output one sample ago | As in the base paper. Two outputs let the network infer the direction and speed of the response. |
| **Action** | 3 numbers ("sliders") in [−1, +1], stretched into Kp, τi, τd (a 4th slider for b where used) | Bounded actions are standard for PPO. The mapping from sliders to gains is part of each version (Section 5.1). |
| **Action repeat** | new gains every 2 samples (0.2 s for CS1/CS2, 2 time units for CS3, 0.04 s for CS4) | As in the base paper; it also halves the number of decisions the network must make. |
| **Training episode** | 1 s (10 samples) at setpoint 0, then 3 random setpoints in [0, 2], each held for 200 samples (pendulum: random tilts in [−10°, +10°]) | Random setpoints force the agent to learn a general policy, not memorise one step. |
| **Run-away** | the run stops when \|y\| > 100 (CS3: 50, the authors' early-stopping limit; CS4: tilt beyond 45°) | Beyond this point the process is lost. |
| **Sensor noise** (tests only) | added to what the controller *sees*; scores always use the true output | Noise should affect the controller's decisions, not the scoring. |

: Training environment settings

## PPO settings

| Setting | Value |
|---|---|
| Library | Stable-Baselines3 2.9.0 (PyTorch 2.14, CPU) |
| Network | 2 hidden layers of 64 units, tanh (separate policy and value networks) |
| Learning rate | 3 × 10⁻⁴ |
| Steps per update / batch size / epochs | 2048 / 64 / 10 |
| Discount factor γ | 0.99 |
| Input and reward scaling | VecNormalize (running mean and variance) |
| Training length | 500,000 steps (the authors' number); 1,000,000 steps from improved_v6 onwards |
| Seeds | 3 per version for the early versions; 5 for improved_v6b and later |

: PPO settings

**Decision: keep the Stable-Baselines3 defaults.** The authors' code uses them, so the effect of each of our changes can be attributed to that change and not to different hyperparameters. It also avoids the risk of tuning the RL algorithm on the test, which would make the comparison unfair.

**Decision: several seeds per version, and report the average.** RL training is random: the same settings can give a good agent with one random seed and a poor one with another (Section 5.1.2 shows a dramatic example). Every result in this report is the average of all trained seeds, never the best seed.

## The step test and the four metrics

Every controller is scored on the same step test: one second (10 samples) at setpoint 0, then setpoint 1 held for 20 s (200 samples). For the pendulum the step is from upright to a 5° lean, held for 4 s.

| Metric | Definition | Plain meaning |
|---|---|---|
| **Overshoot** | (peak − setpoint)/step size × 100 % | how far the output went past the new setpoint |
| **Settling time** | time after the step until the output stays within ±2 % of the step size for good | how long until the response is "done" |
| **ISE** | Σ e²·Δt from the step onwards | total squared error; punishes large errors heavily |
| **IAE** | Σ \|e\|·Δt from the step onwards | the total area between the output and the setpoint |

: The four performance measures (lower is better)

Lower is better for all four. One detail matters when reading the numbers: the first sample after the step is still at 0 for *every* controller, because the process cannot react before it receives an input. So ISE ≥ 0.1, IAE ≥ 0.1 and settling time ≥ 0.1 s on CS1 for any controller. A value of 0.100 is therefore the lowest possible.

## Baselines and targets

**Decision: compare with the strongest fair opponents we could find, not with a weak classical controller.** Beating a poorly tuned PI is easy and proves little. We used four kinds of baseline:

1. **The authors' trained agent**, scored from the authors' own result files with our scoring code (CS1 and CS3).
2. **The published tuning rules for unstable processes** of Kaya (2017) [12]: four rules (PI and PID, each optimal for ISTE or IST²E). For the rules, the dead time is taken as θ = dead time + Δt/2, the usual allowance for the sample-and-hold. For CS1 θ/T = 0.05 is below the rules' valid range (0.1–0.9), so 0.1 was used; for CS3, K = c·T = 0.0765, T = 3.1 and θ = 0.5.
3. **The best fixed PID**, found by `grid_search.py`: 41 × 41 × 41 = 68,921 combinations of Kp, τi and τd, each simulated on the step test, keeping the smallest ISE. This is the best that *any* constant-gain PID of this structure can do on this test. It is tuned on the very test it is scored on, which the RL agents never see, so it is deliberately a demanding opponent.
4. **The best fixed 2-DOF PID**, from the same grid search repeated for 21 values of the setpoint weight b (0 to 1). It is reported as a side reference for CS1–CS3 and becomes the main opponent for the pendulum, where the agent also chooses b.

| Process | Best fixed PID (Kp / τi / τd) | Its step test (OS / ts / ISE / IAE) | Best fixed 2-DOF PID |
|---|---|---|---|
| CS1 | 10.5 / 1.15 / 0 | 19.9 % / 2.50 s / 0.122 / 0.310 | Kp 10.5, τi 1.80, b 0.85: 0.1 % / 0.10 s / 0.100 / 0.101 |
| CS2 | 2.375 / 2.4 / 0.275 | 122.6 % / 9.60 s / 1.933 / 2.678 | Kp 2.38, τi 8.0, τd 0.2, b 0.50: 15.5 % / 4.70 s / 0.696 / 1.038 |
| CS3 | 42.5 / 3.75 / 0.15 | 56.7 % / 9.0 / 1.844 / 3.179 | Kp 47.5, τi 8.0, b 0.60: 0.3 % / 1.0 / 1.000 / 1.004 |
| CS4 | 8.0 / 0.1 / 0.08 | 15.9 % / 0.44 s / 1.816 / 0.600 | Kp 8.0, τi 3.1, τd 0.06, b 0.95: 4.8 % / 0.20 s / 1.733 / 0.460 |

: Best fixed PID and best fixed 2-DOF PID of each process (grid search)

## Software and tooling

| Item | Choice | Reason |
|---|---|---|
| Language | Python 3.14 (numpy, gymnasium, Stable-Baselines3, matplotlib) | Standard RL stack, same as the authors |
| Structure | `core/` (PID, environment, versions, tools, rules, validation), `cases/` (one file per process), one script per experiment | Each process is one file; each reward version is one line in one table (`core/versions.py`), so every version can be re-run exactly |
| Results | every script writes its table to `results/*.txt` and its plot to `results/*.png` | Every number in this report can be traced to a file |
| Automatic tests | 35 unit tests in `tests/` | Checks measured results, models, tuning rules, the validation logic, and that C = Python |
| Embedded | C (no operating system), arm-none-eabi-gcc 13.3, STM32CubeF4 1.28.3 | Standard toolchain for the STM32F4 |
| Showcase | plain JavaScript and HTML canvas, no libraries | Every line can be read and explained; runs offline in any browser |

: Software and tooling

## Differences between the paper and the authors' code

While reproducing the paper we compared its text with the authors' published code and found three differences. In each case we followed the code, because the code produced the published results.

1. **Network size.** The paper's table lists 3 hidden layers and batch size 256; the code uses 2 layers of 64 and batch size 64 (the Stable-Baselines3 defaults).
2. **CS3 direct term.** The code leaves out the direct term D·u of CS3 (Section 4.3.3).
3. **Classical PID.** The paper reports a classical PID with 71.08 % overshoot and 3.10 s settling on CS1. There is no classical PID in the code, and we could not reproduce these numbers. We therefore used the published tuning rules and the grid-search PID as baselines instead.

