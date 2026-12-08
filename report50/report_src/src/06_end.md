# Conclusion and Scope for Future Work {#sec:concl}

## Conclusion

This project designed an RL-tuned PID controller for open-loop unstable processes, based on the m-PPO method of our guide, Dr. Shuprajhaa T., and co-authors [@shuprajhaa], deployed it on a low-cost microcontroller, and compared the proposed edge-deployed RL-PID with the same controller on a normal computer and with the classical PID. The main conclusions are:

1. The proposed RL-PID tracks setpoints better than the classical PID on every process. On the five processes it lowers the overshoot (26.2 % to 15.7 % on the first-order unstable process, 177 % to 83 % with time delay, 134 % to 25 % on the lead–lag process, 16.9 % to 0 % and 29.7 % to 9.3 % on the two SIMO processes) and settles 19–50 % faster. The ISE falls by 19–65 % on the first-order processes and by 1–12 % on the SIMO processes, where the actuator limit sets the error.
2. The method carries over to nonlinear SIMO processes. With a setpoint-weight output and training on randomly changed processes, the same recipe works on both the translational and the rotary SIMO process, the latter with a single training run and no change to the learning code.
3. The agent is robust to model changes. In 200-process Monte Carlo studies it has the lowest median and 90th-percentile ISE on each first-order process and never ran away, and on the translational SIMO process it has the lower ISE in all 49 cells of a grid of process changes.
4. The classical PID rejects load disturbances faster on four of the five processes, because the agents were trained only on setpoint changes. This is the main weakness of the proposed controller.
5. The controller fits a low-cost microcontroller. Four agents run together on an STM32F407 (109 KB of flash, 32 KB of RAM), reproduce the Python results exactly and need 0.56–0.58 ms per decision, at most 6 % of the shortest sample time.
6. Edge deployment gives a better loop than a normal computer. A normal computer computes one decision 3–5 times faster, but its loop latency with a USB link is 4–28 times that of the edge loop. On the slow first-order processes this costs little; on the fast SIMO processes the computer-based RL-PID with a typical link oscillates or loses control, while the edge-deployed RL-PID keeps every process at its designed performance.

## Scope for future work {#sec:future}

- **A physical plant.** Connect the STM32 to a real unstable laboratory process (a magnetic levitation rig, a thermal process or a real rotary pendulum) through its DAC and ADC, which the firmware already supports, and repeat the edge-versus-computer comparison with a measured link instead of assumed link delays.
- **More training cases.** Add load disturbances, downward steps and a range of time delays to training and to the validation tests, which would address the weaker disturbance recovery on the lead–lag process.
- **Setpoint weight on CS1–CS3.** Give the agent b as a fourth output, as done successfully for the SIMO processes.
- **More seeds and hardware runs for CS5**, including its timing on the board, and a second loop for the arm or carriage position of the SIMO processes.
- **Smaller networks.** Fixed-point or pruned networks would fit cheaper microcontrollers and cut the 0.56 ms decision time further.
- **Scalability.** The same firmware design (several agents in flash, one record per process) can serve several loops of a plant from one chip, or be ported to an industrial programmable logic controller.

## Time frame of the project

The project was carried out in the 7th semester, August–December 2026 ([@fig:time]). Process modelling, agent design, training and evaluation, edge deployment on the microcontroller and the edge-versus-computer comparison were all completed in this period.

![Time frame of the project](figures/timeframe.png){#fig:time width=82%}

# References {.unnumbered}

::: REFS :::

# Appendix A: How to reproduce the results {.unnumbered}

All code is in the project repository. Each command is run from the project folder.

| Command | What it produces |
|---|---|
| `grid_search.py cs1` (also cs2 … cs5) | starting (anchor) gains of the agent |
| `train.py cs5 improved_v7b 0 1000000 --select` | one training run (CS5 shown) |
| `evaluate.py cs1` / `targets.py cs1` | step-test table and plot / pass or fail against the targets |
| `robustness.py cs1` / `extra_tests.py cs1` | noise and model mismatch / load disturbance and new setpoints |
| `stress_test.py` / `pendulum_stress.py` | operating envelope and Monte Carlo |
| `stm32\verify_on_pc.py cs1 improved_v6b_seed2` | C code against Python |
| `stm32\multi\build.bat`, `flash.bat`, `bridge\bridge.py` | build, flash and connect the four-agent firmware |
| `report50/edge_pc.py`, `report50/classical_runs.py`, `report50/figs2.py` | edge-versus-computer study, classical PID runs and the per-process figures |

: Commands to reproduce the results {#tbl:cmds}

# Appendix B: Software versions {.unnumbered}

| Package | Version |
|---|---|
| Python / NumPy | 3.14.7 / 2.5.3 (CS5 and the edge study: Python 3.13) |
| PyTorch (CPU) / gymnasium | 2.14.0 / 1.3.0 |
| Stable-Baselines3 / Matplotlib | 2.9.0 / 3.11.2 |
| arm-none-eabi-gcc / STM32CubeF4 | 13.3 (STM32CubeIDE) / 1.28.3 |

: Software versions {#tbl:versions_sw}
