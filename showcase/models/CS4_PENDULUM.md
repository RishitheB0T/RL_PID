# CS4: the inverted pendulum, and why every choice was made

This page explains the fourth process of the showcase: what it is, how the simulation works, and the
reason behind every number. It is written so each choice can be explained to a panel.

Files: the process is `cases/cs4.py`; the agent for the browser is `showcase/models/cs4.json`
(same `rlpid-model/1` format as CS1-3, see `README.md`, plus a `plant` and a `controller` block);
Python reference runs for checking the browser engine are in `showcase/models/ref/cs4.json`.

## 1. The idea in one sentence

Balancing a stick upright on your hand: the stick wants to fall, and your hand has to keep moving
under it. Here the "hand" is a cart on a track, the "stick" is a pole hinged on the cart, and the PID
decides how hard to push the cart.

Why this process: CS1-CS3 are equations on paper. The inverted pendulum is the classic textbook example
of an unstable system that everyone can picture, it is nonlinear (the equations contain sin and cos), and
it looks good in a live demo.

## 2. The pendulum's numbers: the standard benchmark, not our own

| Quantity | Value | Why |
|---|---|---|
| Cart mass | 1.0 kg | Standard cart-pole benchmark (Barto, Sutton & Anderson, 1983) |
| Pole mass | 0.1 kg | same |
| Pole length | 1.0 m (centre of mass at 0.5 m) | same |
| Gravity | 9.8 m/s² | same |
| Largest push | ±10 N | same |
| Sample time | 0.02 s | same |
| Friction | none | same |

These are exactly the numbers of `CartPole-v1` in gymnasium, the library this project already uses for
training. **Why:** we did not invent a pendulum. Anyone can check it against a well-known benchmark.

## 3. How the simulation works

**What is tracked (the state):** cart position x, cart speed v, tilt angle phi and how fast the tilt
changes (w).

**The equations** are the benchmark's own equations of motion (Newton's laws for a cart plus a hinged pole):

```
total = cart mass + pole mass
temp  = (F + pole mass * l * w² * sin(phi)) / total
alpha = (g * sin(phi) - cos(phi) * temp) / (l * (4/3 - pole mass * cos²(phi) / total))   # how the tilt speeds up
acc   = temp - pole mass * l * alpha * cos(phi) / total                                  # how the cart speeds up
```

**Stepping forward in time:** every 0.02 s, the four numbers are moved forward with one **Runge-Kutta
(RK4)** step. In plain words, RK4 looks at the slope at four points inside the time step and averages
them. That makes it much more accurate than the simple "slope × time" (Euler) step, and it is still only
a few lines of code, so the browser version can copy it exactly. A test (`tests/test_cs4.py`) checks
that one RK4 step agrees with 2,000 tiny Euler steps to within 0.000001.

**Is it really unstable?** Yes. Without control, a small tilt grows about 53 times every second
(e^(3.97 t)). A test checks this number against the textbook formula.

## 4. How the controller is connected (kept the same as CS1-CS3)

- **One PID on the tilt angle**, exactly the same PID code as CS1-CS3. **Why:** the project is about
  an RL agent tuning one PID. Reusing it unchanged means the pendulum tests the same method.
- **The tilt is measured in degrees** (0 = upright, + = leaning right). **Why:** degrees are easier to
  read on plots and for an audience.
- **Push direction:** the force on the cart is F = −u. **Why:** to tip the pole to the right, the cart
  has to move left under it (like moving your hand left to tip a broom right). With the minus sign, a
  bigger PID output gives a bigger tilt, which is the direction the PID expects.
- **The agent sees** the same three numbers as in CS1-CS3: the wanted tilt, the tilt now and the tilt
  one sample ago. It picks new gains every 2 samples (0.04 s), as in CS1-CS3 (every 2 samples).
- **The pole has fallen** when the tilt passes 45°. At that point a 10 N push can no longer bring it back,
  so the run stops.
- **No second loop for the cart position.** Because there is no friction, the cart's position never
  affects the tilt, so the cart may roll away. The showcase camera follows it. **Why not add a cart
  loop:** a cart loop would be a second controller, and then it would be unclear which controller
  deserves the credit.

