# Results and Discussion {#sec:results}

This chapter first compares classical PID control with the RL-tuned PID on each of the five processes, then brings the five processes together in combined graphs, then examines robustness, and finally compares the edge-deployed controller with the same controller running on a normal computer. Unless stated otherwise, RL results for CS1–CS4 are averages over five independently trained agents (seeds 0–4), and the CS5 result is its single trained agent. CS3 times are in samples (one sample = one time unit).

## Classical PID versus RL-tuned PID {#sec:pidrl}

### First-order unstable processes (CS1–CS3)

[@tbl:cs1to3] lists the step-test results of the classical controllers, the reference agent and the RL-tuned PID on the three first-order processes, and [@tbl:pass] summarises the targets met.

| Process | Controller | Overshoot | Settling (2 %) | ISE | IAE |
|---|---|---|---|---|---|
| **CS1 (FOUP)** | classical PI (Kp 3, τi 1.25) | 48.8 % | 4.00 s | 0.401 | 0.914 |
| | best published rule (per metric) [@kaya] | 25.9 % | 1.40 s | 0.131 | 0.288 |
| | reference agent [@shuprajhaa] | 57.8 % | 1.70 s | 0.142 | 0.266 |
| | **RL-tuned PID (improved_v6b)** | **19.4 %** | **1.20 s** | **0.112** | **0.204** |
| **CS2 (FOUPTD)** | best published rule (per metric) [@kaya] | 171.4 % | 10.40 s | 2.531 | 2.935 |
| | **RL-tuned PID (improved_v6b)** | **92.5 %** | **6.88 s** | **1.332** | **2.070** |
| **CS3 (lead–lag)** | best published rule (per metric) [@kaya] | 134.4 % | 10.0 | 3.210 | 3.609 |
| | reference agent [@shuprajhaa] | 99.7 % | 58.0 | 11.266 | 17.785 |
| | **RL-tuned PID (improved_v6b)** | **33.1 %** | **6.2** | **1.174** | **1.727** |

