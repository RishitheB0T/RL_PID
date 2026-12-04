
## Results on the three unstable processes

All numbers in this section are averages over the five improved_v6b agents (seeds 0–4) unless stated otherwise. Each agent's checkpoint was chosen on the validation tests, never on the final test. CS3 times are in the process's time units (one sample = 1).

### Step test against the targets

![The 0 → 1 step test on the three processes. Blue: the five improved_v6b agents. Orange: the best published tuning rule. Green dashed: the best fixed PID. Red: the authors' agent, from their own result files (CS1, CS3).](figures/three_processes.png){width=100%}

| Process | Controller | Overshoot | Settling (2 %) | ISE | IAE |
|---|---|---|---|---|---|
| **CS1** | best published rule (per metric) | 25.9 % | 1.40 s | 0.131 | 0.288 |
| | authors' agent | 57.8 % | 1.70 s | 0.142 | 0.266 |
| | best fixed PID | 19.9 % | 2.50 s | 0.122 | 0.310 |
| | **improved_v6b** | **19.4 %** | **1.20 s** | **0.112** | **0.204** |
| **CS2** | best published rule (per metric) | 171.4 % | 10.40 s | 2.531 | 2.935 |
| | best fixed PID | 122.6 % | 9.60 s | 1.933 | 2.678 |
| | **improved_v6b** | **92.5 %** | **6.88 s** | **1.332** | **2.070** |
| **CS3** | best published rule (per metric) | 134.4 % | 10.0 | 3.210 | 3.609 |
| | authors' agent | 99.7 % | 58.0 | 11.266 | 17.785 |
| | best fixed PID | 56.7 % | 9.0 | 1.844 | 3.179 |
| | **improved_v6b** | **33.1 %** | **6.2** | **1.174** | **1.727** |

: Step-test results, average of 5 agents (lower is better); CS3 times are in samples

| Process | Target A (rules) | Target B (authors) | Target C (fixed PID) | Seeds passing every target |
|---|---|---|---|---|
| CS1 | met | met | met | 3 of 5 |
| CS2 | met | – | met | **5 of 5** |
| CS3 | met | met | met | **5 of 5** |

: Targets met by improved_v6b

**Every seed (OS % / ts / ISE / IAE):**

| | seed 0 | seed 1 | seed 2 | seed 3 | seed 4 |
|---|---|---|---|---|---|
| CS1 | 19.8 / 1.50 / 0.116 / 0.233 | 17.4 / 1.60 / 0.111 / 0.220 | 15.1 / 0.90 / 0.106 / 0.164 | 19.1 / 0.90 / 0.110 / 0.184 | 25.6 / 1.10 / 0.119 / 0.218 |
| CS2 | 87.6 / 7.90 / 1.407 / 2.240 | 120.5 / 5.80 / 1.545 / 2.062 | 78.9 / 7.90 / 1.183 / 1.988 | 83.2 / 5.70 / 1.214 / 1.960 | 92.5 / 7.10 / 1.311 / 2.100 |
| CS3 | 36.4 / 6.00 / 1.196 / 1.742 | 32.0 / 8.00 / 1.188 / 1.759 | 32.1 / 5.00 / 1.136 / 1.599 | 25.1 / 7.00 / 1.122 / 1.721 | 39.8 / 5.00 / 1.228 / 1.815 |

: Step-test results of every improved_v6b agent (overshoot % / settling / ISE / IAE)

The two CS1 seeds that fail (0 and 1) miss only one target: they settle in 1.50 s and 1.60 s against 1.40 s for the Kaya IST²E PI rule. Their overshoot, ISE and IAE beat every target.

#### Improvement over the earlier versions and over the base paper

| Process | Earlier best (average) | improved_v6b (average) |
|---|---|---|
| CS1 | improved_v4n2: 32.0 % / 1.37 s / 0.127 / 0.256 | 19.4 % / 1.20 s / 0.112 / 0.204, better on all four |
| CS2 | improved_v5: 103.4 % / 7.37 s / 1.795 / 2.763 | 92.5 % / 6.88 s / 1.332 / 2.070, better on all four |
| CS3 | authors' agent: 99.7 % / 58.0 / 11.266 / 17.785 | 33.1 % / 6.2 / 1.174 / 1.727 |

: Improvement over the earlier best version on each process

![How many times lower each metric is than the 2022 paper's agent (paper's value ÷ our 5-seed average). On the hard process CS3 the settling time, ISE and IAE are 9–10 times lower.](figures/times_better.png){width=80%}

### What the agent actually does

A fixed PID uses the same gains throughout the response. The agent re-chooses them every two samples. Plotting the gains it chooses during the step test, divided by the anchor PID it started from, shows what it learned:

