
# Work Done

## Improving the agent step by step

This section follows the project in the order the work was done: for each step, the problem we saw, the change we made, the alternatives and the measured result. All versions are kept in one table in `core/versions.py`, so each can be re-trained exactly. The four steps were: (1) reproduce the paper on CS1; (2) redesign the reward and gain ranges on CS1; (3) move to CS2; (4) one method for three processes with targets fixed before training. The later work (results, pendulum, microcontroller, showcase) is in Sections 5.2 to 5.5. Each fix came from a measured problem; the final method is called improved_v6b.

| Stage | What we saw | What we did |
|---|---|---|
| 1. First reward | The agent learned to crash the process on purpose to escape penalties | Crashing now costs the worst possible score |
| 2. Safer reward | Stable, but slow; the integral time sat at its upper limit | Added an overshoot penalty and narrowed the τi range |
| 3. Harder processes | Ranges made for the easy process gave no stable controller on the medium one | Chose gain ranges separately for each process |
| 4. Final method | Agents drifted away from good gains while exploring | Start from a good PID, explore gently, keep the best checkpoint |

: Problems met during training and how each was solved

### Step 1: reproducing the paper (version "paper")

**What we did.** We trained the agent with the authors' reward (−min(0.01·e², 5) plus the in-band bonus), their crash penalty of −20, their gain ranges (Kp 0–20, τi 0–2, τd 0–2) and 500,000 steps, for three seeds.

**Result (3-seed average): 55.4 % overshoot, 2.23 s settling, ISE 0.143, IAE 0.291**, against the authors' 57.8 % / 1.70 s / 0.142 / 0.266. The trained agents behave like the authors' agent: they choose a high Kp and produce a large first-sample spike in u. The reproduction was considered successful, and it gave a baseline trained under identical conditions to every later version.

**What we learned from it.** The authors' error penalty is tiny: an error of 0.5 costs only 0.0025 per sample, and the cap of 5 is never reached in normal operation. Overshoot therefore costs the agent almost nothing, which explains its large overshoot.

### Step 2: redesigning the reward on CS1

#### improved: a much larger error penalty

**Change.** Error penalty 10·e² (1,000 times larger), cap raised from 5 to 5,000.

**Reason.** Make tracking errors, and so overshoot, actually matter to the agent.

**Result.** Seeds 0 and 1 became good (33.9 % and 13.7 % overshoot). **Seed 2 learned to crash on purpose**: its training episodes lasted only 4.9 moves on average, and its test output ran away (10,037.5 % overshoot).

**Why it crashed.** With a large penalty per sample and only −20 for crashing, ending the episode early is cheaper than staying alive with any error. The agent found this loophole. (An earlier try with the larger penalty but the old cap of 5 showed the same behaviour: average episode length 4.52 moves.)

#### improved_v2: closing the crash loophole

**Change.** Crashing now costs the worst possible penalty (−5,000) for every remaining step of the episode.

**Alternatives considered.** A fixed larger crash penalty; ending the episode without a penalty. Both still leave a case where crashing early is cheaper than surviving. Charging the worst-case penalty for every remaining step makes crashing always the worst outcome, whatever the agent's error.

**Result.** No seed collapsed. Average 13.7 % / 3.43 s / 0.113 / 0.318: low overshoot, but slow settling. All three agents pushed τi to the top of its range (2.0), meaning a weak integral action.

#### improved_v3: letting the agent choose the setpoint weight b

**Change.** A fourth slider for the setpoint weight b (0–1).

**Reason.** A smaller b gives a softer first push and therefore less overshoot.

**Result.** Seeds were inconsistent: 13.5 % / 3.80 s / 0.175 / 0.491 on average, and one seed oscillated under model mismatch (K = 1.2). The idea was set aside for CS1–CS3 and came back later for the pendulum, where it worked (Section 5.3).

#### improved_v4: penalising overshoot directly

**Change.** v2 plus an extra term 100·ov², where ov is how far the output is past the setpoint in the direction of the last setpoint change.

**Reason.** The squared-error penalty treats an error below and above the setpoint the same way. Overshoot is what the authors' agent did worst, so we punished it specifically.

**Result (1 seed).** 16.0 % / 3.70 s / 0.123 / 0.378. Overshoot under control, but settling was still slow, and τi was again at the top of its range.

#### improved_v4n and v4n2: fixing the gain ranges with a fixed-gain check