## 5. The test (same shape as CS1-CS3)

Upright for 0.2 s, then the wanted tilt jumps to **5° to the right** and is held for 4 s. It is scored
with the same four numbers as CS1-CS3: overshoot, settling time (2 % band), ISE and IAE.

**Why a lean and not only "stay upright":** the scoring needs a step to measure overshoot and settling.
A lean is a real thing to ask for: a Segway leans forward in order to drive. 5° is small enough to stay
in the realistic range and large enough to make the motor work. Holding a lean means the cart keeps
speeding up, which is fine because the cart position does not affect the tilt.

## 6. The fixed PID it is compared with (the "best fixed PID")

Found the same way as for CS1-CS3: `grid_search.py` tries 68,921 combinations of gains on the test and
keeps the one with the smallest ISE. The result is **Kp = 8.0 N per degree, tau_i = 0.1 s, tau_d = 0.08 s**.

Two limits on the search, both explainable:
- **tau_i starts at 0.1 s, not 0.** With tau_i = 0 the integral gain becomes 100 × Kp, which is not a
  meaningful integral time. Also, the agent's tau_i slider multiplies the anchor's tau_i, so a 0 could
  never move.
- **Kp stops at 8 N/degree.** Above 8, the push already hits the 10 N limit for errors under 1.25°. The
  ISE improved by less than 3 % (checked up to Kp = 12), and with a little sensor noise it got worse. In
  short, the 10 N motor is the real limit, not the gains.

## 7. The RL agent: the same recipe as CS1-CS3

- The reward, the PPO settings and the network (2 × 64 neurons) are unchanged from `improved_v6b`.
- **The gains are anchored on the best fixed PID.** When the agent's sliders are at 0, it is exactly
  the fixed PID. The agent can move Kp between half and double, tau_i between a third and three times,
  and tau_d by ±0.08 s.
- **The checkpoint is chosen on validation tests and never on the final test:** leans of 2.5°, 7.5° and
  4° → 8°. These are the same relative sizes as CS1-CS3 (0.5×, 1.5×, 0.8× → 1.6× the test step).
- 5 training seeds of 1,000,000 steps each, as for CS1-CS3.

### Round 1, `improved_v6b` (trained on the standard pendulum only)
Result: it **ties** the best fixed PID on the test. On average: overshoot 16.1 % vs 15.9 %, settling
0.47 s vs 0.44 s, ISE 1.816 vs 1.816. **Why:** the fixed PID already pushes about as hard as the 10 N
motor allows, so on this one pendulum there is almost nothing left to gain. It was better than the fixed
PID with a 50 % heavier cart (overshoot 21 % vs 35 %).

### Round 2, `improved_v6r` (trained on many different pendulums)
**The idea:** a fixed PID is tuned for one pendulum. The agent's advantage is that it can change its gains
while it runs. So in every training run it gets a **randomly changed pendulum**, and it has to learn
gains that work across all of them. This is the usual way to make a learned controller robust (it is called
*domain randomisation*).

| Changed for every training run | Range | Why this range |
|---|---|---|
| Pole half-length | 0.3 – 0.75 m (nominal 0.5) | −40 % to +50 %: a clearly shorter (faster-falling) or longer pole |
| Pole mass | 0.05 – 0.2 kg (nominal 0.1) | half to double |
| Cart mass | 0.6 – 2.0 kg (nominal 1.0) | −40 % to double, e.g. a load placed on the cart |

The ranges were checked before training: the fixed PID still balances every corner of this range, but it
gets clearly worse there (e.g. 69 % overshoot with a long pole on a heavy cart, and never settling with a
short pole on a light cart). That leaves real room for the agent to adapt. Nothing else changed, and the
final test still uses the standard pendulum.

**Validation for round 2:** the same three validation leans, also run on three changed pendulums that
are not used in any final test. **Why:** otherwise the checkpoint would be chosen only for the standard
pendulum, which is not what this round is meant to improve.

**Results of round 2** (round 4 below supersedes it for the showcase) (5 seeds each; full numbers in `results/cs4_evaluate.txt` and `results/cs4_stress_test.txt`):

