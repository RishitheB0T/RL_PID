# CS4 pendulum: training log (every change to the RL training, and why)

Each round lists what changed from the round before, why, and what came out. Everything that is not
listed stayed the same as CS1-CS3: the PPO settings (Stable-Baselines3 defaults: 2 hidden layers of 64,
tanh, learning rate 3e-4, 2048 steps per update, batch 64, 10 epochs, gamma 0.99), the reward
(`reward_overshoot` + band bonus), 1,000,000 steps, 5 seeds, and the checkpoint chosen on validation tests
(never on the final test). The final test is always the standard pendulum, leaning 0 -> 5 degrees.

| Round | Version | What changed | Why |
|---|---|---|---|
| 1 | `improved_v6b` | Nothing: the CS1-CS3 recipe applied to the pendulum | Test whether the existing method works on a new, nonlinear process |
| 2 | `improved_v6r` | Every training run uses a randomly changed pendulum (pole length 0.3-0.75 m, pole mass 0.05-0.2 kg, cart mass 0.6-2.0 kg). Validation also uses 3 changed pendulums | Round 1 tied the fixed PID: on one pendulum, the 10 N motor limit leaves no room. The agent's advantage is that it adapts, so it has to train on pendulums that need adapting ("domain randomisation") |
| 3 | `improved_v7` | (a) The agent gets a 4th output, the **setpoint weight b** (0 to 1) of the PID. (b) Its starting value is b = 1, so the untrained agent is still exactly the fixed PID | Rounds 1-2 tied on the standard pendulum. The overshoot there comes from the P term reacting fully to the setpoint jump while the motor is already at its limit. A smaller b softens that first reaction. A fixed check showed it works: b = 0.8 cuts the fixed PID's overshoot from 15.9 % to 4.6 %. b does not change how the PID rejects disturbances, so it is safe. The firmware already supports b (the same mapping as `improved_v3`). Starting at b = 1 keeps the project's rule that training starts from the best fixed PID |

| 4 | `improved_v7b` | The starting point (anchor) is the **best fixed 2-DOF PID** (the best fixed PID that also has a fixed b: Kp 8.0, tau_i 3.1 s, tau_d 0.06 s, b 0.95, from the same grid search) instead of the best fixed PID with b = 1 | Round 3 showed the agent could not reach the region where a fixed b works best: that needs tau_i near 3 s, outside the 0.03-0.3 s it could reach around the old anchor. Since the agent now controls b as well, the fair starting point (and the fair opponent) is the best fixed controller of the same form |

## Results per round (standard pendulum, 0 -> 5 degrees, mean of 5 seeds)

| | Overshoot | Settling | ISE | IAE |
|---|---|---|---|---|
| Best fixed PID (b = 1) | 15.9 % | 0.44 s | 1.816 | 0.600 |
| Best fixed 2-DOF PID (b = 0.95) | 4.8 % | 0.20 s | 1.733 | 0.460 |
| Round 1 `improved_v6b` | 16.1 % | 0.47 s | 1.816 | 0.604 |
| Round 2 `improved_v6r` | 16.1 % | 0.58 s | 1.833 | 0.628 |
| Round 3 `improved_v7` | 12.1 % | 0.52 s | 1.830 | 0.604 |

| Round 4 `improved_v7b` | **3.1 %** | 0.25 s | 1.757 | 0.548 |
| Round 4, showcase agent (seed 2) | 0.0 % | 0.32 s | 1.812 | 0.622 |

## Different pendulums (`pendulum_stress.py`, 200 random pendulums + a 7 x 7 grid)

| | median ISE | worst 10 % ISE | median overshoot | worst 10 % overshoot | fell | never settled |
|---|---|---|---|---|---|---|
| Best fixed PID | 2.042 | 3.370 | 25.0 % | 50.0 % | 0 | 11 |
| Best fixed 2-DOF PID | 1.940 | 2.689 | 14.7 % | 32.7 % | 0 | 3 |
| Round 2 `improved_v6r` | 2.017 | 2.699 | 17.8 % | 30.6 % | 0 | 23 |
| Round 3 `improved_v7` | 1.995 | **2.548** | 14.7 % | **25.7 %** | 0 | 14 |
| Round 4 `improved_v7b` | **1.932** | 2.605 | **7.4 %** | 30.0 % | 0 | 6 |

Grid (49 pendulums): round 4 has a lower ISE than the best fixed PID in **49 of 49** cells (10 % lower on
average). Against the best fixed 2-DOF PID it ties on ISE: it is better in 22 of 49 cells, by up to 9 % on heavy
carts with long poles, and worse by up to 8 % on light carts with short poles.

## The honest summary for the viva

- **Against the normal fixed PID (b = 1), the final agent wins clearly everywhere.** On the standard
  pendulum it has 3 % overshoot instead of 16 % and settles in 0.25 s instead of 0.44 s, with lower ISE and IAE.
  On 200 random pendulums it has half the median overshoot (7 % vs 25 %), and its ISE is lower on all 49 grid
  pendulums.
- **Against the fairest opponent, a fixed PID with its own best fixed setpoint weight**, the agent halves the
  typical overshoot (7.4 % vs 14.7 %) and is better on heavy carts with long poles. The tracking error (ISE)
  is a tie, and on the standard pendulum the fixed 2-DOF PID settles a little faster.
- **Why the ISE cannot improve much:** the cart's motor is limited to 10 N, and every good controller already
  uses all of it during the step. No tuning can beat a physical limit. What tuning can still change is how
  smoothly the pole arrives (overshoot), and how well the controller copes with a pendulum it was not tuned for.
- **Stopping point:** 4 rounds of 5 x 1,000,000 steps. Further rounds would only chase the small ISE gap that
  the 10 N limit caps.
