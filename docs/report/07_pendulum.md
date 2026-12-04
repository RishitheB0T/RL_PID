
## Case study 4: the inverted pendulum on a cart

CS1–CS3 are transfer functions on paper. The inverted pendulum is the classic textbook example of an unstable system that everyone can picture; it is nonlinear, and it makes a convincing live demonstration. Its model was derived in Section 4.3.4. This section covers the test, the training rounds and the results.

### The test and the baseline

**The test.** The pendulum is held upright for 0.2 s, then the wanted tilt jumps to **5° to the right** and is held for 4 s. It is scored with the same four metrics as CS1–CS3.

**Why a lean, not only "stay upright".** The scoring needs a step to measure overshoot and settling. A lean is also a real request: a self-balancing vehicle leans forward in order to drive. 5° is small enough to stay realistic and large enough to make the motor work.

**The best fixed PID** was found with the same grid search (68,921 gain sets): **Kp = 8.0 N/degree, τi = 0.1 s, τd = 0.08 s**, giving 15.9 % / 0.44 s / ISE 1.816 / IAE 0.600. Two limits on the grid were deliberate:

- **τi starts at 0.1 s, not 0.** With τi = 0 the integral gain becomes 100 × Kp, which is not a meaningful integral time. Also, the agent's τi slider *multiplies* the anchor's τi, so an anchor of 0 could never move.
- **Kp stops at 8 N/degree.** Above 8, the push already reaches the 10 N limit for errors under 1.25°. We checked up to Kp = 12: ISE improved by less than 3 %, and with a little sensor noise it got worse. The 10 N motor, not the gains, is the real limit.

### Round 1: the CS1–CS3 recipe unchanged (improved_v6b)

**Why.** To test whether the existing method carries over to a new, nonlinear process without changes. The reward, PPO settings, network, 1,000,000 steps and 5 seeds were all unchanged; the validation leans were 2.5°, 7.5° and 4° → 8°, the same relative sizes as CS1–CS3.

**Result.** The agent **ties** the best fixed PID: 16.1 % / 0.47 s / 1.816 against 15.9 % / 0.44 s / 1.816. The fixed PID already pushes about as hard as the 10 N motor allows, so on this one pendulum there is almost nothing left to gain. The agent was already better with a 50 % heavier cart (21 % against 35 % overshoot), which suggested the next step.

### Round 2: training on many different pendulums (improved_v6r)

**Idea.** A fixed PID is tuned for one pendulum. The agent's advantage is that it can change its gains while it runs. So in every training episode it gets a **randomly changed pendulum** and must learn gains that work across all of them. This is a standard way to make a learned controller robust, called *domain randomisation*.

| Changed for every training run | Range | Why this range |
|---|---|---|
| Pole half-length | 0.3–0.75 m (nominal 0.5) | −40 % to +50 %: a clearly shorter (faster-falling) or longer pole |
| Pole mass | 0.05–0.2 kg (nominal 0.1) | half to double |
| Cart mass | 0.6–2.0 kg (nominal 1.0) | −40 % to double, e.g. a load placed on the cart |

: Pendulum parameters randomised in training (improved_v6r and later)

The ranges were checked before training: the fixed PID still balances every corner of this range but gets clearly worse there (for example 69 % overshoot with a long pole on a heavy cart, and never settling with a short pole on a light cart). That leaves real room for adaptation. The validation tests were also run on three changed pendulums (not used in any final test), so that the checkpoint is chosen for the goal of this round.

**Result.** On the standard pendulum it still ties (16.1 % / 0.58 s / 1.833). Across 200 random pendulums its worst-10 % ISE is 2.699 against 3.370 for the fixed PID (20 % lower), and on the heaviest cart with the longest pole its ISE is 3.69 against 5.10 (28 % lower). On the lightest, shortest pendulums it is slightly worse (up to about 20 % higher ISE), the price of one agent covering the whole range.

### Round 3: letting the agent choose the setpoint weight b (improved_v7)

**Observation.** On the standard pendulum the overshoot comes from the P term reacting fully to the setpoint jump while the motor is already at its limit.

**Check before training.** In a fixed PID, b = 0.8 cuts the overshoot from 15.9 % to 4.6 %. b does not change disturbance rejection, so it is safe to give to the agent, and the firmware already supported it (from improved_v3).

**Change.** A fourth output, b = (a₄ + 1)/2 (0 to 1), with a starting value of b = 1, so the untrained agent is still exactly the best fixed PID.

