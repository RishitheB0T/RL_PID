# Conclusion and Scope for Future Work {#sec:concl}

## Conclusion

This project reproduced the RL-tuned PID of our guide, Dr. Shuprajhaa T., and co-authors [@shuprajhaa], improved it through a sequence of measured design decisions, applied it to five open-loop unstable processes, deployed it on a microcontroller, and compared the edge deployment with running the same controller on a normal computer. The main conclusions are:

1. **The RL-tuned PID beats classical PID on every process.** Relative to classical PID it reduces the overshoot by 25–81 %, the settling time by 14–50 %, the ISE by 3–63 % and the IAE by 9–52 % across the five processes. On the three first-order processes it meets every target fixed before training: it beats every published tuning rule for unstable processes on all four metrics, and the reference agent on all four metrics (with about ten times lower ISE on the lead–lag process).
2. **The method carries over to nonlinear SIMO processes.** With a setpoint-weight output and training on randomly changed processes, the agent cuts the overshoot of the classical PID from 15.9 % to 3.1 % on the translational SIMO process and from 28.1 % to 7.1 % on the rotary SIMO process, which was trained with a single run and no change to the learning code.
3. **The result is robust.** The agent has the lowest median and 90th-percentile ISE in a 200-process Monte Carlo study on each first-order process, never ran away, and on CS2 and CS3 moves the actuator much less than the classical PID.
4. **The controller fits a low-cost microcontroller.** All four deployed agents run together on an STM32F407 (109 KB of flash, 32 KB of RAM), reproduce the Python results exactly, and need 0.56–0.58 ms per decision, at most 6 % of the shortest sample time.
5. **Edge deployment gives a better loop than a normal computer.** A normal computer computes one decision 3–5 times faster, but a normal computer-based loop adds a link delay and operating-system jitter: its loop latency is 4–28 times that of the edge loop. On the slow first-order processes this costs little, but on the fast SIMO processes the normal computer-based loop doubles the tracking error, multiplies the disturbance error by up to 9, or loses the process altogether, while the edge loop keeps every process at its designed performance.

## Scope for future work {#sec:future}

- **A physical plant.** Connect the STM32 to a real unstable laboratory process (a magnetic levitation rig, a thermal process or a real rotary pendulum) through its DAC and ADC, which the firmware already supports, and repeat the edge-versus-computer comparison with a measured link instead of assumed link delays.
- **More training cases.** Add load disturbances, downward steps and a range of time delays to training and to the validation tests, which would address the weaker disturbance recovery on the lead–lag process.
- **Setpoint weight on CS1–CS3.** Give the agent b as a fourth output, as done successfully for the SIMO processes.
- **More seeds and hardware runs for CS5**, including its timing on the board, and a second loop for the arm or carriage position of the SIMO processes.
- **Smaller networks.** Fixed-point or pruned networks would fit cheaper microcontrollers and cut the 0.56 ms decision time further.
- **Scalability.** The same firmware design (several agents in flash, one record per process) can serve several loops of a plant from one chip, or be ported to an industrial programmable logic controller.

## Time frame of the project

The project spans the 7th semester (August–December 2026) and the 8th semester (January–May 2027) ([@fig:time]). Modelling, training and evaluation are complete, and edge deployment and the edge-versus-computer comparison were completed in December 2026. Real-time validation on a laboratory process and the final analysis are planned for the 8th semester.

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
| `report50/edge_pc.py`, `report50/pid_vs_rl.py`, `report50/figs.py` | edge-versus-computer study, five-process comparison and their figures |

: Commands to reproduce the results {#tbl:cmds}

# Appendix B: Software versions {.unnumbered}

| Package | Version |
|---|---|
| Python / NumPy | 3.14.7 / 2.5.3 (CS5 and the edge study: Python 3.13) |
| PyTorch (CPU) / gymnasium | 2.14.0 / 1.3.0 |
| Stable-Baselines3 / Matplotlib | 2.9.0 / 3.11.2 |
| arm-none-eabi-gcc / STM32CubeF4 | 13.3 (STM32CubeIDE) / 1.28.3 |

: Software versions {#tbl:versions_sw}
