
# Method: the controller, the learning problem and the scoring

This chapter describes the parts that stayed the same through the whole project: the PID implementation, the training environment, the PPO settings, the step test and the baselines. Chapter 5 then describes the parts that were changed, one decision at a time.

![The RL-tuned PID loop. Every two samples the agent looks at the setpoint and the last two measurements and chooses new PID gains; every sample the PID computes the control input with the gains it currently has.](figures/loop_diagram.png){width=95%}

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

## The training environment

The environment (`core/env.py`) is a standard gymnasium environment [6]. One class serves every case study: the process and all its numbers come from the case file (`cases/cs1.py` … `cases/cs4.py`), so adding a new process does not touch the learning code.

| Element | Setting | Reason |
|---|---|---|
| **Observation** | setpoint now, measured output now, measured output one sample ago | As in the base paper. Two outputs let the network infer the direction and speed of the response. |
| **Action** | 3 numbers ("sliders") in [−1, +1], stretched into Kp, τi, τd (a 4th slider for b where used) | Bounded actions are standard for PPO. The mapping from sliders to gains is part of each version (Chapter 5). |
| **Action repeat** | new gains every 2 samples (0.2 s for CS1/CS2, 2 time units for CS3, 0.04 s for CS4) | As in the base paper; it also halves the number of decisions the network must make. |
| **Training episode** | 1 s (10 samples) at setpoint 0, then 3 random setpoints in [0, 2], each held for 200 samples (pendulum: random tilts in [−10°, +10°]) | Random setpoints force the agent to learn a general policy, not memorise one step. |
| **Run-away** | the run stops when \|y\| > 100 (CS3: 50, the authors' early-stopping limit; CS4: tilt beyond 45°) | Beyond this point the process is lost. |
| **Sensor noise** (tests only) | added to what the controller *sees*; scores always use the true output | Noise should affect the controller's decisions, not the scoring. |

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

**Decision: keep the Stable-Baselines3 defaults.** The authors' code uses them, so the effect of each of my changes can be attributed to that change and not to different hyperparameters. It also avoids the risk of tuning the RL algorithm on the test, which would make the comparison unfair.

**Decision: several seeds per version, and report the average.** RL training is random: the same settings can give a good agent with one random seed and a poor one with another (Section 5.2 shows a dramatic example). Every result in this report is the average of all trained seeds, never the best seed.

## The step test and the four metrics

Every controller is scored on the same step test: one second (10 samples) at setpoint 0, then setpoint 1 held for 20 s (200 samples). For the pendulum the step is from upright to a 5° lean, held for 4 s.

| Metric | Definition | Plain meaning |
|---|---|---|
| **Overshoot** | (peak − setpoint)/step size × 100 % | how far the output went past the new setpoint |
| **Settling time** | time after the step until the output stays within ±2 % of the step size for good | how long until the response is "done" |
| **ISE** | Σ e²·Δt from the step onwards | total squared error; punishes large errors heavily |
| **IAE** | Σ \|e\|·Δt from the step onwards | the total area between the output and the setpoint |

Lower is better for all four. One detail matters when reading the numbers: the first sample after the step is still at 0 for *every* controller, because the process cannot react before it receives an input. So ISE ≥ 0.1, IAE ≥ 0.1 and settling time ≥ 0.1 s on CS1 for any controller. A value of 0.100 is therefore the lowest possible.

## Baselines and targets

**Decision: compare with the strongest fair opponents I could find, not with a weak classical controller.** Beating a poorly tuned PI is easy and proves little. I used four kinds of baseline:

1. **The authors' trained agent**, scored from the authors' own result files with my scoring code (CS1 and CS3).
2. **The published tuning rules for unstable processes** of Kaya (2017) [3]: four rules (PI and PID, each optimal for ISTE or IST²E). For the rules, the dead time is taken as θ = dead time + Δt/2, the usual allowance for the sample-and-hold. For CS1 θ/T = 0.05 is below the rules' valid range (0.1–0.9), so 0.1 was used; for CS3, K = c·T = 0.0765, T = 3.1 and θ = 0.5.
3. **The best fixed PID**, found by `grid_search.py`: 41 × 41 × 41 = 68,921 combinations of Kp, τi and τd, each simulated on the step test, keeping the smallest ISE. This is the best that *any* constant-gain PID of this structure can do on this test. It is tuned on the very test it is scored on, which the RL agents never see, so it is deliberately a demanding opponent.
4. **The best fixed 2-DOF PID**, from the same grid search repeated for 21 values of the setpoint weight b (0 to 1). It is reported as a side reference for CS1–CS3 and becomes the main opponent for the pendulum, where the agent also chooses b.

| Process | Best fixed PID (Kp / τi / τd) | Its step test (OS / ts / ISE / IAE) | Best fixed 2-DOF PID |
|---|---|---|---|
| CS1 | 10.5 / 1.15 / 0 | 19.9 % / 2.50 s / 0.122 / 0.310 | Kp 10.5, τi 1.80, b 0.85: 0.1 % / 0.10 s / 0.100 / 0.101 |
| CS2 | 2.375 / 2.4 / 0.275 | 122.6 % / 9.60 s / 1.933 / 2.678 | Kp 2.38, τi 8.0, τd 0.2, b 0.50: 15.5 % / 4.70 s / 0.696 / 1.038 |
| CS3 | 42.5 / 3.75 / 0.15 | 56.7 % / 9.0 / 1.844 / 3.179 | Kp 47.5, τi 8.0, b 0.60: 0.3 % / 1.0 / 1.000 / 1.004 |
| CS4 | 8.0 / 0.1 / 0.08 | 15.9 % / 0.44 s / 1.816 / 0.600 | Kp 8.0, τi 3.1, τd 0.06, b 0.95: 4.8 % / 0.20 s / 1.733 / 0.460 |

## Software and tooling

| Item | Choice | Reason |
|---|---|---|
| Language | Python 3.14 (numpy, gymnasium, Stable-Baselines3, matplotlib) | Standard RL stack, same as the authors |
| Structure | `core/` (PID, environment, versions, tools, rules, validation), `cases/` (one file per process), one script per experiment | Each process is one file; each reward version is one line in one table (`core/versions.py`), so every version can be re-run exactly |
| Results | every script writes its table to `results/*.txt` and its plot to `results/*.png` | Every number in this report can be traced to a file |
| Automatic tests | 35 unit tests in `tests/` | Checks measured results, models, tuning rules, the validation logic, and that C = Python |
| Embedded | C (no operating system), arm-none-eabi-gcc 13.3, STM32CubeF4 1.28.3 | Standard toolchain for the STM32F4 |
| Showcase | plain JavaScript and HTML canvas, no libraries | Every line can be read and explained; runs offline in any browser |

## Differences between the paper and the authors' code

While reproducing the paper I compared its text with the authors' published code and found three differences. In each case I followed the code, because the code produced the published results.

1. **Network size.** The paper's table lists 3 hidden layers and batch size 256; the code uses 2 layers of 64 and batch size 64 (the Stable-Baselines3 defaults).
2. **CS3 direct term.** The code leaves out the direct term D·u of CS3 (Section 3.3).
3. **Classical PID.** The paper reports a classical PID with 71.08 % overshoot and 3.10 s settling on CS1. There is no classical PID in the code, and I could not reproduce these numbers. I therefore used the published tuning rules and the grid-search PID as baselines instead.