**Result.** 12.1 % / 0.52 s / 1.830: better overshoot, but the agents could not reach the region where a fixed b works best. That region needs τi near 3 s, outside the 0.03–0.3 s reachable around the old anchor (τi₀ = 0.1 s, ×⅓ to ×3).

### Round 4: anchor on the best fixed 2-DOF PID (improved_v7b)

**Change.** The anchor becomes the **best fixed 2-DOF PID** from the same grid search: Kp 8.0, τi 3.1 s, τd 0.06 s, b 0.95.

**Why, and why this is fair.** Once the agent controls b, the fair starting point *and* the fair opponent is the best fixed controller of the same form, a PID with its own best fixed b. That opponent is much stronger than the ordinary fixed PID (4.8 % overshoot instead of 15.9 %).

**Showcase agent.** Seed 2 (`improved_v7b_seed2`), chosen because it has the best *validation* score, by the same rule as before and never on the final test.

### Results

**Standard pendulum, 0 → 5°, mean of 5 seeds:**

| | Overshoot | Settling | ISE | IAE |
|---|---|---|---|---|
| Best fixed PID (b = 1) | 15.9 % | 0.44 s | 1.816 | 0.600 |
| Best fixed 2-DOF PID (b = 0.95) | 4.8 % | **0.20 s** | **1.733** | **0.460** |
| Round 1 improved_v6b | 16.1 % | 0.47 s | 1.816 | 0.604 |
| Round 2 improved_v6r | 16.1 % | 0.58 s | 1.833 | 0.628 |
| Round 3 improved_v7 | 12.1 % | 0.52 s | 1.830 | 0.604 |
| **Round 4 improved_v7b** | **3.1 %** | 0.25 s | 1.757 | 0.548 |
| Round 4, showcase agent (seed 2) | 0.0 % | 0.32 s | 1.812 | 0.622 |

: Pendulum step test (0 → 5°), mean of 5 agents

**200 random pendulums** (drawn with their own random seed, so they are not the training pendulums), with a 7 × 7 grid of pole lengths × cart masses:

| | median ISE | worst 10 % ISE | median overshoot | worst 10 % overshoot | fell | never settled |
|---|---|---|---|---|---|---|
| Best fixed PID | 2.042 | 3.370 | 25.0 % | 50.0 % | 0 | 11 |
| Best fixed 2-DOF PID | 1.940 | 2.689 | 14.7 % | 32.7 % | 0 | 3 |
| Round 2 improved_v6r | 2.017 | 2.699 | 17.8 % | 30.6 % | 0 | 23 |
| Round 3 improved_v7 | 1.995 | **2.548** | 14.7 % | **25.7 %** | 0 | 14 |
| **Round 4 improved_v7b** | **1.932** | 2.605 | **7.4 %** | 30.0 % | 0 | 6 |

: Pendulum results over 200 random pendulums

On the 7 × 7 grid (49 pendulums), improved_v7b has a lower ISE than the best fixed PID in **49 of 49** cells (10 % lower on average). Against the best fixed 2-DOF PID it ties on ISE: better in 22 of 49 cells, by up to 9 % on heavy carts with long poles, and worse by up to 8 % on light carts with short poles. In the showcase's reference case (1.8 kg cart, 0.7 m pole), a 5° lean overshoots by 14.2 % with the agent and 38.4 % with the fixed 2-DOF PID.

![Pendulum operating envelope: ISE of each controller relative to the fixed PID across pole length and cart mass.](figures/cs4_envelope.png){width=100%}

### Honest summary

- **Against the ordinary fixed PID (b = 1), the final agent wins clearly everywhere:** 3 % overshoot instead of 16 %, settling in 0.25 s instead of 0.44 s, lower ISE and IAE on the standard pendulum, half the median overshoot on 200 random pendulums (7 % vs 25 %), and a lower ISE on all 49 grid pendulums.
- **Against the fairest opponent, the fixed 2-DOF PID**, the agent halves the typical overshoot (7.4 % vs 14.7 %) and is better on heavy carts with long poles. ISE is a tie, and on the standard pendulum the 2-DOF PID settles a little faster.
- **Why ISE cannot improve much:** every good controller already uses the full 10 N during the step. No tuning can beat a physical limit. What tuning can still change is how smoothly the pole arrives and how well the controller copes with a pendulum it was not tuned for.
- **Stopping point:** four rounds of 5 × 1,000,000 steps. Further rounds would only chase the small ISE gap that the 10 N limit caps.