**Observation.** All v2 agents and two of the three v3 agents pinned τi at its upper limit of 2.0. The agent was choosing the weakest integral action it could, and the result settled slowly.

**Change (v4n).** Narrower ranges: τi 0.05–1.0, τd 0–0.2.

**Result (v4n).** 21.8 % / 2.13 s / 0.123 / 0.289: beats the authors on 2 of 4 metrics. The agents now pinned τi near 1.0.

**Fixed-gain check.** Instead of guessing, we ran fixed PIDs over a grid of gains to see *which region* of gains could beat the authors on all four metrics. With τi = 1.0 the response never settles within 1.70 s. With τi = 0.5 and Kp 9–12.5, a fixed PID beats the authors on all four metrics.

**Change (v4n2).** τi limited to 0.05–0.5.

**Result.** **32.0 % / 1.37 s / 0.127 / 0.256, beating the authors' agent on all four metrics, for each of the three seeds individually.** The seeds were close together (overshoot 31.5–32.5 %, settling 1.30–1.40 s). The agents' median gains were Kp 8.8–10.0 with τi 0.485–0.5 and τd 0.

**Lesson.** The gain range is part of the problem definition. An agent will push against a limit if the reward prefers that direction, so the limits must surround the region where good controllers actually exist.

![All CS1 agents on the step test: the reproduction ("paper"), each improved version, and the final improved_v4n2 agents.](figures/cs1_all_agents.png){width=85%}

### Step 3: the second process, and why the CS1 versions failed

**What we did.** Trained every version (paper to v4n2), 3 seeds each, on CS2 with no other change.

**Result.** All 24 agents failed, in two different ways:

- **paper and improved** (small crash penalty) crashed in most training episodes (4,078–7,811 early-stopped episodes per run) and ended up giving *no control at all*: the output stays at 0, ISE = IAE = 20. This never crashes, but never tracks either.
- **v2 to v4n2** (worst-case crash penalty) ended in a large sustained oscillation (overshoot 3,500–5,100 %) that stays just inside the ±100 limit. The agents inspected used Kp at the top of the range (median 18.97 and 20.00).

**Why.** Section 4.3.2 showed that a proportional controller is only stable for 1 < Kp < 3.3 on CS2. The CS1 ranges allow Kp up to 20, and the v4n2 range (τi ≤ 0.5) contains **no stable PID at all** for CS2: the grid search inside those ranges finds that the best option is Kp = 0, no control.

**improved_v5: gain ranges chosen per process.** The v4 reward, with ranges chosen from each process's own fixed-gain check. For CS2: Kp 0–5, τi 0.5–4, τd 0–0.5, covering the good region found by the grid (Kp 1.8–2.9, τi 0.75–8, τd 0.10–0.46). For CS1, v5 uses exactly the v4n2 ranges.

**Result.** improved_v5 was the first version to control CS2: 103.4 % / 7.37 s / 1.795 / 2.763, better than the best fixed PID of the standard grid (142.4 % / 9.20 s / 1.980 / 2.587) on overshoot, settling and ISE. It kept the process bounded under a longer dead time (0.5 s) and a 20 % higher gain, where the fixed PID oscillated (ISE 836.6 at K = 1.2).

### Step 4: one method for three processes, with targets fixed before training

At this point the method still needed hand-chosen gain ranges for each process, and the CS1 result did not beat the best fixed PID on ISE. We wanted one method that works on all three processes and beats strong baselines.

#### The targets, fixed before any training

**Decision: write the pass/fail targets down before training.** If the targets are chosen after seeing the results, it is too easy to pick the ones that happen to be met. For each process, the agents must beat:

- **A.** every published tuning rule (Kaya 2017), on all four metrics: each metric must be lower than the best value any of the four rules reaches;
- **B.** the authors' agent, on all four metrics (CS1, CS3);
- **C.** the best fixed PID, on ISE and IAE.

| Process | A. Best rule value per metric (OS / ts / ISE / IAE) | B. Authors' agent | C. Best fixed PID (ISE / IAE) |
|---|---|---|---|
| CS1 | 25.9 % / 1.40 s / 0.131 / 0.288 | 57.8 % / 1.70 s / 0.142 / 0.266 | 0.122 / 0.310 |
| CS2 | 171.4 % / 10.40 s / 2.531 / 2.935 | – | 1.933 / 2.678 |
| CS3 | 134.4 % / 10.0 / 3.210 / 3.609 | 99.7 % / 58.0 / 11.266 / 17.785 | 1.844 / 3.179 |

