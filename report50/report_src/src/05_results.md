# Results and Discussion {#sec:results}

Chapter 4 compared the three controllers on each process separately. This chapter draws the results together: setpoint tracking, disturbance rejection, the results of the edge deployment on the microcontroller, the computation time and loop latency of edge and computer-based execution, and how the agent adapts its gains. It ends with a discussion and the limitations of the work.

## Setpoint tracking {#sec:track}

On all five processes the proposed edge-deployed RL-PID tracks a setpoint step better than the classical PID. It lowers the overshoot on every process: from 26.2 % to 15.7 % on CS1, from 177 % to 83 % on CS2, from 134 % to 25 % on CS3, from 16.9 % to 0 % on CS4 and from 29.7 % to 9.3 % on CS5. It also settles faster on every process, by 19 % (CS4) to 50 % (CS1). The ISE falls by 19–65 % on the three first-order processes but by only 1 % on CS4 and 12 % on CS5, because on the SIMO processes every good controller already uses the full actuator range during the step, and the physical limit, not the tuning, sets the error. The same pattern holds for the average of the five trained agents on CS1–CS4, so the result does not depend on one lucky agent.

The improvement grows with the difficulty of the process. The largest reductions are on CS2 and CS3, where the classical PID oscillates or overshoots strongly, and on the SIMO processes, where the setpoint weight b lets the agent soften the first reaction to the step.

## Disturbance rejection {#sec:distres}

Disturbance rejection is where the classical PID is stronger. The RL-PID rejects a disturbance better only on CS1 (IAE after the disturbance 0.0092 against 0.0174). On CS2–CS5 the peak deviation after the disturbance is similar for both controllers or somewhat larger for the RL-PID, but the classical PID returns to the setpoint faster, with a lower IAE after the disturbance on all four processes. The reason is the training: the agents were trained and validated only on setpoint changes, never on disturbances, so they learned to keep a gentle integral action near the setpoint, which is good for tracking but slow at removing a constant disturbance. Adding disturbance steps to training is the most direct way to remove this weakness, and is part of the future work ([@sec:future]).

## Results of the edge deployment on the STM32F407 {#sec:edgeres}

[@fig:liveloop] shows a live log of the CS1 agent running on the chip, read from its RAM over the debug link. At start-up the chip runs the step test of every deployed agent; [@tbl:chip4] shows that the results on the chip are the same as in Python.

