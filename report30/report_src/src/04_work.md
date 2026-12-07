# Experiment and Analysis {#sec:work}

This chapter describes how the agent was developed, trained on the SIMO processes and deployed on the microcontroller, and how the normal computer-based set-up for the comparison was built.

All experiments were run in Python with NumPy [@numpy], gymnasium [@towers], Stable-Baselines3 [@raffin] and PyTorch [@pytorch]; the firmware was built with arm-none-eabi-gcc and STM32CubeF4. Every process is one Python file with the same layout, so the learning code and all tests work unchanged for every process, and every number in this report can be traced to a result file in the project repository.

## Development of the agent on the first-order processes {#sec:dev}

The agent was developed in four steps. For each step we noted the problem we saw, the change we made and the measured result; all versions are summarised in [@tbl:versions].

1. **Reproducing the reference agent.** With the reference reward, crash penalty, gain ranges and 500,000 steps, our 3-seed average on CS1 was **55.4 % / 2.23 s / 0.143 / 0.291** (overshoot / settling / ISE / IAE), close to the reference agent's 57.8 % / 1.70 s / 0.142 / 0.266 [@shuprajhaa]. The reference error penalty is so small that the agent hardly notices large errors.
2. **Redesigning the reward.** A 1,000 times larger error penalty made two of three seeds good, but **one seed learned to crash on purpose**, because crashing cost only −20. Charging the worst penalty for every remaining step closed that loophole. An overshoot penalty targeted the reference agent's weakest metric, and narrowing τi to 0.05–0.5 gave **32.0 % / 1.37 s / 0.127 / 0.256, better than the reference agent on all four metrics**.
3. **The time-delay process.** Every version up to this point failed on CS2 (24 agents). The fixed gain ranges contained no stable PID for CS2, whose proportional gain must stay inside 1 < Kp < 3.3 ([@eq:kpmax]). Choosing the ranges per process gave the first working CS2 agent.
4. **One method for all processes.** The anchor mapping ([@eq:anchor]) removed the hand-chosen ranges, a band bonus pushed the settling time down, the checkpoint was chosen on separate validation tests, and the starting exploration noise was reduced from 1 to 0.2. **With this final version (improved_v6b) every CS2 and CS3 seed passed every target, and on CS1 the 5-seed average passed.** Without the validation checkpoint, the score first improves by 20–30 % and later gets worse again.

### Why the time-delay process was hard {#sec:step3}

The versions with the small crash penalty ended up giving no control at all on CS2, and those with the worst-case penalty ended in a large sustained oscillation. Both are what a controller does when no gain in its range is stable: the narrow window of [@eq:kpmax] lay outside the ranges the agent could choose. This is why the final method defines the gains around a working starting PID instead of over a fixed range.


| Version | Change from the previous version | Result (CS1 unless stated: OS / t~s~ / ISE / IAE) |
|---|---|---|
| paper | reference reward and ranges [@shuprajhaa] | 55.4 / 2.23 / 0.143 / 0.291 |
| improved | error penalty 10e², cap 5000 | 2 good seeds; one crashes on purpose |
| improved_v2 | crash costs −5000 per remaining step | 13.7 / 3.43 / 0.113 / 0.318 |
| improved_v3 | + setpoint weight b slider | 13.5 / 3.80 / 0.175 / 0.491, inconsistent |
| improved_v4 | v2 + overshoot penalty 100·ov² | 16.0 / 3.70 / 0.123 / 0.378 (1 seed) |
| improved_v4n2 | τi 0.05–0.5 | **32.0 / 1.37 / 0.127 / 0.256: beats the reference agent on all four** |
| improved_v5 | ranges per process | first working CS2 agent |
| improved_v6 | anchor, band bonus, validation checkpoint | round 1: 0 of 7 runs pass |
| **improved_v6b** | exploration std 0.2 | **meets every target on CS1, CS2, CS3** |
| improved_v6r | random process for every training run | CS4 round 2 |
| improved_v7 | + setpoint weight b, starting at b = 1 | CS4 round 3 |
| **improved_v7b** | anchor includes a starting b | **final agent for CS4 and CS5** |

