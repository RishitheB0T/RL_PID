
## Running on the microcontroller (edge deployment)

A controller that only runs in Python on a PC is a research result. To show that the RL-tuned PID is practical, we ported it to C and ran it on a low-cost microcontroller.

### Target hardware

| Item | Value |
|---|---|
| Board | STM32F407G-DISC1 (STM32F4 Discovery) [15] |
| Processor | ARM Cortex-M4F with a single-precision floating-point unit, 168 MHz [16] |
| Memory | 1 MB flash, 192 KB RAM |
| Connection to the PC | on-board ST-LINK (USB), used for flashing and debugging |
| Toolchain | arm-none-eabi-gcc 13.3 (from STM32CubeIDE), STM32CubeF4 1.28.3, no IDE project (plain `build.bat`) |

: Target hardware and toolchain

**Why this board.** It is cheap and widely available, has a floating-point unit (the network is computed in float), has enough flash to hold several networks, and its on-board ST-LINK means no extra programmer is needed.

### Stage 1: the controller in plain C

`stm32/export_agent.py` turns a trained agent into a C header: the network weights, the saved input scaling (VecNormalize statistics), the gain mapping, the process model and the Python step-test results. `rl_pid.c` contains the controller in plain C with no hardware code, so the same file can also be compiled and tested on a PC.

What runs on the chip each sample:

1. scale the three inputs with the saved mean and variance (clipped to ±10);
2. every 2 samples, run the network 3 → 64 → 64 → 3 (tanh) and take the action mean, clipped to ±1;
3. map the sliders to Kp, τi, τd (both mappings are supported: the linear ranges of the older versions and the anchor mapping of improved_v6b);
4. compute the PID output;
5. step the simulated process (or, in other build modes, write u to the DAC and read y from the ADC, or exchange them with the PC).

**Decision: single precision (float) for the network.** The network was trained in PyTorch in float, and the Cortex-M4 has a hardware float unit, while double precision would be computed in software.

**Verification.** `verify_on_pc.py` compiles the same C code on the PC and compares it with Python:

| Agent | Python (double) | C (float) | Largest output difference |
|---|---|---|---|
| CS1 improved_v6b seed 2 | 15.1 % / 0.90 s / 0.106 / 0.164 | 15.1 % / 0.90 s / 0.106 / 0.164 | 8.5 × 10⁻⁸ |
| CS2 improved_v6b seed 3 | 83.2 % / 5.70 s / 1.214 / 1.960 | 83.2 % / 5.70 s / 1.214 / 1.960 | 2.8 × 10⁻⁷ |
| CS3 improved_v6b seed 3 | 25.1 % / 7.00 / 1.122 / 1.721 | 25.1 % / 7.00 / 1.122 / 1.721 | 1.4 × 10⁻⁷ |
| CS1 improved_v4n2 seed 0 | 32.0 % / 1.30 s / 0.128 / 0.255 | 32.0 % / 1.30 s / 0.128 / 0.255 | 7.6 × 10⁻⁸ |
| CS2 improved_v5 seed 0 | 87.3 % / 8.30 s / 1.562 / 2.692 | 87.3 % / 8.30 s / 1.562 / 2.692 | 3.2 × 10⁻⁷ |

: The C code gives the same step-test results as the Python agent

The agents used are each process's seed with the best *validation* score, not the best test score.

**Build size.** With the improved_v6b agent: 44,584 bytes of code + 468 bytes of initialised data (about 45 KB of flash) and 3,664 bytes of RAM, with no compiler warnings. The firmware was also run, unchanged, on a simulated STM32F4 Discovery board in the Renode simulator.

### Stage 2: the board as an edge controller (hardware in the loop)

**Idea.** In industry the controller is a separate box next to the plant. To imitate this, a `pc` build mode keeps only the agent and the PID on the board, while the process runs on the PC (`pc_plant.py`). Every sample the PC sends the setpoint and the measured output over a serial line as one text line, and the board answers with the control input and the gains it chose.

