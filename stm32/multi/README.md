# All four RL agents on one STM32, switched live from the browser

The STM32F407 board holds **all four trained agents at once** (CS1, CS2, CS3 and the inverted
pendulum), each with its own process simulated on the chip. From the browser you switch between
them instantly, change the setpoint, push the process with disturbances, change its parameters, swap
the RL agent for the best fixed PID, and watch every sample live, while the controller really
runs on the microcontroller. The only cable is the ST-LINK USB cable already used for flashing.

```
 browser (showcase/live)  ⇄ WebSocket ⇄  bridge.py (PC)  ⇄ debug cable (SWD) ⇄  STM32F407
 buttons, sliders, plots     JSON        reads/writes one     ST-LINK USB         4 agents + 4 plants
                                         block of chip RAM                        PID, metrics, timing
```

## How it works, in plain words

**1. Four "brains" in flash, one active at a time.** Each trained agent is a small neural network:
3 inputs → 64 → 64 → 3 outputs (4 for the pendulum agent, whose 4th output is the setpoint weight b), about 4,600 numbers. Four of them take about 75 KB of the chip's
1 MB of flash. The weights are copied from the same files the browser showcase uses
(`showcase/models/<case>.json`) by `export_models_c.py`, so the board, the browser and Python run
the same agents.

**2. One "process + controller" bundle per case study, all kept in memory.** For each case the
chip keeps a small record (`hw_sim_t`, about 1 KB): the process state, the PID memory, the gains
the agent chose last, and the live metrics. Switching process only changes *which* record is
stepped. Nothing is loaded or reset, so the switch is instant and each process continues where it
was left. This is the same design as the browser engine (`showcase/engine/sim.js`), translated line
by line into C (`hw_core.c`).

**3. The process is simulated on the chip.** For CS1-CS3 the process is the exact sampled version
of its transfer function, one line per sample: `y[k+1] = A·y[k] + B·u[k−d]` (A, B from the pole
and gain, d = dead time in samples). The pendulum uses the standard cart-pole equations, integrated
with one Runge-Kutta (RK4) step per sample. These are the same equations as `cases/csN.py`.

**4. Real time.** The chip's 1 ms clock (SysTick) paces everything. Each process advances by its
own sample time (CS1/CS2 0.1 s, CS3 1 time unit, pendulum 0.02 s), times the speed chosen on the
page. Every `action_repeat` samples the network picks new gains; every sample the PID computes the
control input; then the process moves one step.

**5. Talking to the PC through the debug cable.** The chip keeps one block of RAM, `hw_shared`
(22.7 KB), split into three parts:
- a **mailbox** (PC → chip): the PC writes a command code and its numbers, then increases a
  counter. Between two samples the chip sees the new counter, carries out the command, and copies the
  counter into an "answered" field. The PC waits for that answer.
- a **status table** (chip → PC): setpoint, parameters, controller, and the live metrics of each process.
- a **ring buffer** of the last 256 samples (chip → PC), plus a counter of how many were written.
  The PC reads only the new ones.

The PC reads and writes this RAM over **SWD**, the two-wire debug interface every Cortex-M chip
has and the ST-LINK uses for flashing and debugging. The Cortex-M debug port can read and write
memory *while the program runs*, without stopping it.

**6. The bridge and the page.** `bridge/bridge.py` reads the block about 30 times a second and
forwards the new samples and the status to the browser over a WebSocket (a two-way connection
between a web page and a local program). The page's buttons go the other way, into the mailbox.
`showcase/engine/hardware.js` makes the board look exactly like the browser simulation
(`connectHardware()` has the same API as `createShowcase()`), so the dashboard can switch between
"simulated in the browser" and "live on the STM32" without other changes.

## Why these choices (what to say when asked)