: Summary of all reward and training versions {#tbl:versions}

## Training on the second-order SIMO processes {#sec:cs5train}

**CS4** took four rounds. The CS1–CS3 recipe alone only tied the classical PID, because that PID already pushes about as hard as the 10 N limit allows. Training on a randomly changed process in every episode (domain randomisation [@tobin]) made the agent more robust, and a fourth output for the setpoint weight b, with a starting b in the anchor, gave the final agent (improved_v7b): **3.1 % overshoot, 0.25 s settling, ISE 1.757, IAE 0.548** (5-seed mean).

**CS5** was trained once with exactly the CS4 recipe; only the process file is new. One seed was trained for 1,000,000 steps, and the checkpoint with the best validation score was kept. ⟦CS5CURVE⟧

## Edge deployment on the STM32 microcontroller {#sec:edge}

The trained controller was ported to C and run on the STM32F407G-DISC1 board [@um1472]: an ARM Cortex-M4F at 168 MHz with a floating-point unit, 1 MB flash and 192 KB RAM [@rm0090], programmed and read through its on-board ST-LINK.

An export script writes each trained agent to a C header (network weights, input scaling, gain mapping and process model). Every sample the C code scales the inputs, every two samples runs the network (3 → 64 → 64 → 3, tanh), maps its outputs to the gains with [@eq:anchor], computes the PID output of [@eq:pid] and steps the process model. The C code gives the same step-test results as Python (largest output difference below 3 × 10⁻⁷).

The final firmware holds the agents of CS1–CS4 at once (75 KB of network weights) and simulates each process on the chip, paced by a 1 ms hardware timer, so the whole loop (sense → decide → act) runs on the microcontroller. The normal computer only reads results from the chip's RAM over the debug link (SWD) and can send commands, such as a new setpoint or a disturbance. Every agent reproduces its Python step test on the chip. The measured timing is given in [@tbl:timing].

| Measurement on the board (4 Dec 2026) | Value |
|---|---|
| One network decision, single-agent firmware (CS1) | 82,818 cycles = 0.49 ms |
| One network decision, four-agent firmware | 555–584 µs (93,000–98,000 cycles at 168 MHz) |
| CPU busy with the active process at real time | about 22–26 % |
| Slowest sample / lost samples | about 1.1 ms / none |
| Firmware size with all four agents | 109 KB flash (of 1 MB), 32 KB RAM |

: Measured timing and size on the STM32F407 {#tbl:timing}

CS5 was added after the board measurements. Its network has the same size as the CS4 agent's (3 → 64 → 64 → 4), so its decision time on the chip is expected to be the same; this is an estimate and is labelled as such in [@sec:edgepc].

## Normal computer-based set-up for the comparison {#sec:pcsetup}

For the edge-versus-computer comparison the same trained agents were run the usual way on a normal computer: in Python, with Stable-Baselines3 and PyTorch, one thread, exactly as in the training and evaluation scripts. Three quantities were obtained:

1. **Computation time on the normal computer (measured).** Each agent's full decision (input scaling, network, gain mapping) was timed 3,000 times after 100 warm-up calls, on an x86-64 Xeon machine running Linux.
2. **Timing jitter of the normal computer (measured).** A Python loop that should wake up every 10 ms was run for 3,000 periods, and the lateness of each wake-up was recorded.
3. **Link delay (assumed).** The normal computer must receive y and send u over a link. For a USB serial link we use two stated values: **2 ms**, the best case with one 1 ms USB full-speed frame in each direction [@usb2], and **16 ms**, the default latency timer of common USB-to-serial converter chips [@ftdi].

The normal computer loop latency is the sum of the link delay, the normal computer computation time and the measured jitter (one jitter sample per control sample). The edge loop latency is the slowest measured decision time on the chip, 0.584 ms. Each process was then simulated with these latencies: the control input computed at sample k reaches the process after the latency, and over each sample the process receives the time-average of the inputs that were active during that sample. With zero latency this simulation reproduces the normal step tests exactly, which was checked for every process.