: Targets fixed before training

Target A takes the best value per metric across the four rules, which is stricter than any single rule. On the discrete loops, the two PID rules end in sustained oscillation on CS1 and CS3, so the best rule there is a PI rule (on CS2 it is the IST²E PID rule). These failed rules do not lower the bar, because only the best value per metric counts. The earlier CS1 agent (improved_v4n2) meets B but not A (32.0 % overshoot > 25.9 %) or C (ISE 0.127 > 0.122): the published rules are much stronger opponents than the earlier "classical PI".

**Decision: a fixed budget of at most three rounds.** Unlimited re-tries on the same test slowly tune the method to that test. Limiting the rounds in advance keeps the result honest.

#### improved_v6: start from a good controller

**Change 1, the anchor mapping.** Instead of stretching each slider linearly across a fixed range, the gains are defined *around the best fixed PID* (the "anchor", Kp₀, τi₀, τd₀):

$$K_p = K_{p0}\cdot 2^{a_1}, \qquad \tau_i = \tau_{i0}\cdot 3^{a_2}, \qquad \tau_d = \max(0,\; \tau_{d0} + a_3\cdot\text{span})$$

With all sliders at 0 the agent *is* the best fixed PID. Kp can move between half and double, τi between a third and three times.

**Why.** An untrained agent already starts as a good controller, so training only has to learn *improvements*. It also removes the hand-chosen ranges of improved_v5: the anchor comes automatically from the grid search of each process. Multiplicative factors were chosen for Kp and τi because these gains act on a ratio scale (doubling matters the same whether the gain is 2 or 40, which is exactly the difference between CS2 and CS3). τd uses an additive span because the anchor τd can be 0.

**Change 2, a band bonus.** +1 per sample inside the 2 % band of the last setpoint step, to push the settling time down.

**Change 3, checkpoint selection on validation tests.** Every 50,000 steps the agent is scored on three validation step tests that are *not* the final test: 0 → 0.5, 0 → 1.5 and 0.8 → 1.6 (only the last step scored). The score is the average ratio to the anchor PID over the four metrics and three tests (1.0 = as good as the anchor, lower is better), and the best checkpoint is kept. The final 0 → 1 test is run only at the end.

**Why.** RL agents often get worse late in training. Choosing the checkpoint on the final test would be "tuning on the test". Validation tests play the same role as a validation set in machine learning.

**Training length.** 1,000,000 steps per run; each run took 70–85 minutes with 8 runs in parallel on an 8-core PC.

**Round 1 result.** **0 of 7 completed runs passed** every target. The validation score of every run ended *worse* than the anchor's: the agents wandered away from the good PID they started from. We stopped the remaining 8 runs.

**Diagnosis.** PPO starts with an exploration noise of standard deviation 1 on sliders that only span −1 to +1. So the untrained agent's actions are almost random across the whole range, and its first experiences are of very different, mostly worse, controllers.

#### improved_v6b: explore close to the anchor

**Change.** The initial exploration noise was reduced from standard deviation 1 to 0.2 (PPO log-std −1.6). Nothing else changed.

**Why this and not something else.** The diagnosis pointed directly at the exploration noise. Reducing it keeps the agent's trials close to the anchor PID, where improvements are likely, while still allowing it to move further if the reward supports it (PPO learns the noise level during training).

**Round 2 result.** On CS2 and CS3 **every seed passed every target (5 of 5)**. On CS1 the 5-seed average passed, and 3 of 5 seeds individually.

#### improved_v6c: a stronger band bonus (CS1 only)

**Change.** Band bonus 5 instead of 1, to push CS1's settling time.

**Result.** Also 3 of 5 seeds, with a slightly worse average (22.4 % / 1.14 s / 0.117 / 0.216). **Decision:** keep improved_v6b as the single method for all three processes, rather than use a different version per process. The round budget was then used up, and CS1 is reported as it stands.

![Validation score during training (1 = the anchor PID the agent starts from; below 1 is better). Round 1 (improved_v6, exploration std 1) stays above 1; round 2 (improved_v6b, std 0.2) improves by 20–30 % within about 0.4 million steps and later gets worse again, which is why the checkpoint is chosen on validation tests.](figures/training_curves.png){width=100%}

### Summary of all versions

