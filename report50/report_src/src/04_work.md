# Experiment and Analysis {#sec:work}

This chapter describes the experimental set-up and the work done: the software tools, the step-by-step development of the agent on the first-order processes, the training on the two SIMO processes, the deployment on the microcontroller and the normal computer-based set-up used for the edge-versus-computer comparison.

## Software tools and experimental set-up

All experiments were run in simulation with the tools of [@tbl:tools]; the hardware experiments used the STM32F407G-DISC1 board described in [@sec:edge]. Every process is one Python file with the same layout (model, sample time, limits, setpoints, test settings), so the learning code, the grid search and all tests work unchanged for every process. Every experiment script writes its table to a text file and its plot to an image, so each number in this report can be traced to a file in the project repository.

| Tool | Version | Used for |
|---|---|---|
| Python / NumPy [@numpy] | 3.14 / 2.5 | process models, PID, metrics, grid search |
| gymnasium [@towers] | 1.3 | the RL environment interface |
| Stable-Baselines3 [@raffin] / PyTorch [@pytorch] | 2.9 / 2.14 (CPU) | PPO training and the agents' networks |
| Matplotlib [@matplotlib] | 3.11 | all plots |
| arm-none-eabi-gcc / STM32CubeF4 | 13.3 / 1.28.3 | firmware build |
| pyOCD / ST-LINK | – | flashing and live memory access over SWD |
| Renode [@renode] | – | running the same firmware on a simulated board |