- **It mostly changes the integral time τi.** Kp stays within about 0.75–1.1 times the fixed value.
- **CS1:** τi is about twice the fixed value (a weak integral) while the output rises quickly, then about a third (a strong integral) as the output approaches the setpoint.
- **CS2:** τi is high at first and settles at about 1.4 times the fixed value.
- **CS3:** τi swings between a third and three times the fixed value around the jump, and Kp is about 15 % lower.

This is a *gain schedule* within one response, something a fixed PID cannot do. It is the reason the agent can beat the best fixed PID even though that PID was tuned on this very test.

![Gains chosen by the agents during the step test. Bottom row: the gains divided by the fixed PID the agent started from.](figures/gain_schedule.png){width=80%}

### Robustness: noise and model mismatch

The agents were tested, with no retraining, under sensor noise (σ = 0.01 and 0.05, 10 noise seeds each) and under changes to the process (CS1/CS3: unstable pole ±20 %, gain ±20 %; CS2: dead time 0.3 s or 0.5 s, gain ±20 %). The table gives ISE (group averages).

| CS1 | nominal | noise 0.01 | noise 0.05 | pole −20 % | pole +20 % | K = 0.8 | K = 1.2 |
|---|---|---|---|---|---|---|---|
| improved_v6b | **0.112** | **0.116** | 0.188 | **0.110** | **0.115** | **0.121** | **0.117** |
| improved_v4n2 | 0.127 | 0.131 | 0.201 | 0.124 | 0.131 | 0.144 | 0.120 |
| Kaya 2017 PI (ISTE) | 0.131 | 0.134 | **0.184** | 0.125 | 0.137 | 0.150 | 0.124 |
| Best fixed PID | 0.122 | 0.126 | 0.199 | 0.118 | 0.127 | 0.130 | 0.130 |

: Robustness of CS1: ISE under noise and model mismatch

| CS2 | nominal | noise 0.01 | noise 0.05 | delay 0.3 s | delay 0.5 s | K = 0.8 | K = 1.2 |
|---|---|---|---|---|---|---|---|
| improved_v6b | **1.332** | **1.329** | **1.389** | **1.120** | 6.579 | **1.937** | 3.430 |
| improved_v5 | 1.795 | 1.801 | 1.882 | 1.476 | **3.841** | 2.464 | **2.474** |
| Kaya 2017 PID (IST²E) | 2.531 | 2.538 | 2.689 | 1.221 | 3554.9 | 2.584 | 2664.2 |
| Best fixed PID | 1.933 | 1.949 | 2.133 | 1.408 | 4.726 | 2.725 | 427.8 |

: Robustness of CS2: ISE under noise, dead-time and gain changes

| CS3 | nominal | noise 0.01 | noise 0.05 | pole −20 % | pole +20 % | K = 0.8 | K = 1.2 |
|---|---|---|---|---|---|---|---|
| improved_v6b | **1.174** | **1.235** | **2.635** | **1.126** | **1.239** | **1.454** | 1.464 |
| improved_v6 | 1.383 | 1.437 | 2.638 | 1.290 | 1.502 | 2.101 | **1.200** |
| Kaya 2017 PI (IST²E) | 3.210 | 3.474 | 8.309 | 3.060 | 3.376 | 2.018 | 314.6 |
| Best fixed PID | 1.844 | 1.934 | 3.687 | 1.645 | 2.097 | 2.130 | 2.468 |

: Robustness of CS3: ISE under noise and model mismatch

- No controller ran away in any scenario.
- improved_v6b has the lowest ISE among the fixed controllers in 6 of 7 CS1 scenarios and 7 of 7 CS3 scenarios.
- On CS2 it is weaker with the longer dead time (0.5 s) and with K = 1.2, where improved_v5 does better. The published rule and the fixed PID do much worse in those two scenarios: the rule oscillates without settling, and the fixed PID does not settle at K = 1.2.
- With sensor noise, the 2 % settling time of almost every controller goes to the end of the test, because noise of 0.01 against a band of 0.02 keeps knocking the output out of the band. ISE is the more useful measure there.

### Tests the agents never trained on

**Load disturbance.** A constant extra input of 20 % of the steady-state control input was added 100 samples after the step. Values are measured after the disturbance (peak deviation / recovery time / IAE).

| | CS1 | CS2 | CS3 |
|---|---|---|---|
| improved_v6b | 0.021 / 0.14 s / **0.011** | 0.166 / 3.74 s / 0.303 | 0.079 / 6.2 / 0.385 |
| best published rule | 0.024 / 0.30 s / 0.017 | 0.174 / 4.50 s / 0.237 | 0.076 / 3.0 / 0.130 |
| best fixed PID | 0.021 / 0.10 s / 0.022 | 0.161 / 2.90 s / 0.256 | 0.076 / 4.0 / 0.234 |

