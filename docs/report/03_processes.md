
# The four processes and their models

The project uses four processes, chosen to step up in difficulty. The first three are first-order unstable transfer functions; the fourth is a nonlinear mechanical system.

| Case | Process | Sample time | What makes it hard |
|---|---|---|---|
| CS1 (easy) | G(s) = 1/(s − 1) | 0.1 s | one unstable pole, no dead time (the base paper's case study 1) |
| CS2 (medium) | G(s) = e^−0.4s^/(s − 1) | 0.1 s | the same pole plus 0.4 s dead time: only a narrow band of gains works |
| CS3 (hard) | G(s) = (0.77248 s − 0.1727)/(3.1 s − 1) | 1 time unit | the base paper's hardest case: small gain, slow unstable pole, coarse sampling |
| CS4 (nonlinear) | inverted pendulum on a cart | 0.02 s | nonlinear equations, falls in a fraction of a second, force limited to ±10 N |

For CS1 to CS3 the control input is limited to ±100, and a run is stopped ("ran away") when |y| exceeds 100.

**Why these processes.** CS1 and CS3 are the base paper's own case studies, so results can be compared directly with the authors' agent. CS2 adds the single feature that classical control theory says is most dangerous for an unstable process, dead time, while keeping everything else equal to CS1, so any change in difficulty is caused by the delay alone. CS4 tests whether the method carries over from transfer functions to a real-looking nonlinear system that anyone can picture.

## CS1: exact discrete model

The controller is digital: it measures the output and sets the input once per sample, and holds the input constant in between (a zero-order hold). For a first-order process the exact solution over one sample can be written in closed form, so there is no need for a numerical integration method.

Starting from dy/dt = a·y + K·u with u constant over a sample of length T, multiply by the integrating factor e^−at^ and integrate over one sample:

$$y((k+1)T) = e^{aT}\,y(kT) + \int_0^T e^{a(T-s)}\,K\,u[k]\,ds = e^{aT}\,y(kT) + \frac{K\,(e^{aT}-1)}{a}\,u[k]$$

so that

$$y[k+1] = A\,y[k] + B\,u[k], \qquad A = e^{aT}, \quad B = \frac{K\,(e^{aT} - 1)}{a}$$

For CS1 (a = 1, K = 1, T = 0.1 s): **A = 1.10517, B = 0.10517.** Because A > 1, any output that is not corrected grows by about 10.5 % every sample.

**Decision: exact discretisation instead of a numerical solver (Euler or RK4).** For a first-order process the exact answer is a single line, has zero integration error, and is what the base paper's code computes, so both simulations agree number for number.

## CS2: adding dead time

CS2 is CS1 with the input delayed by θ = 0.4 s, which at T = 0.1 s is exactly d = 4 samples:

$$y[k+1] = A\,y[k] + B\,u[k-d], \qquad d = \theta/T = 4$$

In code the delay is a queue of the last four control inputs; each input waits four samples before it reaches the process.

**Why the gain window is narrow.** With proportional control the loop transfer function is L(s) = Kp·e^−0.4s^/(s − 1). The lower limit, Kp > 1, comes from the unstable pole (Section 2.2). The upper limit is where the phase of L(jω) reaches −180° while its magnitude is 1:

$$-0.4\,\omega - (\pi - \arctan\omega) = -\pi \;\Longleftrightarrow\; 0.4\,\omega = \arctan\omega \;\Rightarrow\; \omega \approx 3.16\ \text{rad/s}$$

$$K_{p,\max} = \sqrt{\omega^2 + 1} \approx 3.3$$

So a proportional controller only works for **1 < Kp < 3.3**, whereas CS1 tolerated Kp up to about 20. This one number explains most of what happened on CS2 later in the project (Section 5.3).

**Decision: why 0.4 s.** It is a whole number of samples (so the delay is exact in discrete time), and it is large enough to make the problem clearly harder than CS1 while still leaving a window of stable PID gains.

## CS3: the authors' hardest case, and what their code really simulates

The base paper's CS3 is G(s) = (0.77248 s − 0.1727)/(3.1 s − 1). This transfer function has a numerator of the same order as the denominator, so it can be split into a direct term D and a strictly proper part:

$$G(s) = D + \frac{c}{s - a}, \qquad D = \frac{0.77248}{3.1} = 0.2492, \qquad \frac{c}{s-a} = \frac{0.02467}{s - 0.3226}$$

When I studied the authors' simulation code (which uses the python-control functions `tf2ss` and `c2d`), I found that it computes the output as y = C·x only, so the direct term D·u is never added. The process their published results were actually obtained on is therefore c/(s − a) with **a = 1/3.1 = 0.3226 and c = 0.02467**.

**Decision: simulate CS3 exactly as the authors did.** The aim was a like-for-like comparison with their agent, so I used the same process they used. I verified this choice: replaying the gains their agent chose, through my PID and my CS3 model, reproduces their recorded output to within **1.3 × 10⁻¹⁵** and their control input to within **5.7 × 10⁻¹⁴** (the same check holds for CS1). With T = 1: A = 1.38069 and B = 0.02912. The output doubles in about 2.15 time units if nothing acts on it.

CS3 is hard for three reasons: the process gain is small (so large control inputs are needed and the ±100 limit is reached), the sampling is coarse relative to the instability (the output grows by 38 % in one sample), and the authors' agent itself struggled on it (99.7 % overshoot).

## CS4: the inverted pendulum on a cart

**The idea:** balancing a stick upright on your hand. Here the hand is a cart on a track, the stick is a pole hinged on the cart, and the PID decides how hard to push the cart.

**Decision: use the standard benchmark numbers rather than my own.** The parameters are exactly those of the classic cart-pole benchmark (Barto, Sutton and Anderson, 1983 [5]), which is also gymnasium's `CartPole-v1`, the library already used for training. Anyone can check the model against a well-known reference.

| Quantity | Value |
|---|---|
| Cart mass M | 1.0 kg |
| Pole mass m | 0.1 kg |
| Pole half-length l (centre of mass) | 0.5 m |
| Gravity g | 9.8 m/s² |
| Force limit | ±10 N |
| Sample time | 0.02 s |
| Friction | none (nominal) |

### Equations of motion (Lagrange)

Let x be the cart position, φ the tilt from vertical, F the force on the cart and b~f~ the cart friction. The pole is a uniform rod with moment of inertia m·l²/3 about its centre. Its centre is at (x + l sin φ, l cos φ). The kinetic and potential energies are

$$T = \tfrac{1}{2} (M+m)\dot x^2 + m\,l\,\dot x\,\dot\varphi\cos\varphi + \tfrac{1}{2}\cdot\tfrac{4}{3}\,m\,l^2\dot\varphi^2, \qquad V = m\,g\,l\cos\varphi$$

and Lagrange's equations for x and φ give

$$(M+m)\ddot x + m\,l\,\ddot\varphi\cos\varphi - m\,l\,\dot\varphi^2\sin\varphi = F - b_f\,\dot x$$

$$\tfrac{4}{3}\,l\,\ddot\varphi + \ddot x\cos\varphi - g\sin\varphi = 0$$

Solving these two equations for the two accelerations gives the form used in the code:

$$\text{temp} = \frac{F - b_f\dot x + m\,l\,\dot\varphi^2\sin\varphi}{M+m}, \quad \ddot\varphi = \frac{g\sin\varphi - \cos\varphi\cdot\text{temp}}{l\left(\tfrac{4}{3} - \dfrac{m\cos^2\varphi}{M+m}\right)}, \quad \ddot x = \text{temp} - \frac{m\,l\,\ddot\varphi\cos\varphi}{M+m}$$

These are the benchmark's own equations; the same three lines appear in the Python model, the browser engine and the C firmware.

### Stepping forward in time: RK4

This process is nonlinear (it contains sin φ and cos φ), so there is no exact one-line solution as for CS1–CS3. **Decision: one fourth-order Runge–Kutta (RK4) step per 0.02 s sample, with the force held over the sample.** RK4 evaluates the slope at four points inside the step and averages them, which makes it far more accurate than a simple Euler step while still being only a few lines of code that the browser and the microcontroller can copy exactly. An automatic test checks that one RK4 step agrees with 2,000 tiny Euler steps to within 10⁻⁶.

### Why it is unstable

Linearising around upright (sin φ ≈ φ, cos φ ≈ 1, no friction):

$$\ddot\varphi = \frac{g\,\varphi - F/(M+m)}{l\left(\tfrac{4}{3} - \dfrac{m}{M+m}\right)} \;\Rightarrow\; \text{poles at } \pm p, \quad p = \sqrt{\frac{g}{l\left(\tfrac{4}{3} - \frac{m}{M+m}\right)}} = 3.97\ \text{rad/s}$$

Without control, a small tilt grows by a factor e every 0.25 s, about 53 times per second. A test checks this number against the formula.

### Holding a lean

The test asks the pendulum to lean 5° and hold it. With φ̈ = φ̇ = 0 the second equation gives ẍ = g·tan φ (0.857 m/s² at 5°), and the first gives the force needed, F = (M+m)·g·tan φ + b~f~·ẋ. Without friction this is a constant 0.94 N. With friction the force grows as the cart speeds up and reaches the 10 N limit at

$$t_{\text{fail}} = \frac{F_{\max} - (M+m)\,g\tan\varphi}{b_f\,g\tan\varphi}$$

For example, with M = 2 kg, m = 0.15 kg, b~f~ = 0.55 N·s/m and φ = 5°, t_fail = 17.3 s. After that, no controller can hold the pole. I found this during a live run on the board, where the RL agent's pole fell at t = 17.3 s; the formula showed that this was physics and not a bug, and the fixed PID falls at almost the same time (Section 9.8).

### How the PID is connected to the pendulum

| Choice | Reason |
|---|---|
| One PID on the tilt angle, the same PID code as CS1–CS3 | The project is about an RL agent tuning one PID; reusing it unchanged means the pendulum tests the same method. |
| Tilt measured in degrees (0 = upright, + = leaning right) | Easier to read on plots and for an audience. |
| Cart force F = −u | To tip the pole further right, the cart must move left under it. With the minus sign, a larger PID output gives a larger tilt, which is the direction the PID expects. |
| The run stops when the tilt passes 45° | Beyond that, a 10 N push can no longer bring the pole back. |
| No second loop for the cart position | Without friction the cart position does not affect the tilt, so the cart may roll away. A second loop would be a second controller, and it would be unclear which one deserves the credit. The demonstration's camera follows the cart instead. |
| Agent sees setpoint, tilt now and tilt one sample ago, and picks new gains every 2 samples (0.04 s) | Identical to CS1–CS3. |

## Summary of the discrete models

| | A | B | Delay d | Doubling time if uncontrolled |
|---|---|---|---|---|
| CS1 | 1.10517 | 0.10517 | 0 | 0.69 s |
| CS2 | 1.10517 | 0.10517 | 4 samples | 0.69 s |
| CS3 | 1.38069 | 0.02912 | 0 | 2.15 time units |
| CS4 | (nonlinear, RK4) | | 0 | tilt grows ×e every 0.25 s |