| Choice | Why | Alternatives we did not take |
|---|---|---|
| **Talk over SWD (the debug cable), not a serial port** | The board's ST-LINK serial port is not wired to the STM32's UART pins on this board, so serial needs an extra USB-serial adapter. SWD needs no extra hardware, and the same cable flashes the chip. Reading memory over SWD does not stop the program. | UART + USB-serial adapter (extra hardware and wiring); USB device mode on the STM32 (a lot of extra USB code). |
| **A shared RAM block with a mailbox** | It is the simplest protocol possible over memory access: no packet parsing on the chip, one command at a time, and a counter tells both sides when something is new. Every field is 4 bytes, so the PC and the ARM chip agree on the layout, and the chip writes the sizes into the block so a mismatched bridge refuses to connect. | A text protocol (needs a byte stream, which SWD does not give); semihosting (halts the CPU on every message). |
| **Simulate the processes on the chip** | The four processes are mathematical models (the same ones the agents were trained on). Simulating them on the chip keeps the whole control loop (sense → decide → act) on the microcontroller, at its real sample time, with no PC timing in between. The earlier hardware-in-the-loop mode (process on the PC) is still available in `stm32/` for the single-agent firmware. | A real physical process (none available for four different case studies); process on the PC (the PC's timing and the link speed would be part of the loop). |
| **All four agents in flash at once** | 4 × ~19 KB fits easily in 1 MB. Switching is then a pointer change: instant, no re-flashing. | Flashing a new agent each time (takes ~10 s and loses the state). |
| **The same code structure as the browser engine** | One design, explained once. It also lets us test the C code against the browser engine sample by sample. | A separate design for the chip (two things to explain and test). |
| **Network in float, process and PID in double** | The network was trained in PyTorch in float (32-bit), and the Cortex-M4 has a float unit: 0.56-0.58 ms per decision, measured on the board. The process and PID were simulated in double (64-bit) in Python and in the browser, so the chip does the same; they are only a few operations per sample. | All float (small differences from Python in the process); all double (the network would take ~4× longer). |
| **A "twin" run with the other controller** | The same process, same setpoints, same disturbances, same noise, controlled by the other controller in lock-step, so RL vs fixed PID is a fair side-by-side comparison on the chip. | Running them one after the other (the conditions would not be identical). |
| **Python bridge + WebSocket** | A browser cannot open a USB debug probe; a small local program can. WebSocket is the standard way for a page to get a live stream from a local program. | Web USB (the ST-LINK is not a WebUSB device; would need its own driver code in the page). |

## How we know it is right

`verify_multi.py` compiles the exact C files the firmware uses on the PC and checks them:
1. against **Python** (`showcase/models/ref/<case>.json`): the step tests with the RL agent and the
   fixed PID, and a scripted scenario with setpoint changes, a kick, a load and a parameter change.
   Largest output difference: 1.4 × 10⁻⁶ (tolerance 10⁻⁵). The pendulum agent's step test on the
   chip code gives Python's 0.0 % / 0.32 s / ISE 1.812, and its setpoint weight b matches Python's at every decision
   (largest difference 2 × 10⁻⁷).
2. against the **browser engine**, sample by sample, in 12 random interactive sessions (all four
   processes; noise, impulses, taps, parameter changes, controller swaps, twin on/off, resets).
   Largest output difference: 1.2 × 10⁻⁷; the live metrics agree too.

At start-up the board itself runs the step test of every agent and every fixed PID and keeps the
results in RAM: the bridge prints them next to Python's numbers, and the page shows them.
Restart (↻ or R) replays exactly that step test (one sample at rest with setpoint 0, then the step), on
the chip and in the browser, so the live metrics after a restart equal the step-test table.

**The pendulum agent improved_v7b (also sets the setpoint weight b).** The PID's proportional part is
`Kp·(b·r − y)`: with b < 1 a setpoint change gives a smaller kick, so less overshoot. The agent's 4th output a4
sets `b = (a4 + 1) / 2` (0 to 1); the fixed PID it races against is the best fixed **2-DOF** PID
(Kp 8, τi 3.1, τd 0.06, fixed b = 0.95). Both are in `hw_models.c`; the samples and the status carry b
(shared-RAM layout 2, so an older bridge refuses a new firmware and the other way round). On the simulated
board (`--link host`): step test 0.0 % / ISE 1.812 (fixed 2-DOF PID 4.8 % / 1.733, = Python), and the
"Heavy cart + long pole" preset (cart 1.8 kg, pole 0.7 m) gives 14.2 % vs 38.4 % overshoot, as in the browser.

**On the real board (STM32F407G-DISC1, 4 Dec 2026, previous pendulum agent improved_v6r):** all four step tests equal Python's (CS1 15.1 %,
CS2 83.2 %, CS3 25.1 %, pendulum 16.2 %); one network decision 555-584 µs (93-98 k cycles at 168 MHz);
CPU busy about 22-26 %; slowest sample about 1.1 ms; no lost samples over pyOCD.
The same firmware (.elf) was also run on a simulated STM32F4 Discovery (Renode): it starts, its
step tests give the Python numbers (CS1 15.1 % / ISE 0.106, CS2 83.2 % / 1.214, CS3 25.1 % / 1.122),
and it answers the bridge's commands (switch, tap, controller, parameter).