: Load-disturbance test (peak deviation / recovery time / IAE)

**New setpoint changes** (ISE of the last step, improved_v6b / best fixed PID):

| | 0 → 0.25 | 0 → 1.9 | 1.5 → 0.5 (down) |
|---|---|---|---|
| CS1 | 0.007 / 0.008 | **0.399** / 0.441 | 0.135 / 0.122 |
| CS2 | 0.139 / 0.121 | **3.611** / 6.978 | 3.029 / 1.934 |
| CS3 | **0.095** / 0.115 | **4.173** / 6.582 | 2.007 / 1.844 |

: New setpoint changes: ISE of the last step (improved_v6b / best fixed PID)

What these show:

- **Large steps:** the agents are clearly best on the large step (0 → 1.9) on all three processes.
- **Small steps:** as good as or better than the fixed PID, except on CS2.
- **Steps down:** worse than the best fixed PID on all three processes. Training did include downward changes (random setpoints), but all three validation tests that choose the checkpoint are upward steps.
- **Disturbances:** never seen in training. On CS1 the agents reject the disturbance best, on CS2 they are in between, and on CS3 they recover more slowly (6.2 against 3–4 time units).

### Control effort

Better tracking is only useful if it does not wear out the actuator. We measured the total variation of the control input, Σ|u[k] − u[k−1]|, and its peak.

| TV nominal / TV with noise 0.01 / peak \|u\| | improved_v6b | Best fixed PID | Best published rule |
|---|---|---|---|
| CS1 | 23.9 / 67.8 / 10.6 | 24.6 / 71.9 / 11.4 | **20.6 / 52.1 / 9.2** |
| CS2 | **17.1 / 49.5 / 3.4** | 27.2 / 66.8 / 4.0 | 34.1 / 60.1 / 5.6 |
| CS3 | **135.4 / 395.4 / 44.5** | 190.7 / 554.9 / 53.8 | 508.3 / 1204.8 / 88.1 |

: Control effort: total variation of u and its peak

The agent moves the actuator less than the best fixed PID on all three processes, and less than the published rules on CS2 and CS3. On CS1 the Kaya PI moves less, but tracks worse.

### Stress test: operating envelope and Monte Carlo

**Operating envelope.** A 9 × 9 grid of process changes with the step test in every cell: for CS1 and CS3 the unstable pole and the gain each from 0.6 to 1.4 times nominal; for CS2 the dead time from 0.2 to 0.6 s and the gain from 0.6 to 1.4 times. A cell counts as working if the run completes and settles inside the 2 % band.

| Cells that work (of 81) | improved_v6b, per seed (all 5 seeds at once) | Best fixed PID | Best published rule |
|---|---|---|---|
| CS1 | 81 (81) | 81 | 81 |
| CS2 | 42.2 (32) | 39 | 42 |
| CS3 | 71.2 (63) | 72 | 54 |

: Operating envelope: cells (of 81) where each controller works

Per seed, the envelope is about as large as the best fixed PID's, and on CS3 clearly larger than the published rule's. Inside the envelope the agent is better: among the cells where both work, its ISE is lower than the best fixed PID's in 81 of 81 (CS1), 26 of 27 (CS2) and 54 of 63 (CS3) cells, **161 of 171 in total**, and lower than the best rule's in 64 of 81, 18 of 28 and 36 of 54.

![Operating envelope: where each controller works on a 9 × 9 grid of process changes.](figures/operating_envelope.png){width=60%}

**Monte Carlo.** 200 random processes, with every parameter changed by up to ±20 % (CS2 dead time 0.3, 0.4 or 0.5 s) and sensor noise 0.01.

| ISE median / 90th percentile (ran away, never settled) | improved_v6b | Best fixed PID | Best published rule |
|---|---|---|---|
| CS1 | **0.118 / 0.126** (0, 17) | 0.128 / 0.135 (0, 18) | 0.132 / 0.147 (0, 8) |
| CS2 | **1.626 / 17.3** (0, 56) | 3.098 / 411.4 (0, 96) | 8.649 / 12328 (1, 111) |
| CS3 | **1.287 / 1.532** (0, 36) | 2.091 / 2.418 (0, 63) | 4.000 / 269.0 (0, 114) |

: Monte Carlo study over 200 random processes

Under realistic uncertainty the agent has the lowest median *and* the lowest 90th-percentile ISE on all three processes. It never ran away, and it had the fewest never-settled runs on CS2 and CS3.

![Monte Carlo study: ISE of each controller over 200 random processes.](figures/monte_carlo.png){width=100%}