| PC sends | Board answers |
|---|---|
| `we` | agent name, sample time, limits, action repeat |
| `Z <y0>` | `Z OK` (reset) |
| `S <r> <y>` | `U <u> <Kp> <tau_i> <tau_d> <cycles>` |

: Hardware-in-the-loop protocol (one text line per message)

**Decision: a text protocol.** It can be typed by hand in a serial terminal, which makes debugging easy, and its speed (115200 baud) is far more than one line per 0.1 s needs.

**Tested without a board:** the board's controller code and protocol were compiled on the PC and driven through the same protocol (`pc_plant.py --sim`). The step tests gave exactly the Python numbers for all three processes. In this mode the firmware is 51,180 bytes of code.

**What happened on the real board.** The board was found, the firmware was built, flashed and verified for all three agents, and Windows showed the ST-LINK virtual COM port. But not one byte arrived. The reason: on the STM32F407G-DISC1 the ST-LINK's virtual COM port is **not wired** to the STM32's USART2 pins (PA2/PA3). The serial route needs a separate 3.3 V USB-to-serial adapter.

**Workaround: read the results from the chip's RAM over the debug cable.** The firmware keeps its step-test results, timing and a log of the live loop in a block of RAM. `read_results.py` finds that block's address in the linker map file and reads it over the ST-LINK (SWD) while the program keeps running. Measured on the chip:

| | On the chip | Python |
|---|---|---|
| CS1 step test (improved_v6b seed 2) | 15.1 % / 0.90 s / 0.106 / 0.164 | 15.1 % / 0.90 s / 0.106 / 0.164 |
| One network decision | 82,818 CPU cycles = **0.49 ms** at 168 MHz | – |
| Share of the 100 ms sample used | about 0.5 % | – |

: Single-agent results read from the chip over the debug cable

