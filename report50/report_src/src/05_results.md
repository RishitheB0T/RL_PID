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

This explains the per-process results of [@sec:cs1]–[@sec:cs5]. On CS1–CS3, where the latency is a small part of the sample, the computer-based RL-PID is close to the edge-deployed one. On CS4 the typical link makes the loop oscillate. On CS5 the agent loses control at once with the 16 ms delay, an agent retrained with the delay tracks about 11 times worse in ISE and loses control under the disturbance, and even a best-case 2 ms link doubles the ISE; only the edge loop keeps every process at its designed performance.

## Online gain adaptation of the RL agent {#sec:adapt}

A classical PID uses the same gains throughout the response; the agent re-chooses them every two samples. [@fig:gains] shows, for all five processes, the gains the agent chooses during the setpoint step test, each divided by the starting PID (the anchor) it was built around. A ratio of 1 means the agent uses exactly the starting gain; a ratio of 2 for τi means an integral time twice as long, that is, a weaker integral action.

![Online gain adaptation of the proposed RL-PID during the setpoint step on (a) CS1, (b) CS2, (c) CS3, (d) CS4 and (e) CS5: each gain divided by the agent's starting gain](figures/all_gains.png){#fig:gains width=96%}

On CS1 the agent mostly changes the integral time τi, while Kp stays between 0.75 and 0.92 times its starting value. Just before and at the step, τi is about 2.1 times its starting value, a weak integral action that limits the overshoot; as the output rises it drops to about a third of its starting value, a strong integral action that removes the remaining error quickly and keeps it removed.

On CS2, the process with time delay, the agent again starts with a long integral time, up to 2.2 times its starting value during the first second, while the delayed input has not yet reached the output. It also changes the derivative time: τd rises to 1.2 times its starting value at the step and then falls to about 0.7 times while the output oscillates, which damps the oscillation without making the loop more sensitive to the delay. Kp stays within 0.86–1.07 times its starting value, inside the narrow stable gain window of this process. After about 4 s the gains settle at τi ≈ 1.4 and τd ≈ 0.9 times their starting values.

On CS3, the lead–lag process, the adaptation is the most dramatic. For the two decisions right at the step the agent cuts τi to a third and τd to about a fifth of their starting values, a short burst of integral action that drives the output up quickly. It then switches immediately to the longest integral time it is allowed, 3 times its starting value, which removes the large overshoot that the classical PID shows, and settles at about 2.6 times. Kp stays within 0.83–1.02 times its starting value.

On the two SIMO processes the changes are much smaller, because the stable gain range of a balancing system is narrow and the actuator limit sets most of the response. On CS4 the agent raises Kp by up to 15 % in the first 0.1 s and then holds it about 4 % above its starting value, lengthens τi by 13–30 % and τd by 24–35 %, and starts with a lower setpoint weight b (0.93 times its starting value) that softens the first reaction to the step and then rises towards 0.99 times. On CS5 every gain stays within about 5 % of its starting value except a brief rise of τd of up to 18 % in the first 0.03 s; the setpoint weight is held at 0.95–0.97 times its starting value throughout.

On every process, therefore, the agent changes the gains most strongly in the first part of the response and then holds them almost constant. This is a gain schedule within one response, which a PID with constant gains cannot do, and it is the main reason the agent tracks better than the classical PID. It also helps explain the slower disturbance rejection on CS2–CS4: after the output has settled, the agent holds a longer integral time than its starting value (about 1.4, 2.6 and 1.3 times), a gentler integral action that removes a constant disturbance more slowly. On CS1, where it settles on a strong integral action, it also rejects disturbances better than the classical PID.

## Discussion {#sec:discuss}

The results answer the three objectives of the project. First, a small RL agent that re-tunes a PID online gives better setpoint tracking than classical PID control on five unstable processes, from a first-order process to two nonlinear SIMO processes. The improvement is largest where classical tuning struggles, on the time-delay process, the lead–lag process and the overshoot of the SIMO processes. It comes from a gain schedule inside each response rather than from a different controller structure: the loop is still a PID that plant engineers can read.

The design choices that made the method work are simple. Making a crash always the worst outcome removed the agent's incentive to fail on purpose. Defining the gains around a good starting PID put the search where good controllers exist on every process, including the narrow gain window of the time-delay process. Exploring close to that starting PID and choosing the final agent on separate validation tests made training reliable. The same recipe, with a setpoint-weight output and randomly changed processes, transferred to the rotary SIMO process without any change to the learning code.

Second, the trained controller fits a low-cost microcontroller. All four deployed agents run together on the STM32F407 with 109 KB of flash and 32 KB of RAM, reproduce the Python results exactly and need under 0.6 ms per decision.

Third, the place where the controller runs matters more than the speed of the processor. A normal computer computes faster, but a computer-based loop adds a link delay and operating-system jitter. For slow processes this changes little; for fast mechanical processes it is the difference between the designed performance and an oscillating or failed loop. Edge deployment removes both effects and makes the timing fixed and known.

The honest weakness of the proposed controller is disturbance rejection on CS2–CS5, where the classical PID returns to the setpoint faster. This is a consequence of what the agents were trained on, and it marks the clearest next step for the method.

## Limitations

The agents were trained only on setpoint changes, so the classical PID rejects disturbances faster on CS2–CS5 and copes with longer delays on CS2; CS5 was trained with a single seed and its board timing is estimated; the processes are simulated on the chip rather than physical plants; and the USB link delays of the computer-based RL-PID are assumptions.