| | Best fixed PID | RL round 1 (`v6b`) | RL round 2 (`v6r`) |
|---|---|---|---|
| Standard pendulum: overshoot / settling / ISE | 15.9 % / 0.44 s / 1.816 | 16.1 % / 0.47 s / 1.816 | 16.1 % / 0.58 s / 1.833 |
| 200 random pendulums: median ISE | 2.042 | 2.006 | 2.017 |
| 200 random pendulums: worst 10 % ISE | 3.370 | 2.887 | **2.699** (20 % lower than fixed) |
| 200 random pendulums: worst 10 % overshoot | 50 % | 36 % | **31 %** |
| Pole fell | 0 of 200 | 0 | 0 |
| Never settled within 4 s | 11 of 200 | 18 | 23 |
| Heaviest cart + longest pole (2.0 kg, 0.75 m), ISE | 5.10 | 4.11 | **3.69** (28 % lower) |

**What this means, honestly:**
- On the standard pendulum, no controller can do much better than the fixed PID, because the 10 N
  motor limit is the bottleneck. The agents tie it.
- **When the pendulum is heavier or longer than it was tuned for, the RL agent clearly wins.** The fixed
  PID keeps the same gains and overshoots more and more. The agent sees the response and adjusts. Round 2
  wins most in exactly these cases, which is what training on varied pendulums was meant to achieve.
- When the cart is lighter and the pole shorter than standard, the agents are slightly worse (up to
  about 20 % higher ISE in the lightest, shortest corner), and they more often leave a small wobble just
  outside the 2 % band. That is the price of one agent covering the whole range.

### Rounds 3 and 4, `improved_v7` and `improved_v7b` (the agent also chooses the setpoint weight b)
Every change and its reason is in `CS4_TRAINING_LOG.md`. In short:
- **b, the setpoint weight**, sets how strongly the P part reacts to a change of the wanted tilt
  (P = Kp × (b × wanted − measured)). b = 1 is a normal PID; a smaller b gives a softer first kick.
  On the pendulum, the overshoot comes from that first kick while the motor is already at 10 N.
- **Fairness:** once the agent can choose b, the fair opponent is a fixed PID that also has its best fixed b.
  That is the **best fixed 2-DOF PID** from the same grid search (Kp 8.0, tau_i 3.1 s, tau_d 0.06 s,
  b 0.95). Round 4 starts from exactly that controller, and the showcase compares against it.

**Which agent the showcase uses:** `improved_v7b_seed2`. It is round 4, and seed 2 has the best validation score.
It was chosen by the same rule as before, never on the final test. Its comparison controller in the showcase
is the best fixed 2-DOF PID.

Good things to show live: put a load on the cart or make the pole longer, then ask for a lean. In the
reference scenario (1.8 kg cart, 0.7 m pole), a 5° lean overshoots by 14 % with the agent and by 39 % with
the fixed 2-DOF PID.

## 8. How the comparison is done (`pendulum_stress.py`)

- **Envelope:** a 7 × 7 grid of pole lengths (0.3 – 0.75 m) × cart masses (0.6 – 2.0 kg), with the
  5° test in every cell. Each controller's ISE is compared with the fixed PID's ISE in the same cell.
  (`results/cs4_envelope.png`)
- **Monte Carlo:** 200 random pendulums from the same ranges as training, drawn with their own fixed
  random seed (2026), so they are not the training pendulums. Reported: median and worst-10 % ISE and
  overshoot, how often the pole fell, and how often it never settled. (`results/cs4_stress_test.txt`)
- **Robustness** (`robustness.py cs4`): sensor noise of 0.1° and 0.5°, and the pole mass, pole length
  and cart mass changed one at a time. (`results/cs4_robustness.txt`)

## 9. Disturbances you can try in the showcase

| Name | What happens | In real life |
|---|---|---|
| kick | the tilt jumps by some degrees | someone knocks the pole |
| tap | the tilt starts turning at some °/s | a light tap on the pole |
| load | a steady extra force on the cart (N) | wind, or a slope |
| param | a different pole or cart mass, or pole length | a different pendulum, without retuning |