## Run it

On the laptop, from the project folder, with the board on the ST-LINK USB port:

```
python stm32\multi\export_models_c.py          (only after a model changes)
stm32\multi\build.bat
stm32\multi\flash.bat
pip install websockets pyocd
python stm32\multi\bridge\bridge.py
```
then open **http://localhost:8000/live/**. Close STM32CubeIDE's debugger first (only one program
can use the ST-LINK at a time). The bridge tries pyOCD, then the OpenOCD inside STM32CubeIDE, then
STM32CubeProgrammer (slow, about one update per second); force one with `--link pyocd|openocd|cubeprog`.

Without a board: `--link host` (the same C code on the PC, needs gcc) or `--link renode`
(the real .elf on a simulated board; Renode runs slower than real time).

| LED / button | Meaning |
|---|---|
| Green (PD12) | Toggles with every sample of the active process |
| Orange (PD13) | Start-up step tests running; afterwards a short flash per command from the PC |
| Red (PD14) | The active process ran away (restart it from the page) |
| Blue (PD15) | The active process is inside its 2 % band |
| Blue USER button | Next process (works without the PC too) |

## Files

| File | What it does |
|---|---|
| `hw_core.h/.c` | The four processes, PID, network, metrics, twin (port of `showcase/engine`) |
| `hw_models.c` | GENERATED: weights and process table (`export_models_c.py`) |
| `hw_app.h/.c` | Real-time stepping, the shared RAM block, the mailbox |
| `main_multi.c` | STM32 start-up: clock, LEDs, button, then `hw_app_poll()` forever |
| `build.bat`, `flash.bat` | Build and flash on Windows (STM32CubeIDE's compiler and programmer) |
| `verify_multi.py`, `host/` | Checks against Python and the browser engine |
| `bridge/bridge.py` | The PC program: board ⇄ WebSocket, serves the page |
| `bridge/board.py`, `layout.py`, `links.py` | The RAM block in Python; pyOCD / OpenOCD / CubeProgrammer / host / Renode links |
| `../../showcase/engine/hardware.js` | `connectHardware()`: the board with the engine's API |
| `../../showcase/index.html?board` | The live page: the showcase page with the board as its data source (`showcase/live/` redirects there) |

Measured sizes: 109 KB flash (of 1 MB), 32 KB RAM (of 128 KB), with all four trained agents
(pendulum: `improved_v7b_seed2`). After a model changes, re-run `export_models_c.py`, build and flash.

## WebSocket protocol (ws://localhost:8765, JSON)

Bridge → page: `hello` (processes on the chip with their on-chip step tests, history), then `tick`
about 30×/s (`samples`: new samples in the engine's Sample format with `proc`; `status`: active
process, speed, CPU load, and per process setpoint, params, controller, metrics), `event` (marker
for plots), `ack` (answer to a command), `error`.

Page → bridge: `{"id": 1, "cmd": "...", "proc": "cs2" (optional, default the active one), ...}` with
`cmd` = `switch`, `setpoint`/`kick`/`tap`/`load`/`noise` (`value`), `impulse` (`value`, `seconds`),
`param` (`key`, `value`), `resetParams`, `controller` (`"rl"|"fixed"`), `fixedGains` (`Kp`, `tau_i`,
`tau_d`), `compare`/`pause`/`runAll` (`true|false`), `reset` (`setpoint` optional), `speed` (`value`).
