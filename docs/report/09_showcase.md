
## Interactive showcase

To demonstrate the project to a general audience, we built a browser-based showcase in which the trained agents control the four processes live, side by side with the best fixed PID.

**The principle:** the browser runs the same mathematics as the Python project, with the same trained networks, and a script proves that the numbers match Python to about one part in a million. The pictures only draw the output; they never change it.

![The showcase: the pendulum agent (cyan) against the best fixed 2-DOF PID (orange), with the plots of the output, the control input, the gains in use and the live scoreboard.](figures/pendulum_v7b.png){width=62%}

### Architecture

| Part | What it does |
|---|---|
| Engine (`showcase/engine/`) | Simulates the four processes, runs the PID and the trained agent, scores the response. Plain JavaScript, no libraries. |
| Models (`showcase/models/`) | The trained agents, exported from the Python files to JSON: weights, input scaling and gain mapping. No retraining or approximation. |
| Dashboard (`showcase/index.html`, `ui/`) | Draws the animation, plots and scoreboard and turns clicks into engine calls. |

: Parts of the interactive showcase

**Why a web page.** It runs on any laptop with a browser: no Python environment, no installation and no internet once loaded, which makes it safe for a viva or an exhibition stand. **Why no libraries.** Every line can be read and explained; plots and animations are drawn directly on an HTML canvas.

### Same maths as Python

- CS1–CS3 use the exact ZOH formula y[k+1] = A·y[k] + B·u[k − d]; the dead time of CS2 is a queue of the last four inputs.
- The pendulum uses the same cart-pole equations with one RK4 step per sample.
- The PID is a line-by-line port of `core/pid.py`.
- The network uses the saved input scaling, two tanh layers of 64 and the action mean, computed in 32-bit floats (`Math.fround`) like PyTorch.

`showcase/engine/verify.mjs` replays Python reference runs (a step test with the agent, a step test with the fixed PID, and a scripted scenario with setpoint changes, a kick, a load disturbance and a parameter change) and compares every sample:

| Process | Largest output difference | Step test, browser = Python (OS / ts / ISE) |
|---|---|---|
| CS1 | below 10⁻⁶ | 15.1 % / 0.9 s / 0.106 |
| CS2 | 1.4 × 10⁻⁸ | 83.2 % / 5.7 s / 1.214 |
| CS3 | 2.0 × 10⁻⁸ | 25.1 % / 7 / 1.122 |
| Pendulum | below 10⁻⁶ | 0.0 % / 0.32 s / 1.812 |

: Browser engine against Python, sample by sample

### A finding from building the showcase: decision timing

The agent picks new gains every two samples. In training and in the Python step test, a setpoint change always arrived at the same point of that two-sample cycle, one sample after a decision. While testing the showcase we found that the agents are **sensitive to this timing**: the same step arriving one sample earlier gave CS1 28.7 % overshoot instead of 15.1 %, and CS3 152 % instead of 25 %. CS2 was not affected. The agents had simply never been trained on the other timing.

**Decision.** The engine applies a new setpoint at the trained point of the cycle; the wait is at most one sample (0.1 s for CS1/CS2, 0.02 s for the pendulum). This reproduces the conditions the agents were tested under. Disturbances are *not* delayed, because real disturbances arrive whenever they like. The STM32 firmware uses the same rule, so the board and the browser agree sample by sample. This is reported as a limitation (Section 5.8): a future version should be trained with setpoint changes at random points of the cycle.

### A fair race

- **The opponent** is the best fixed PID of each process (for the pendulum, the best fixed 2-DOF PID). The agent's gain mapping is centred on exactly this controller, so the race measures one thing only: what is gained by re-tuning the gains live instead of fixing them.
- **Lock-step:** both controllers get identical setpoints, kicks, parameter changes and even the same noise samples (the noise generator is seeded). Any difference on screen comes from the controller, not from luck.
- **Scores** are computed per segment from the last setpoint change or disturbance, with the same definitions as the Python code, using the true output.

### Visual design choices

| Process | Picture | Why |
|---|---|---|
| CS1 | ball held by an electromagnet | Magnetic levitation is the textbook unstable process. It is labelled as an analogy: a real maglev is second order. |
| CS2 | the same, plus a long cable | Makes the dead time visible: each pulse on the cable is a control input still in the delay queue. |
| CS3 | reactor and thermometer | A runaway exothermic reaction is the classic unstable process in chemical engineering; labelled as an analogy. |
| Pendulum | cart and pole | The real system, drawn to scale from the simulated state; the camera follows the cart. |

: Visual design choices of the showcase

Each signal always has the same colour (RL agent cyan, fixed PID orange, setpoint white dashed, control effort purple), and the page itself is neutral grey so that only the data carries colour. A **Physics** window shows the equations of the current process filled in with live values, and a separate page presents the full derivations of Section 4.3.

![CS2 with its dead time drawn as pulses travelling down the cable.](figures/cs2_levitation_delay.png){width=48%}

### Controls

The viewer can change the setpoint, kick the output, add sensor noise, change the process parameters live (the agents were trained on the nominal process, so this tests robustness), run preset scenarios taken from the robustness study, show or hide the fixed-PID twin, and start an automatic tour.

### Live mode with the real board

The same page can use the STM32 board as its data source instead of the browser engine. `hardware.js` gives the board exactly the same programming interface as the simulation, so the dashboard switches between "simulated in the browser" and "live on the STM32" without other changes. The page then also shows the CPU load, the lost-sample count and the on-chip step-test results.

### A physics lesson from a live run

During a live run on the board with cart friction switched on and a 5° lean, the RL agent's pole fell at t = 17.3 s. It looked like a bug, but the analysis in Section 4.3.4 showed it is physics: with friction, holding a lean needs a force that grows with the cart's speed, and at 17.3 s it reaches the 10 N limit, after which no controller can hold the pole. The chip and the browser give the same trajectory sample by sample, and the fixed PID falls at almost the same time (without noise 18.8 s for the agent and 18.7 s for the fixed PID; with noise 0.05°, 17.3 s and 17.8 s). Noise only brings the fall forward, because noisy readings make u hit the ±10 N limit more often (about 30 % of samples instead of 10 %).