: Step-test results on the first-order processes, RL averaged over 5 agents (lower is better) {#tbl:cs1to3}

| Process | A. Classical rules (all 4 metrics) | B. Reference agent (all 4 metrics) | Seeds passing every target |
|---|---|---|---|
| CS1 (FOUP) | met | met | 3 of 5 |
| CS2 (FOUPTD) | met | – | **5 of 5** |
| CS3 (lead–lag) | met | met | **5 of 5** |

: Targets met by the RL-tuned PID (targets fixed before training) {#tbl:pass}

On all three processes the RL-tuned PID is better than every classical controller on all four metrics. On CS1 it cuts the classical PI's ISE from 0.401 to 0.112 (72 % lower) and its settling time from 4.0 s to 1.2 s. On the time-delay process CS2 it is the only controller with a settling time below 7 s. Against the reference agent the gain is largest on the hard process CS3, where the settling time, ISE and IAE are 9–10 times lower ([@fig:times]). The two CS1 seeds that miss a target miss only the 1.40 s settling time of the best rule (they settle in 1.50 s and 1.60 s).

![How many times lower each metric is than the reference agent [@shuprajhaa] (reference agent's value divided by the 5-agent average of the RL-tuned PID)](figures/times_better.png){#fig:times width=76%}

### Second-order SIMO processes (CS4 and CS5)

No published tuning rule exists for these nonlinear processes, so the classical PID here is a conventional PID (b = 1) with constant gains tuned offline ([@sec:baselines]); the results are in [@tbl:simo].

| Process | Controller | Overshoot | Settling (2 %) | ISE | IAE |
|---|---|---|---|---|---|
| **CS4 (SIMO, translational)**, 0 → 5° | classical PID (b = 1) | 15.9 % | 0.44 s | 1.816 | 0.600 |
| | **RL-tuned PID (improved_v7b, 5 agents)** | **3.1 %** | **0.25 s** | **1.757** | **0.548** |
| **CS5 (SIMO, rotary)**, 0 → 3° | classical PID (b = 1) | 28.1 % | 0.60 s | 0.190 | 0.192 |
| | **RL-tuned PID (improved_v7b, 1 agent)** | **7.1 %** | **0.30 s** | **0.173** | **0.114** |

: Step-test results on the second-order SIMO processes (ISE and IAE in degree units) {#tbl:simo}

On both SIMO processes the RL-tuned PID **clearly beats the classical PID** on all four metrics: on CS4 the overshoot falls from 15.9 % to 3.1 % and the settling time from 0.44 s to 0.25 s; on CS5 the overshoot falls from 28.1 % to 7.1 %, the settling time from 0.60 s to 0.30 s and the IAE by 41 %. The ISE improves less (3 % on CS4, 9 % on CS5) than the overshoot. The ISE cannot improve much on these processes because every good controller already uses the full actuator range during the step: no tuning can beat a physical limit, but tuning can still decide how smoothly the output arrives.

On 200 random CS4 processes (link length, link mass and carriage mass all changed), the RL-tuned PID has a lower median ISE than the classical PID (1.932 against 2.042) and less than a third of its median overshoot (7.4 % against 25.0 %), and neither controller fell. Across a 7 × 7 grid of link lengths and carriage masses its ISE is lower than the classical PID's in all 49 cells ([@fig:pendenv]).

![CS4 operating envelope: ISE of the RL-tuned PID divided by the ISE of the classical PID across link half-length and carriage mass (blue = RL better)](figures/cs4_envelope.png){#fig:pendenv width=68%}

**The supplied rotary-process study.** [@tbl:ripsupplied] repeats the numbers of the earlier notebook study for completeness. Its PPO-based PID settled faster with lower overshoot than its classical PI, but had higher ISE and IAE. As explained in [@sec:cs5train], its classical PI numbers equal the CS1 classical PI of [@tbl:cs1to3] exactly, and no time responses are available, so these numbers are not used in the combined comparison; the CS5 results of [@tbl:simo] replace them.

| Metric | Classical PI (Kp 3, τi 1.25) | PPO-based PID |
|---|---|---|
| Overshoot / settling time | 48.8 % / 4.0 s | 32.0 % / 0.8 s |
| ISE / IAE | 0.401 / 0.914 | 5.687 / 2.661 |
| Balancing success, 100 episodes each (no, positive, negative disturbance) | not reported | 100 / 100 / 100 |

: Results of the earlier rotary-process notebook study, as supplied (not re-measured) {#tbl:ripsupplied}

### Combined comparison over the five processes {#sec:five}

[@fig:pidrl] puts the five processes on one axis for each metric, with one line for classical PID and one for the RL-tuned PID (log scale, lower is better). The RL-tuned PID line lies below the classical PID line on all five processes and all four metrics; the gap is largest for the overshoot.

![Classical PID versus RL-tuned PID on the five processes, one line graph per metric. Values are the step-test metrics (RL: average of the trained agents; log scale, lower is better)](figures/pid_rl_lines.png){#fig:pidrl width=100%}

[@fig:improve] shows the same comparison as a single line graph: the percentage by which the RL-tuned PID reduces each metric relative to classical PID. All twenty values are positive. The overshoot reduction grows with the difficulty of the process, from 25 % on CS1 to 75–81 % on CS3–CS5, and the settling time falls by 14–50 %. The ISE gain is large on the first-order processes (14–63 %) and small on the SIMO processes (3–9 %), where the actuator limit caps the error, as explained above.

![Reduction of each metric by the RL-tuned PID relative to classical PID on the five processes (higher is better)](figures/pid_rl_improvement.png){#fig:improve width=86%}

| Metric | CS1 | CS2 | CS3 | CS4 | CS5 |
|---|---|---|---|---|---|
| Overshoot | ⟦IMP0⟧ |
| Settling time | ⟦IMP1⟧ |
| ISE | ⟦IMP2⟧ |
| IAE | ⟦IMP3⟧ |

: Reduction of each metric by the RL-tuned PID relative to classical PID (%) {#tbl:improve}

[@fig:five] shows the step responses behind these numbers. On the first-order processes the RL-tuned PID rises as fast as the classical controllers but arrives with less overshoot and a shorter tail; on CS2 the classical rule oscillates for about 10 s. On CS4 and CS5 the classical PID overshoots while the agent, which lowers b during the step, approaches the setpoint almost without overshoot.

![Step responses of classical PID and the RL-tuned PID on the five processes (output divided by the step size)](figures/five_responses.png){#fig:five width=100%}

### What the agent actually does

A classical PID uses the same gains throughout the response; the agent re-chooses them every two samples. [@fig:sched] plots the gains it chooses during the step test, divided by the anchor PID it started from. The agent **mostly changes the integral time τi**, while Kp stays within about 0.75–1.1 times its starting value. On CS1, τi is about twice its starting value (a weak integral) while the output rises, then about a third (a strong integral) as the output approaches the setpoint. This is a *gain schedule* within one response, which a PID with constant gains cannot do, and it is why the agent beats the classical PID.

![Gains chosen by the agents during the step test on CS1–CS3. Top rows: response and control input of the classical PID and the RL-tuned PID. Bottom row: the agent's gains divided by its starting gains](figures/gain_schedule.png){#fig:sched width=86%}

## Robustness

### Noise and model mismatch

The agents were tested, with no retraining, under sensor noise (σ = 0.01 and 0.05) and under changes to the process (CS1/CS3: unstable pole ±20 %, gain ±20 %; CS2: delay 0.3 s or 0.5 s, gain ±20 %). [@tbl:rob] gives the ISE for the main scenarios.

| ISE | Controller | nominal | noise 0.05 | pole or delay − | pole or delay + | K = 0.8 | K = 1.2 |
|---|---|---|---|---|---|---|---|
| **CS1** | RL-tuned PID | **0.112** | 0.188 | **0.110** | **0.115** | **0.121** | **0.117** |
| | classical rule (Kaya PI) | 0.131 | **0.184** | 0.125 | 0.137 | 0.150 | 0.124 |
| **CS2** | RL-tuned PID | **1.332** | **1.389** | **1.120** | **6.579** | **1.937** | **3.430** |
| | classical rule (Kaya PID) | 2.531 | 2.689 | 1.221 | 3554.9 | 2.584 | 2664.2 |
| **CS3** | RL-tuned PID | **1.174** | **2.635** | **1.126** | **1.239** | **1.454** | **1.464** |
| | classical rule (Kaya PI) | 3.210 | 8.309 | 3.060 | 3.376 | 2.018 | 314.6 |

: Robustness on CS1–CS3: ISE under noise and model mismatch (CS2 columns 4–5: delay 0.3 s / 0.5 s) {#tbl:rob}

No controller ran away in any scenario. The RL-tuned PID has a lower ISE than the classical rule in 5 of 6 scenarios on CS1 and in all 6 on CS2 and CS3. The classical rules degrade sharply on CS2 with a longer delay or a higher gain (ISE above 2,600, sustained oscillation), and on CS3 with a higher gain.

### Monte Carlo study and operating envelope

200 random processes were generated for each of CS1–CS3, with every parameter changed by up to ±20 % (CS2 delay 0.3, 0.4 or 0.5 s) and sensor noise 0.01 ([@tbl:mc], [@fig:mc]).

| ISE median / 90th percentile | RL-tuned PID | Classical PID (best rule) |
|---|---|---|
| CS1 (FOUP) | **0.118 / 0.126** | 0.132 / 0.147 |
| CS2 (FOUPTD) | **1.626 / 17.3** | 8.649 / 12,328 (1 ran away) |
| CS3 (lead–lag) | **1.287 / 1.532** | 4.000 / 269.0 |

: Monte Carlo study over 200 random processes per case {#tbl:mc}

Under realistic uncertainty the RL-tuned PID has the lowest median *and* the lowest 90th-percentile ISE on all three processes and never ran away. On a 9 × 9 grid of process changes ([@fig:envelope]) both controllers work in all 81 cells on CS1; on CS3 the RL-tuned PID works in 63 cells against 54 for the classical rule; on CS2 the classical rule works in more cells (42 against 32), because a longer delay is outside the agents' training. Where both work, the RL-tuned PID has the lower ISE in 118 of 163 cells.

![Monte Carlo study: ISE of the RL-tuned PID and the classical PID over 200 random processes](figures/monte_carlo.png){#fig:mc width=88%}

![Operating envelope: where the RL-tuned PID and the classical PID settle on a 9 × 9 grid of process changes](figures/operating_envelope.png){#fig:envelope width=62%}

### Load disturbance and control effort

A load equal to 20 % of the steady-state control input was added 100 samples after the step. On CS1 the RL-tuned PID rejected it with a lower IAE than the classical rule (0.011 against 0.017); on CS2 the classical PID rule rejected it better (IAE 0.237 against 0.303); on CS3 the agent recovered more slowly (6.2 against 3–4 time units), because disturbances were never part of training. The total movement of the actuator, Σ|u~k~ − u~k−1~|, was much lower than the classical rule's on CS2 (17.1 against 34.1) and CS3 (135 against 508) and slightly higher on CS1 (23.9 against 20.6), so the better tracking does not cost extra actuator wear.

## Edge-deployed versus normal computer-based controller {#sec:edgepc}

This section compares the controller running at the edge, on the STM32F407, with the same controller running on a normal computer, using the method of [@sec:pcsetup]. Every graph has the five processes on its horizontal axis.

### Computation time

[@fig:compute] and [@tbl:compute] compare the time for one decision. On the board, the time was measured with the chip's cycle counter for CS1–CS4; for CS5 it is an estimate, because its network has the same size. On the normal computer it was measured 3,000 times per agent.

![Computation time per decision on the STM32 (measured on the board) and on the normal computer (median, 99th percentile and worst case of 3,000 calls)](figures/edge_pc_compute.png){#fig:compute width=88%}

| Process | STM32 per decision | Normal computer median | Normal computer 99th percentile | Normal computer worst of 3,000 | Sample time |
|---|---|---|---|---|---|
⟦COMPUTE⟧

: Computation time per decision, edge versus normal computer (ms) {#tbl:compute}

The normal computer computes a typical decision **3 to 5 times faster** (0.11–0.19 ms against 0.56–0.58 ms), as expected from a multi-gigahertz processor against a 168 MHz microcontroller. Two points matter more for control, however. First, both are far inside the sample time: the edge decision uses at most 5.8 % of the shortest sample (CS5, 10 ms) and 0.6 % of the 100 ms sample of CS1. Second, the normal computer's time is not steady: its worst case is 6 to 16 times its median (up to 2.6 ms), whereas the board's decision time varies only between 555 and 584 µs, because nothing else runs on the chip. A controller is designed for its worst case, and on the edge the worst case is known.

### Loop latency

The loop latency is the time from measuring y to applying u. [@tbl:latency] gives its parts and [@fig:latency] compares it with each process's sample time.

| Part of the loop latency | Edge (STM32) | Normal computer, best-case USB | Normal computer, typical USB converter |
|---|---|---|---|
| Link delay, round trip | none (sensor and actuator on the chip) | 2 ms (assumed, [@usb2]) | 16 ms (assumed, [@ftdi]) |
| Computation (median) | 0.56–0.58 ms (measured) | 0.11–0.19 ms (measured) | 0.11–0.19 ms (measured) |
| Timer jitter of the operating system | none (hardware timer, measured slowest sample 1.1 ms) | median ⟦JM⟧ ms, p99 ⟦JP⟧ ms, worst ⟦JX⟧ ms (measured) | same |
| **Typical loop latency** | **≈ 0.58 ms** | **≈ 2.3 ms** | **≈ 16.3 ms** |

: Parts of the loop latency for edge and normal computer control {#tbl:latency}

![Loop latency of edge and normal computer control on the five processes: (a) in milliseconds, (b) as a share of each process's sample time](figures/edge_pc_latency.png){#fig:latency width=100%}

The edge loop latency is 4 times smaller than even the best-case USB loop and 28 times smaller than the typical one. Measured against the sample time ([@fig:latency]b), the edge latency is at most 6 % of a sample on every process. The typical normal computer loop, in contrast, spends 16 % of the sample on CS1 and CS2, 82 % on CS4 and **163 % on CS5, more than a whole sample**: on the fastest process a normal computer-based loop always acts on a measurement that is already out of date. The jitter measurement also showed one wake-up that was 31.5 ms late in 3,000; on a desktop operating system such rare long delays cannot be ruled out, while the microcontroller lost no sample.

### Setpoint tracking

[@fig:tracking] and [@tbl:tracking] give the step-test results of the RL-tuned PID when the loop has the edge latency or one of the two normal computer latencies.

![Setpoint tracking with edge and normal computer control: (a) overshoot, (b) ISE relative to an ideal loop with zero delay](figures/edge_pc_tracking.png){#fig:tracking width=100%}

| Process | Edge (STM32) | Normal computer, USB 2 ms | Normal computer, USB 16 ms |
|---|---|---|---|
⟦TRACK⟧

: Setpoint tracking of the RL-tuned PID with edge and normal computer control (overshoot / settling / ISE) {#tbl:tracking}

On the slow first-order processes the latency hardly matters: on CS3 (sample time 1 time unit) all three loops give the same ISE within 1 %. As the process gets faster the difference grows. On CS4 the best-case normal computer loop is still close to the edge loop, but the typical normal computer loop overshoots by 33 % instead of 0 %, never settles and doubles the ISE. On CS5, the fastest process, even the best-case USB loop triples the overshoot (27.9 % against 9.3 %) and doubles the ISE, and with the typical USB converter **the loop falls**. The edge loop stays within 0.6 percentage points of the ideal zero-delay overshoot on CS1–CS4 and 2.2 points on CS5, with an ISE within 0.2 % (CS1–CS4) and 4 % (CS5) of the ideal. [@fig:edgeresp] shows the corresponding responses.

![Step responses of the RL-tuned PID with edge and normal computer control on the five processes](figures/edge_pc_responses.png){#fig:edgeresp width=100%}

### Disturbance rejection

For disturbance rejection the output was held at its setpoint (CS1–CS3: 1; CS4, CS5: upright), and a constant load was added to the process input: 20 % of the steady-state control input on CS1–CS3, 10 % of the actuator limit on CS4 (1 N) and CS5 (0.005 N·m). [@fig:dist] and [@tbl:dist] give the peak deviation and the IAE after the load.

![Disturbance rejection with edge and normal computer control: (a) peak deviation and (b) IAE after the load step, relative to the edge loop](figures/edge_pc_disturbance.png){#fig:dist width=100%}

| Process | Edge (STM32) | Normal computer, USB 2 ms | Normal computer, USB 16 ms |
|---|---|---|---|
⟦DIST⟧

: Disturbance rejection of the RL-tuned PID with edge and normal computer control (peak deviation / IAE after the load) {#tbl:dist}

On CS1–CS3 the load response is set mainly by the integral action, and all three loops reject the load almost equally well: the IAE differs by less than 1 %, although the typical normal computer loop has a 16 % larger peak on CS1. On the SIMO processes the latency decides the outcome: on CS4 the typical normal computer loop has a 9 times larger peak deviation and a 7 times larger IAE than the edge loop, because the delayed corrections excite an oscillation; on CS5 the best-case normal computer loop already has a 15 % larger peak, and the typical normal computer loop loses the process.

### Effect of the link delay on all five processes

[@fig:sweep] repeats the tracking and disturbance tests for loop latencies from 0.58 ms (edge) to 40 ms, with all five processes in one graph. It shows the main result of this section in one picture: **the faster the process, the less latency it can tolerate**. The first-order processes lose about 10 % ISE or less even at 16 ms, CS4 loses 12 % at 8 ms and 88 % at 16 ms, and CS5 loses 41 % at 2 ms and falls beyond 8 ms. Only the edge loop keeps every process at its designed performance.

![Effect of the loop latency on the five processes: increase of (a) tracking ISE and (b) disturbance IAE over the edge loop (× = the loop fell)](figures/edge_pc_sweep.png){#fig:sweep width=100%}

### Summary of the edge-versus-computer comparison

| Criterion | Edge (STM32F407) | Normal computer (Python, USB link) | Better |
|---|---|---|---|
| Computation per decision | 0.56–0.58 ms, steady | 0.11–0.19 ms typical, up to 2.6 ms | Normal computer (typical), edge (worst case) |
| Loop latency | ≈ 0.58 ms | ≈ 2.3 ms (best case) to 16.3 ms (typical) | **Edge**, 4–28 times lower |
| Timing determinism | hardware timer, no lost sample | OS jitter, rare delays up to 31.5 ms | **Edge** |
| Setpoint tracking | ISE within 0.2 % of ideal on CS1–CS4, 4 % on CS5 | up to 2× ISE (CS4); falls on CS5 | **Edge** |
| Disturbance rejection | nominal on all five | 7–9× IAE / peak on CS4; falls on CS5 | **Edge** |
| Size, cost and power | 109 KB flash, 32 KB RAM, one low-cost chip | a full normal computer beside the process | **Edge** |

: Summary of edge-deployed versus normal computer-based control {#tbl:edgesum}

[@tbl:edgesum] summarises the comparison. The normal computer wins only on the typical time of one calculation; in every measure of the *loop* the edge deployment is better, and the advantage grows with the speed of the process.

## Discussion

**What made the difference in learning.** Three ideas mattered most. (1) *Make failure the worst outcome*: with the reference reward's small crash penalty an agent can learn that crashing early is cheaper than tracking badly, or that doing nothing is safest; charging the worst-case penalty for every remaining step removed this loophole. (2) *Search where good controllers exist*: the agents pushed their gains against the range limits whenever the limits excluded the good region; the anchor mapping puts the search in the right place for every process automatically. (3) *Start from a good controller and stay near it*: anchoring on a good starting PID, small exploration noise and checkpoint selection on validation tests. The same recipe, with a setpoint-weight output and domain randomisation, transferred to CS5 without any change to the learning code and with a single training run.

**How strong is the result?** Against classical PID the improvement is consistent on all five processes and all four metrics ([@fig:improve]). Against the reference agent it is large: on CS3 the overshoot is three times lower and the settling time, ISE and IAE are 9–10 times lower.

**Why edge deployment.** The edge-versus-computer results show that the benefit of the microcontroller is not raw speed, since a normal computer computes faster, but the *place* of the computation. Putting the controller next to the process removes the link delay and the operating system's timing jitter from the loop, and makes the timing fixed and known. For slow processes this changes little; for fast mechanical processes, such as CS4 and especially CS5, it is the difference between the designed performance and an oscillating or failed loop.

## Limitations

1. **Not every CS1 seed passes:** 2 of 5 seeds miss the 1.40 s settling target (1.50 s and 1.60 s).
2. **CS5 was trained with one seed**, so its result shows that the method works on this process but does not show its seed-to-seed spread; CS5 was also not run on the board.
3. **Steps down and load disturbances** were not part of the validation tests; on CS2 and CS3 the classical rule rejects a load faster than the agents.
4. **CS2 with a longer delay:** on the grid of process changes the classical rule keeps working in more CS2 cells than the agents, because delays above 0.4 s were not part of training.
5. **Simulation of the plant:** the controller runs on real hardware, but it controls processes simulated on the same chip, not a physical plant; the normal computer link delays are stated assumptions, and the normal computer timing was measured on one Linux machine.
6. **Differences between the reference paper and its code** in network size and in the CS3 direct term; we followed the code, which produced the published results.