![Live loop on the STM32, read from the chip's RAM over the debug link: setpoint, output and control input (CS1 agent)](figures/stm32_live_loop.png){#fig:liveloop width=60%}

| Process | Step test on the chip (OS / ISE) | Python |
|---|---|---|
| CS1 (first-order unstable) | 15.1 % / 0.106 | same |
| CS2 (first-order unstable with time delay) | 83.2 % / 1.214 | same |
| CS3 (lead–lag) | 25.1 % / 1.122 | same |
| CS4 (SIMO, translational) | 0.0 % / 1.812 | same |

: On-chip start-up step tests {#tbl:chip4}

The measured timing and size are given in [@tbl:timing]. One decision of the CS1 network took 82,818 CPU cycles, 0.49 ms at 168 MHz, in the single-agent firmware, and 555–584 µs in the final firmware with four agents. With all four agents the firmware uses 109 KB of the 1 MB flash and 32 KB of RAM; each network is about 4,600 numbers (75 KB of flash for all four). The processor is busy for only about a quarter of the time, and no sample was lost.

| Measurement on the board (4 Dec 2026) | Value |
|---|---|
| One network decision, single-agent firmware (CS1) | 82,818 cycles = 0.49 ms |
| One network decision, four-agent firmware | 555–584 µs (93,000–98,000 cycles at 168 MHz) |
| CPU busy with the active process at real time | about 22–26 % |
| Slowest sample / lost samples | about 1.1 ms / none |
| Firmware size with all four agents | 109 KB flash (of 1 MB), 32 KB RAM |

: Measured timing and size on the STM32F407 {#tbl:timing}

CS5 was added after the board measurements. Its network has the same size as the CS4 network (3 → 64 → 64 → 4), so its decision time on the chip is expected to be the same; this is an estimate and is labelled as such wherever it is used.

## Computation time {#sec:compute}

[@fig:compute] compares the time for one decision of the agent on the STM32F407 and on the normal computer. On the board it was measured with the chip's cycle counter for CS1–CS4 (555–584 µs); for CS5 it is an estimate, because its network has the same size as the CS4 network. On the normal computer it was measured 3,000 times per agent.

![Computation time per decision on the STM32F407 and the normal computer (median of 3,000 calls). The hatched CS5 bar is an estimate](figures/compute_bars.png){#fig:compute width=94%}

A normal computer computes a typical decision 3 to 5 times faster (0.11–0.19 ms against 0.56–0.58 ms), as expected from a multi-gigahertz processor against a 168 MHz microcontroller. Two points matter more for control, however. First, both are far inside the sample time: the edge decision uses at most 5.8 % of the shortest sample (CS5, 10 ms) and 0.6 % of the 100 ms sample of CS1. Second, the normal computer's time is not steady: its worst case is 6 to 16 times its median (up to 2.6 ms), whereas the board's decision time varies only between 555 and 584 µs, because nothing else runs on the chip. A controller is designed for its worst case, and on the edge device the worst case is known.

## Loop latency {#sec:latency}

The loop latency is the time from measuring y to applying u. [@tbl:latency] gives its parts, and [@fig:latency] compares it with each process's sample time.

| Part of the loop latency | Edge (STM32) | Normal computer, best-case USB | Normal computer, typical USB converter |
|---|---|---|---|
| Link delay, round trip | none (sensor and actuator on the chip) | 2 ms (assumed, [@usb2]) | 16 ms (assumed, [@ftdi]) |
| Computation (median) | 0.56–0.58 ms (measured) | 0.11–0.19 ms (measured) | 0.11–0.19 ms (measured) |
| Timer jitter of the operating system | none (hardware timer; slowest sample 1.1 ms) | median ⟦JM⟧ ms, p99 ⟦JP⟧ ms, worst ⟦JX⟧ ms (measured) | same |
| Typical loop latency | ≈ 0.58 ms | ≈ 2.3 ms | ≈ 16.3 ms |

: Parts of the loop latency for edge and normal computer-based control {#tbl:latency}

![Loop latency as a share of each process's sample time (log scale); the dotted line marks one full sample](figures/latency_bars.png){#fig:latency width=94%}

The edge loop latency is 4 times smaller than even the best-case USB loop and 28 times smaller than the typical one. Measured against the sample time, the edge latency is at most 6 % of a sample on every process. The typical computer-based loop, in contrast, spends 16 % of the sample on CS1 and CS2, 81 % on CS4 and 163 % on CS5, more than a whole sample: on the fastest process a computer-based loop always acts on a measurement that is already out of date. The jitter measurement also showed one wake-up that was 31.5 ms late in 3,000; on a desktop operating system such rare long delays cannot be ruled out, while the microcontroller lost no sample.

This explains the per-process results of Chapter 4. On CS1–CS3, where the latency is a small part of the sample, the computer-based RL-PID is close to the edge-deployed one. On CS4 the typical link makes the loop oscillate. On CS5 the agent loses control at once with the 16 ms delay, an agent retrained with the delay tracks about 11 times worse in ISE and loses control under the disturbance, and even a best-case 2 ms link doubles the ISE; only the edge loop keeps every process at its designed performance.

## Online gain adaptation of the RL agent {#sec:adapt}

A classical PID uses the same gains throughout the response; the agent re-chooses them every two samples. [@fig:gains] shows, for CS1, the response, the control input and the gains the agent chooses during the step test, each divided by the anchor PID it started from.

![Online gain adaptation on CS1: (a) output and (b) control input of the proposed RL-PID and the classical PID; (c) the agent's gains divided by its starting gains](figures/cs1_gains.png){#fig:gains width=90%}

The agent mostly changes the integral time τi, while Kp stays within about 0.75–1.1 times its starting value. While the output rises, τi is about twice its starting value, a weak integral action that limits overshoot; as the output approaches the setpoint, τi drops to about a third of its starting value, a strong integral action that removes the remaining error quickly. This is a gain schedule within one response, which a PID with constant gains cannot do, and it is the main reason the agent tracks better than the classical PID. It also explains the slower disturbance rejection: once the output has settled the agent returns towards a gentle integral action, which removes a constant disturbance more slowly.

## Discussion {#sec:discuss}

The results answer the three objectives of the project. First, a small RL agent that re-tunes a PID online gives better setpoint tracking than classical PID control on five unstable processes, from a first-order process to two nonlinear SIMO processes. The improvement is largest where classical tuning struggles, on the time-delay process, the lead–lag process and the overshoot of the SIMO processes. It comes from a gain schedule inside each response rather than from a different controller structure: the loop is still a PID that plant engineers can read.

The design choices that made the method work are simple. Making a crash always the worst outcome removed the agent's incentive to fail on purpose. Defining the gains around a good starting PID put the search where good controllers exist on every process, including the narrow gain window of the time-delay process. Exploring close to that starting PID and choosing the final agent on separate validation tests made training reliable. The same recipe, with a setpoint-weight output and randomly changed processes, transferred to the rotary SIMO process without any change to the learning code.

Second, the trained controller fits a low-cost microcontroller. All four deployed agents run together on the STM32F407 with 109 KB of flash and 32 KB of RAM, reproduce the Python results exactly and need under 0.6 ms per decision.

Third, the place where the controller runs matters more than the speed of the processor. A normal computer computes faster, but a computer-based loop adds a link delay and operating-system jitter. For slow processes this changes little; for fast mechanical processes it is the difference between the designed performance and an oscillating or failed loop. Edge deployment removes both effects and makes the timing fixed and known.

The honest weakness of the proposed controller is disturbance rejection on CS2–CS5, where the classical PID returns to the setpoint faster. This is a consequence of what the agents were trained on, and it marks the clearest next step for the method.

## Limitations

1. The agents were trained and validated only on setpoint changes; disturbances and steps down were not part of training, and the classical PID rejects a disturbance faster on CS2–CS5.
2. On CS2 the classical PID keeps working over a wider range of time delays, because delays above 0.4 s were not part of the agents' training.
3. CS5 was trained with one seed, so its seed-to-seed spread is not known, and its decision time on the board is an estimate.
4. The controller runs on real hardware, but it controls processes simulated on the same chip, not a physical plant.
5. The USB link delays of the computer-based RL-PID (2 ms and 16 ms) are stated assumptions, and the normal computer timing was measured on one Linux machine.