: Software tools used in the project {#tbl:tools}

Training ran on the CPU. A 1,000,000-step run took 70–85 minutes on an 8-core normal computer (eight runs in parallel) for CS1–CS3, about 13 minutes for one CS4 run and about ⟦CS5MIN⟧ minutes for the CS5 run on a 4-core cloud machine.

## Development of the agent on the first-order processes {#sec:dev}

The work was done in the order below: for each step, the problem we saw, the change we made and the measured result. Every version is one line in the project's version table, so each can be re-trained exactly; all versions are summarised in [@tbl:versions].

### Step 1: reproducing the reference agent

We trained the agent with the reference reward (−min(0.01·e², 5) plus the in-band bonus), its crash penalty of −20, its gain ranges (Kp 0–20, τi 0–2, τd 0–2) and 500,000 steps, for three seeds. **Result (3-seed average on CS1): 55.4 % overshoot, 2.23 s settling, ISE 0.143, IAE 0.291**, against the reference agent's 57.8 % / 1.70 s / 0.142 / 0.266 [@shuprajhaa]. The trained agents behave like the reference agent: a high Kp and a large first-sample spike in u. The reference error penalty is tiny: an error of 0.5 costs only 0.0025 per sample. Overshoot therefore costs the agent almost nothing, which explains its large overshoot.

### Step 2: redesigning the reward

- **A larger error penalty (improved).** Error penalty 10·e² (1,000 times larger), cap 5,000. Two seeds became good, but **one seed learned to crash on purpose**: with a large penalty per sample and only −20 for crashing, ending the episode early was cheaper than staying alive with any error.
- **Closing the crash loophole (improved_v2).** Crashing now costs the worst possible penalty for every remaining step, which makes crashing always the worst outcome. No seed collapsed (13.7 % / 3.43 s / 0.113 / 0.318), but τi was pushed to the top of its range.
- **A setpoint-weight slider (improved_v3).** A fourth slider for b gave inconsistent seeds; the idea was set aside for CS1–CS3 and came back later for CS4 and CS5, where it worked.
- **Penalising overshoot (improved_v4).** The term 100·ov² was added because overshoot was the reference agent's weakest metric (16.0 % / 3.70 s / 0.123 / 0.378).
- **Fixing the gain ranges (improved_v4n, v4n2).** A check with constant gains showed that good controllers need τi near 0.5. Limiting τi to 0.05–0.5 gave **32.0 % / 1.37 s / 0.127 / 0.256, beating the reference agent on all four metrics for each of three seeds**. All CS1 versions are compared in [@fig:cs1all].

The lesson: the gain range is part of the problem definition. An agent pushes against a limit whenever the reward prefers that direction, so the limits must surround the region where good controllers exist.

![All CS1 agents on the step test: the reproduction of the reference agent ("paper"), each improved version and the improved_v4n2 agents](figures/cs1_all_agents.png){#fig:cs1all width=74%}

### Step 3: the time-delay process, and why the earlier versions failed {#sec:step3}

Every version up to v4n2, trained with three seeds each on CS2 with no other change, failed (24 agents). The versions with the small crash penalty ended up giving *no control at all*; those with the worst-case crash penalty ended in a large sustained oscillation. The reason is [@eq:kpmax]: on CS2 a proportional controller is only stable for 1 < Kp < 3.3, and the v4n2 ranges contain no stable PID for CS2 at all. Choosing the ranges per process (improved_v5) gave the first working CS2 agent (103.4 % / 7.37 s / 1.795 / 2.763).

### Step 4: one method for all processes

The method still needed hand-chosen ranges per process, and its seeds were not consistent. After fixing the targets ([@sec:baselines]), three changes were made:

1. **Anchor mapping (improved_v6).** The gains are defined around a starting PID ([@eq:anchor]), so the untrained agent is already a good controller and the anchor comes automatically from each process's offline grid search. A bonus of +1 per sample inside the 2 % band pushes the settling time down.
2. **Checkpoint selection on validation tests.** Every 50,000 steps the agent is scored on three step tests that are *not* the final test (0 → 0.5, 0 → 1.5 and 0.8 → 1.6), and the best checkpoint is kept. Choosing the checkpoint on the final test would be tuning on the test.
3. **Exploring close to the anchor (improved_v6b).** In round 1 (improved_v6) no run passed: PPO starts with an exploration noise of standard deviation 1 on sliders that only span −1 to +1, so the agent's first experiences are of very different, mostly worse, controllers. Reducing the starting noise to 0.2 was the only change in round 2. **Result: on CS2 and CS3 every seed passed every target (5 of 5); on CS1 the 5-seed average passed, and 3 of 5 seeds individually.**

[@fig:curves] shows why the validation checkpoint matters: round 2 improves by 20–30 % and later gets worse again.

![Validation score during training on CS1–CS3 (1 = the anchor PID; below 1 is better). Round 1 (improved_v6, exploration std 1) stays above 1; round 2 (improved_v6b, std 0.2) improves by 20–30 %](figures/training_curves.png){#fig:curves width=94%}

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

## Training on the second-order SIMO processes

### CS4: four training rounds

1. **The CS1–CS3 recipe unchanged (improved_v6b).** The agent **tied** the classical PID (16.1 % / 0.47 s / 1.816), because that PID already pushes about as hard as the 10 N limit allows.
2. **Training on many different processes (improved_v6r).** In every episode the agent gets a randomly changed process (link half-length 0.3–0.75 m, link mass 0.05–0.2 kg, carriage mass 0.6–2.0 kg), a standard technique called *domain randomisation* [@tobin]. On 200 random processes its worst-10 % ISE fell by 20 %.
3. **Letting the agent choose the setpoint weight b (improved_v7).** The overshoot comes from the P term reacting fully to the setpoint jump while the actuator is already at its limit; a smaller b softens that reaction (12.1 % / 0.52 s / 1.830).
4. **Anchor with a starting b (improved_v7b).** Once the agent controls b, its starting point should also include a good b, so the anchor became Kp 8.0, τi 3.1 s, τd 0.06 s, b 0.95, found by the same offline grid search. **Result: 3.1 % overshoot, 0.25 s settling, ISE 1.757, IAE 0.548** (5-seed mean).

### CS5: one training run with the final recipe {#sec:cs5train}

CS5 was trained directly with the final CS4 recipe (improved_v7b), without any change to the learning code: only the process file is new. The offline grid search gave its anchor (⟦CS5PID2⟧ for Kp / τi / τd / b). Domain randomisation varied the link mass (0.016–0.034 kg), the link length (0.10–0.16 m) and the arm mass (0.07–0.13 kg); the three validation tests (0 → 1.5°, 0 → 3.5°, 1.5° → 3.0°) were also run on three changed processes. One seed (seed 0) was trained for 1,000,000 steps. [@fig:cs5curve] shows the validation score: ⟦CS5CURVE⟧

![Validation score of the CS5 agent during training (1 = its anchor PID; below 1 is better). The checkpoint with the lowest score is the one used](figures/cs5_training.png){#fig:cs5curve width=78%}

**About the supplied rotary-process study.** Before this work, an earlier notebook study of the same process class (a PPO-supervised PID against a classical PI with Kp = 3 and τi = 1.25) was available as a separate report. It gives only summary numbers, no time responses and no timing, and its classical PI numbers (48.8 % overshoot, 4.0 s settling, ISE 0.401, IAE 0.914) are identical to those of the same classical PI on CS1 ([@tbl:cs1to3]), which suggests that its baseline was run on the first-order model. For these reasons CS5 was rebuilt here from a published model, so that it can be scored, plotted and deployed exactly like the other four processes.

## Edge deployment on the STM32 microcontroller {#sec:edge}

To show that the RL-tuned PID is practical, we ported it to C and ran it on a low-cost microcontroller, the STM32F407G-DISC1 board [@um1472] ([@tbl:hw]). It is cheap, it has a floating-point unit, it has enough flash for several networks, and its on-board ST-LINK means that no extra programmer is needed.

| Item | Value |
|---|---|
| Board | STM32F407G-DISC1 (STM32F4 Discovery) [@um1472] |
| Processor | ARM Cortex-M4F with single-precision floating-point unit, 168 MHz [@rm0090] |
| Memory | 1 MB flash, 192 KB RAM |
| Connection to the normal computer | on-board ST-LINK (USB), for flashing and debugging |
| Toolchain | arm-none-eabi-gcc 13.3, STM32CubeF4 1.28.3, plain build script |

: Target hardware and toolchain {#tbl:hw}

### Stage 1: the controller in plain C

An export script turns a trained agent into a C header (network weights, the saved input scaling, the gain mapping, the process model and the Python step-test results). The controller code has no hardware dependence, so the same file is compiled and tested on a normal computer. Each sample it (1) scales the three inputs with the saved mean and variance; (2) every 2 samples runs the network 3 → 64 → 64 → 3 (tanh) and takes the action mean; (3) maps the sliders to the gains ([@eq:anchor]); (4) computes the PID output of [@eq:pid]; and (5) steps the simulated process. The network runs in single precision, as trained, on the chip's hardware floating-point unit; the process and PID run in double precision, as in Python.

| Agent | Python (double) | C (float network) | Largest output difference |
|---|---|---|---|
| CS1 improved_v6b seed 2 | 15.1 % / 0.90 s / 0.106 / 0.164 | 15.1 % / 0.90 s / 0.106 / 0.164 | 8.5 × 10⁻⁸ |
| CS2 improved_v6b seed 3 | 83.2 % / 5.70 s / 1.214 / 1.960 | 83.2 % / 5.70 s / 1.214 / 1.960 | 2.8 × 10⁻⁷ |
| CS3 improved_v6b seed 3 | 25.1 % / 7.00 / 1.122 / 1.721 | 25.1 % / 7.00 / 1.122 / 1.721 | 1.4 × 10⁻⁷ |

: The C code gives the same step-test results as the Python agent {#tbl:cpy}

As [@tbl:cpy] shows, the C code gives exactly the Python step-test results. The deployed agent of each process is its seed with the best *validation* score.

### Stage 2: reading results from the chip over the debug link

The first firmware kept only the agent and the PID on the board while the process ran on the normal computer, exchanging one text line per sample over a serial port. On this board, however, the ST-LINK's virtual COM port is not wired to the STM32's USART2 pins [@um1472], so the serial route needs a separate USB-to-serial adapter. Instead, the firmware keeps its step-test results, timing and a log of the live loop in a block of RAM, which the normal computer reads over the ST-LINK debug link (Serial Wire Debug, SWD) while the program keeps running ([@fig:liveloop]). On CS1, one network decision took **82,818 CPU cycles = 0.49 ms** at 168 MHz.

![Live loop on the STM32, read from the chip's RAM over the debug link: setpoint, output and control input (CS1 agent)](figures/stm32_live_loop.png){#fig:liveloop width=60%}

### Stage 3: four agents on one chip, controlled live

The final firmware holds the agents of CS1–CS4 at once and lets a browser page change setpoints, add disturbances, change process parameters and swap the RL agent for the classical PID, with only the ST-LINK cable connected. The data path is: browser page ⇄ WebSocket ⇄ bridge program on the normal computer ⇄ SWD over USB ⇄ STM32F407.

- **Four networks in flash** (about 4,600 numbers each, 75 KB in total).
- **One record per process** (about 1 KB: process state, PID memory, gains, live metrics), so switching process is instant.
- **The processes are simulated on the chip** with the same equations as Python, paced by the 1 ms SysTick timer at each process's own sample time. The whole loop (sense → decide → act) therefore runs on the microcontroller, with no normal computer timing inside it.
- **A shared RAM block** (22.7 KB) is the interface: a mailbox for commands, a status table and a ring buffer of the last 256 samples, read by the bridge about 30 times a second.
- **A "twin" run** with the other controller in lock-step gives a fair side-by-side comparison on the chip.

The chip runs the step test of every agent at start-up ([@tbl:chip4]); the measured timing is given in [@tbl:timing].

| Process | Step test on the chip (OS / ISE) | Python |
|---|---|---|
| CS1 (FOUP) | 15.1 % / 0.106 | same |
| CS2 (FOUPTD) | 83.2 % / 1.214 | same |
| CS3 (lead–lag) | 25.1 % / 1.122 | same |
| CS4 (SIMO, translational), improved_v6r | 16.2 % / 1.865 | same |
| CS4 (SIMO, translational), final improved_v7b | 0.0 % / 1.812 | same |

: On-chip start-up step tests {#tbl:chip4}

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

1. **Computation time on the normal computer (measured).** Each agent's full decision (input scaling, network, gain mapping) was timed 3,000 times after 100 warm-up calls, on an x86-64 Xeon machine running Linux. The median, the 99th percentile (p99) and the maximum are reported.
2. **Timing jitter of the normal computer (measured).** A Python loop that should wake up every 10 ms was run for 3,000 periods, and the lateness of each wake-up was recorded. This is the extra delay a general-purpose operating system adds to a periodic control task.
3. **Link delay (assumed).** The normal computer must receive y and send u over a link. For a USB serial link we use two stated values: **2 ms**, the best case with one 1 ms USB full-speed frame in each direction [@usb2], and **16 ms**, the default latency timer of common USB-to-serial converter chips [@ftdi]. A sweep from 0 to 40 ms covers other links.

The normal computer loop latency is the sum of the link delay, the normal computer computation time and the measured jitter (one jitter sample per control sample). The edge loop latency is the slowest measured decision time on the chip, 0.584 ms. Each process was then simulated with these latencies: the control input computed at sample k reaches the process after the latency, and over each sample the process receives the time-average of the inputs that were active during that sample. With zero latency this simulation reproduces the normal step tests exactly, which was checked for every process.