| Version | Change from the previous | Reason | Result (3-seed average on CS1 unless stated: OS / ts / ISE / IAE) |
|---|---|---|---|
| paper | the authors' reward | reproduction | 55.4 / 2.23 / 0.143 / 0.291 |
| improved | error penalty 10e², cap 5000 | overshoot cost almost nothing | 2 good seeds; seed 2 crashes on purpose |
| improved_v2 | crash costs −5000 per remaining step | close the crash loophole | 13.7 / 3.43 / 0.113 / 0.318 |
| improved_v3 | + setpoint weight b slider | softer first push | 13.5 / 3.80 / 0.175 / 0.491, inconsistent |
| improved_v4 | v2 + overshoot penalty 100·ov² | punish overshoot directly | 16.0 / 3.70 / 0.123 / 0.378 (1 seed) |
| improved_v4n | τi 0.05–1.0, τd 0–0.2 | agents pinned τi at 2.0 | 21.8 / 2.13 / 0.123 / 0.289 |
| **improved_v4n2** | τi 0.05–0.5 | fixed-gain check | **32.0 / 1.37 / 0.127 / 0.256, beats the authors on all four** |
| improved_v5 | ranges per process | CS1 ranges hold no stable PID for CS2 | first working CS2 agent: 103.4 / 7.37 / 1.795 / 2.763 |
| improved_v6 | anchor on best fixed PID, band bonus, validation checkpoint | start from a good controller | round 1: 0 of 7 runs pass |
| **improved_v6b** | exploration std 0.2 | agents drifted away from the anchor | **meets every target on CS1, CS2, CS3** (5 seeds) |
| improved_v6c | band bonus 5 | push CS1 settling | 22.4 / 1.14 / 0.117 / 0.216, not better |
| improved_v6r | random process for every training run | pendulum: adapt to different pendulums | Section 5.3 |
| improved_v7 | + setpoint weight b slider, starting at b = 1 | pendulum overshoot comes from the first kick | Section 5.3 |
| **improved_v7b** | anchored on the best fixed 2-DOF PID | v7 could not reach the good-b region | **final pendulum agent** (Section 5.3) |

: Summary of all reward and training versions

### Decision log

The table below collects the main design decisions of the whole project, the alternatives that were considered, and the reason for the choice.

| # | Decision | Alternatives considered | Reason for the choice |
|---|---|---|---|
| 1 | Start by reproducing the paper exactly | Start directly with our own design | A reproduction gives a baseline trained under identical conditions and checks our simulation |
| 2 | Simulate CS1–CS3 with the exact ZOH solution | Euler or RK4 integration | Exact, one line, identical to the authors' code |
| 3 | Simulate CS3 without the direct term | Use the full transfer function | The authors' results were obtained without it; verified to 1.3 × 10⁻¹⁵ |
| 4 | Keep the SB3 default PPO settings | Tune the hyperparameters | Like-for-like with the authors; avoids tuning on the test |
| 5 | Several seeds, report averages | Report the best seed | RL results vary with the seed; best-seed reporting is misleading |
| 6 | Worst-case crash penalty | Larger fixed penalty; no penalty | Makes crashing always the worst outcome, closing the loophole for good |
| 7 | Overshoot penalty | Only the squared error | Overshoot was the authors' weakest metric |
| 8 | Narrow τi using a fixed-gain check | Guess ranges; keep the wide ranges | The agents pinned τi at the limit; the check showed where good PIDs exist |
| 9 | Targets fixed before training | Choose targets after seeing results | Prevents picking only the targets that happen to be met |
| 10 | Compare with published rules and the grid-search PID | Compare only with a classical PI | Strong, fair baselines; the grid PID is the best any fixed PID can do |
| 11 | Anchor the gains on the best fixed PID | Linear ranges per process | Untrained agent starts as a good controller; no hand-chosen ranges |
| 12 | Multiplicative mapping for Kp and τi | Linear mapping | Gains act on a ratio scale; same mapping works from CS2 (Kp ≈ 2) to CS3 (Kp ≈ 40) |
| 13 | Choose the checkpoint on validation tests | Last checkpoint; best on the final test | The agents degrade late in training; the final test stays unseen |
| 14 | Small initial exploration (std 0.2) | Default std 1 | Round 1 showed that std 1 drives the agent away from the anchor |
| 15 | One method (v6b) for all three processes | Best version per process (e.g. v6c for CS1) | A single method is a stronger claim and v6c was not better |
| 16 | At most three rounds | Keep iterating until all CS1 seeds pass | Limits tuning on the test; CS1 reported honestly |

: Decision log of the project