![Live loop on the STM32, read from the chip's RAM over the debug cable: setpoint, output and control input of the live loop on the chip (CS1 agent).](figures/stm32_live_loop.png){width=55%}

This experience led directly to the design of Stage 3: if the debug cable can read and write RAM while the program runs, it can carry the whole live interface.

### Stage 3: all four agents on one chip, controlled live from the browser

**Goal.** Hold all four trained agents on the board at once, switch between them instantly, and let a browser page change setpoints, add disturbances, change the process parameters, swap the RL agent for the fixed PID and watch every sample live, with the controller really running on the microcontroller and only the ST-LINK cable connected.

**Browser page** (buttons, plots) ⇄ *WebSocket, JSON* ⇄ **bridge.py on the PC** (reads and writes one block of chip RAM) ⇄ *SWD debug cable, ST-LINK USB* ⇄ **STM32F407** (4 agents, 4 processes, PID, metrics, timing)

#### How it works

1. **Four networks in flash.** Each agent is about 4,600 numbers; four take about 75 KB of the 1 MB flash. The weights are generated from the same model files the browser uses, so the board, the browser and Python run identical agents.
2. **One record per process.** For each case the chip keeps a small record (about 1 KB): process state, PID memory, current gains and live metrics. Switching process only changes *which* record is stepped, so the switch is instant and each process continues where it was left.
3. **The processes are simulated on the chip,** with the same equations as Python: the exact ZOH formula for CS1–CS3 and one RK4 step per sample for the pendulum.
4. **Real time** is paced by the chip's 1 ms SysTick clock; each process advances by its own sample time.
5. **A shared block of RAM** (22.7 KB) is the interface: a *mailbox* (PC → chip: a command code, its numbers and a counter), a *status table* (chip → PC) and a *ring buffer* of the last 256 samples. Between samples the chip checks the counter, carries out a new command and writes the counter back as "answered".
6. **The bridge** (`bridge.py`) reads this block about 30 times a second over SWD and forwards new samples to the browser over a WebSocket; the page's buttons travel the other way into the mailbox.

#### Design choices

| Choice | Reason | Alternatives not taken |
|---|---|---|
| Talk over SWD, not a serial port | The board's serial port is not wired (Stage 2). SWD needs no extra hardware, and reading memory does not stop the program. | UART + USB-serial adapter (extra hardware); USB device mode (much extra code) |
| A shared RAM block with a mailbox | The simplest protocol over memory access: no packet parsing on the chip, one command at a time, a counter tells both sides what is new. Every field is 4 bytes, and the chip writes the layout sizes into the block so a mismatched bridge refuses to connect. | A text protocol (needs a byte stream, which SWD does not provide); semihosting (halts the CPU on every message) |
| Simulate the processes on the chip | Keeps the whole sense → decide → act loop on the microcontroller at its real sample time, with no PC timing in between | A real physical process (none available for four different case studies); process on the PC |
| All four agents in flash | 4 × about 19 KB fits easily; switching is a pointer change | Re-flashing for each agent (about 10 s and loses the state) |
| Same code structure as the browser engine | One design, explained once, and the C code can be tested against the browser sample by sample | A separate design for the chip |
| Network in float, process and PID in double | Network as trained (float) and fast on the FPU; process and PID as in Python and the browser (double), only a few operations per sample | All float (small differences in the process); all double (network about 4× slower) |
| A "twin" run with the other controller | Same process, setpoints, disturbances and noise, controlled by the other controller in lock-step: a fair side-by-side comparison on the chip | Running them one after the other |
| Python bridge + WebSocket | A browser cannot open a USB debug probe; a small local program can, and WebSocket is the standard way to stream to a page | WebUSB (the ST-LINK is not a WebUSB device) |

: Design choices of the multi-agent firmware

The bridge supports several debug links (pyOCD, the OpenOCD inside STM32CubeIDE, or STM32CubeProgrammer), plus two links without a board: the same C code compiled on the PC, and the real firmware file in the Renode simulator.

#### Verification and measured results

`verify_multi.py` compiles the exact C files of the firmware on the PC and checks them against Python (step tests and a scripted scenario with setpoint changes, a kick, a load and a parameter change; largest output difference 1.4 × 10⁻⁶) and against the browser engine in 12 random interactive sessions (largest output difference 1.2 × 10⁻⁷). For the pendulum agent, the setpoint weight b matches Python's at every decision to within 2 × 10⁻⁷.

On the real STM32F407G-DISC1, at start-up the chip runs the step test of every agent and every fixed PID and stores the results in RAM:

| Process | Step test on the chip (OS / ISE) | Python |
|---|---|---|
| CS1 | 15.1 % / 0.106 | same |
| CS2 | 83.2 % / 1.214 | same |
| CS3 | 25.1 % / 1.122 | same |
| Pendulum (agent improved_v6r at the time of the board run) | 16.2 % / 1.865 | same |

: On-chip start-up step tests of the four agents

| Measurement on the board | Value |
|---|---|
| One network decision (4-agent firmware) | 555–584 µs (93,000–98,000 cycles at 168 MHz) |
| CPU busy with the active process at real time | about 22–26 % |
| Slowest sample | about 1.1 ms |
| Lost samples over pyOCD | none |
| Firmware size with all four agents | 109 KB flash (of 1 MB), 32 KB RAM |

: Measured timing and size on the STM32F407

The firmware was afterwards updated with the final pendulum agent (improved_v7b, with the setpoint weight b) and run again on the real board. Its on-chip step test gives Python's 0.0 % overshoot and 0.32 s settling (ISE 1.812), against 4.8 % for the fixed 2-DOF PID twin, as shown in the figure below.

![The live page driving the real board: the pendulum agent and its fixed 2-DOF twin, the gains in use and the on-chip step test.](figures/board_v7b.png){width=62%}

| LED / button | Meaning |
|---|---|
| Green | toggles with every sample of the active process |
| Orange | start-up step tests running; afterwards a short flash per command from the PC |
| Red | the active process ran away |
| Blue | the active process is inside its 2 % band |
| Blue USER button | next process (works without the PC too) |

: Board LEDs and button
