
## Verification and testing

The results rest on several independent layers of checking.

| Check | What it shows |
|---|---|
| Replay of the authors' recorded gains through our PID and process models (CS1, CS3) | Our simulation equals theirs: output within 1.3 × 10⁻¹⁵, control input within 5.7 × 10⁻¹⁴ |
| Tuning-rule test | Our implementation of Kaya's rules reproduces the paper's worked examples within 0.4 % |
| RK4 test (pendulum) | One RK4 step agrees with 2,000 small Euler steps within 10⁻⁶; the unstable pole matches the formula (3.97 rad/s) |
| Validation-score test | The metrics used for checkpoint selection equal the step-test metrics on the 0 → 1 test |
| C = Python (`verify_on_pc.py`) | The single-agent C controller gives the same step tests; largest output difference 3.2 × 10⁻⁷ |
| C = Python and C = browser (`verify_multi.py`) | The four-agent firmware code matches Python (1.4 × 10⁻⁶) and the browser engine in 12 random sessions (1.2 × 10⁻⁷) |
| Browser = Python (`verify.mjs`) | The showcase engine matches Python sample by sample (about 10⁻⁶ or better) |
| On-chip start-up step tests | The real board reproduces the Python step-test numbers for all four agents |
| Renode simulation | The unchanged firmware file runs on a simulated STM32F4 Discovery and gives the Python numbers |
| 35 automatic unit tests (`tests/`) | Models, measured results, tuning rules, v6 logic, CS4 and C/Python agreement stay correct after every change |

: Verification checks of the project

**Fairness rules followed throughout:** RL results are averages over all trained seeds (no best-seed picking); checkpoints are chosen on validation tests and the final test is used only once; targets were fixed before training and the number of rounds limited in advance; the fixed baselines are tuned on the very test they are scored on, which favours them; and the authors' agent is scored from their own result files with the same scoring code as every other controller.

## Discussion

### What made the difference

Three ideas made the largest difference:

1. **Make failure the worst outcome.** With the authors' small crash penalty, an agent can learn that crashing early is cheaper than tracking badly (improved seed 2 on CS1), or that doing nothing is safest (every small-penalty agent on CS2). Charging the worst-case penalty for every remaining step removed this loophole.
2. **Search where good controllers exist.** The agents pushed their gains against the range limits whenever the limits excluded the good region (τi on CS1, Kp on CS2). The fixed-gain check, and later the anchor mapping centred on the best fixed PID, put the search in the right place.
3. **Start from a good controller and stay near it.** Anchoring the gains on the best fixed PID means the untrained agent is already a good controller. Small exploration noise keeps it close enough to improve rather than wander. Choosing the checkpoint on validation tests catches the late-training decline.

The agent's advantage over a fixed PID comes from **gain scheduling inside one response**: mainly a weak integral action while the output rises, then a stronger one as it approaches the setpoint. A fixed PID must compromise between these two needs.

### How strong is the result?

- Against the **base paper**, the improvement is large and consistent: on CS3 the overshoot is three times lower and the settling time, ISE and IAE are 9–10 times lower.
- Against the **published rules for unstable processes**, the agent wins on all four metrics on all three processes, and is much more robust (the rules oscillate under several model changes).
- Against the **best fixed PID**, tuned on the test itself, the agent wins on ISE and IAE on all three processes and in 161 of 171 envelope cells, and uses less control effort.
- The **best fixed 2-DOF PID** remains a very strong opponent. On CS1–CS3, where the agent does not choose b, the fixed 2-DOF PID has lower error on the nominal test. On the pendulum, where the agent does choose b, the two tie on ISE while the agent halves the typical overshoot and handles heavy, long pendulums better. This suggests that giving the agent the setpoint weight is the most promising next step for CS1–CS3 as well.

### Practicality

The trained network has about 4,600 parameters. On a 168 MHz Cortex-M4 one decision takes about 0.5–0.6 ms, a small fraction of a 100 ms sample, and four agents fit in about 109 KB of flash. An RL-tuned PID is therefore realistic for an ordinary embedded controller, with no PC in the loop.

## Limitations

1. **Seeds.** 5 seeds for improved_v6b and the pendulum versions; 3 for the earlier versions (improved_v4: one seed; round-1 improved_v6: 3 / 2 / 2 seeds, because the rest were stopped).
2. **Not every CS1 seed passes.** 2 of 5 improved_v6b seeds miss the 1.40 s settling target (1.50 s and 1.60 s). The round budget was used up, so CS1 is reported as it stands.
3. **Steps down.** On a step down the best fixed PID is better on all three processes. The validation tests were all upward steps.
4. **Load disturbances.** Disturbances were never in training. On CS3 the agents recover more slowly than the fixed controllers (6.2 against 3–4 time units).
5. **CS2 with a longer dead time.** At 0.5 s dead time and K = 1.2, improved_v6b overshoots more than improved_v5. CS2 also still overshoots strongly in absolute terms (about 90 %), as dead time on an unstable process is hard for any PID.
6. **Decision timing.** The agents expect setpoint changes at one point of their two-sample decision cycle (Section 5.5.3).
7. **The fixed 2-DOF PID** has lower error than the RL agents on the nominal CS1–CS3 tests; on the pendulum the ISE is a tie.
8. **The published rules are continuous-time rules on a discrete loop.** Two of the four oscillate on CS1 and CS3 at these sample times. Because the targets use the best value per metric, this does not lower the bar.
9. **Settling under noise.** With sensor noise the 2 % settling time stops separating the controllers.
10. **Simulation only.** All processes are mathematical models. The controller runs on real hardware, but it controls simulated processes, not a physical plant.
11. **The pendulum cart drifts,** because only the tilt is controlled.
12. **Differences from the paper.** The paper's text and the authors' code differ in network size and in CS3's direct term, and the paper's classical PID could not be reproduced (Section 4.10).

# Future Scope

- **Train with disturbances and with steps down,** and add a step down to the validation tests. These are the two clearest weaknesses and the most direct fixes.
- **Give the agent the setpoint weight b on CS1–CS3,** anchored on the best fixed 2-DOF PID, as done successfully for the pendulum.
- **Randomise the decision timing in training,** so that setpoint changes can arrive at any point of the cycle.
- **Domain randomisation for CS2,** training over a range of dead times so that the agent copes better with 0.5 s.
- **A real physical plant,** for example a small levitation rig, a thermal process or a real cart-pole, connected through the board's DAC and ADC, which the firmware already supports.
- **A cart-position loop for the pendulum,** so the cart stays on a finite track.
- **Smaller networks or fixed-point arithmetic** for cheaper microcontrollers without a floating-point unit.

# Conclusion

This project reproduced the RL-tuned PID of Shuprajhaa, Sujit and Srinivasan (2022) and improved it through a sequence of measured design decisions. The final method, improved_v6b, anchors the agent on the best fixed PID, explores close to it and chooses its checkpoint on separate validation tests. Averaged over five trained agents, it meets every target fixed before training on three unstable processes: it beats every published tuning rule on all four metrics, the authors' agent on all four metrics (with about ten times lower ISE on the authors' hardest case) and the best possible fixed PID on ISE and IAE. It is robust to noise and model changes, has the lowest error in a 200-process Monte Carlo study, and moves the actuator less than the best fixed PID.

The same approach, extended with domain randomisation and the setpoint weight, controls a nonlinear inverted pendulum, where it halves the typical overshoot of the best fixed 2-DOF PID. All four trained agents run together on an STM32F407 microcontroller with results identical to Python and about 0.56 ms per decision, and a browser showcase demonstrates the controllers live, both in simulation and on the real board.

The report has also shown where the method is weaker, and these weaknesses point directly to the next steps: training with disturbances and downward steps, and giving the agent the setpoint weight on every process.

# Time Frame of the Project

The project spans the 7th semester (August–December 2026) and the 8th semester (January–May 2027). Process modelling and RL agent design, and training, reward design and evaluation are completed. Edge deployment on the microcontroller was completed in early December 2026 (Section 5.4). Real-time validation on a laboratory process, and the final analysis, report and presentation are planned for the 8th semester, with mid-semester and end-semester evaluations in each semester.

![Time frame of the project](figures/timeframe.png){width=92%}

# References {.unnumbered}

[1] K. J. Åström and T. Hägglund, *PID Controllers: Theory, Design, and Tuning*, 2nd ed. Research Triangle Park, NC, USA: ISA, 1995.

[2] R. David et al., "TensorFlow Lite Micro: Embedded machine learning for TinyML systems," in *Proc. Mach. Learn. Syst. (MLSys)*, vol. 3, 2021.

[3] T. Shuprajhaa, S. K. Sujit, and K. Srinivasan, "Reinforcement learning based adaptive PID controller design for control of linear/nonlinear unstable processes," *Appl. Soft Comput.*, vol. 128, Art. no. 109450, 2022.

[4] I. Carlucho, M. De Paula, S. A. Villar, and G. G. Acosta, "Incremental Q-learning strategy for adaptive PID control of mobile robots," *Expert Syst. Appl.*, vol. 80, pp. 183–199, 2017.

[5] I. Carlucho, M. De Paula, and G. G. Acosta, "An adaptive deep reinforcement learning approach for MIMO PID control of mobile robots," *ISA Trans.*, vol. 102, pp. 280–294, 2020.

[6] O. Dogru et al., "Reinforcement learning approach to autonomous PID tuning," *Comput. Chem. Eng.*, vol. 161, Art. no. 107760, 2022.

[7] N. P. Lawrence, M. G. Forbes, P. D. Loewen, D. G. McClement, J. U. Backström, and R. B. Gopaluni, "Deep reinforcement learning with shallow controllers: An experimental application to PID tuning," *Control Eng. Pract.*, vol. 121, Art. no. 105046, 2022.

[8] A. Lakhani, M. A. Chowdhury, and Q. Lu, "Stability-preserving automatic tuning of PID control with reinforcement learning," *Complex Eng. Syst.*, vol. 2, no. 1, Art. no. 3, 2022.

[9] R. S. Sutton and A. G. Barto, *Reinforcement Learning: An Introduction*, 2nd ed. Cambridge, MA, USA: MIT Press, 2018.

[10] J. Schulman, F. Wolski, P. Dhariwal, A. Radford, and O. Klimov, "Proximal policy optimization algorithms," 2017, arXiv:1707.06347.

[11] A. Raffin, A. Hill, A. Gleave, A. Kanervisto, M. Ernestus, and N. Dormann, "Stable-Baselines3: Reliable reinforcement learning implementations," *J. Mach. Learn. Res.*, vol. 22, no. 268, pp. 1–8, 2021.

[12] İ. Kaya, "Simple and optimal PI/PID tuning formulae for unstable time delay processes," in *Proc. Int. Conf. Electr. Electron. Eng. (ELECO)*, 2017.

[13] A. G. Barto, R. S. Sutton, and C. W. Anderson, "Neuronlike adaptive elements that can solve difficult learning control problems," *IEEE Trans. Syst., Man, Cybern.*, vol. SMC-13, no. 5, pp. 834–846, 1983.

[14] M. Towers et al., "Gymnasium: A standard interface for reinforcement learning environments," 2024, arXiv:2407.17032.

[15] STMicroelectronics, "UM1472: Discovery kit with STM32F407VG MCU," user manual.

[16] STMicroelectronics, "RM0090: STM32F405/415, STM32F407/417, STM32F427/437 and STM32F429/439 advanced Arm-based 32-bit MCUs," reference manual.

# Appendix A: How to reproduce the results {.unnumbered}

All code is in the project repository. Each command is run from the project folder on Windows as `.\run <command>` (the Python scripts) or directly (the batch files and Node).

| Command | What it produces |
|---|---|
| `grid_search.py cs1` | best fixed PID (also cs2, cs3, cs4) |
| `evaluate.py cs1` | step-test table and plot |
| `targets.py cs1` | pass/fail against the targets |
| `robustness.py cs1` | sensor noise and model mismatch |
| `extra_tests.py cs1` | load disturbance and new setpoints |
| `stress_test.py` | operating envelope and Monte Carlo |
| `pendulum_stress.py` | pendulum envelope and Monte Carlo |
| `explain_agent.py` | gains over time and control effort |
| `plot_training.py` | validation score during training |
| `train.py cs3 improved_v6b 0 1000000 --select` | one training run |
| `-m unittest discover tests` | all automatic tests |
| `stm32\verify_on_pc.py cs1 improved_v6b_seed2` | C code against Python |
| `stm32\multi\build.bat, flash.bat, bridge\bridge.py` | build, flash and connect the four-agent firmware |
| `node showcase/engine/verify.mjs` | browser engine against Python |

: Commands to reproduce the results

# Appendix B: Software versions {.unnumbered}

| Package | Version |
|---|---|
| Python | 3.14.7 |
| numpy | 2.5.3 |
| PyTorch | 2.14.0 (CPU) |
| gymnasium | 1.3.0 |
| Stable-Baselines3 | 2.9.0 |
| matplotlib | 3.11.2 |
| arm-none-eabi-gcc | 13.3 (STM32CubeIDE) |
| STM32CubeF4 | 1.28.3 |

: Software versions

# Appendix C: Training summary of the CS1 versions {.unnumbered}

Every run trained for 500,000 steps; a full training episode is 300 moves.

| Version | Final average episode length (seed 0 / 1 / 2) | Training time per run |
|---|---|---|
| paper | 300 / 300 / 300 | 444 / 486 / 478 s |
| improved | 300 / 300 / **4.9** | 503 / 531 / 491 s |
| improved_v2 | 300 / 300 / 300 | 510 / 553 / 758 s |
| improved_v3 | 300 / 300 / 300 | 625 / 631 / 633 s |
| improved_v4 | 300 (1 seed) | 402 s |
| improved_v4n | 300 / 300 / 300 | 401 / 398 / 394 s |
| improved_v4n2 | 300 / 300 / 300 | 495 / 542 / 1330 s |

: Training summary of the CS1 versions

An average episode length of 4.9 moves (improved, seed 2) is the signature of an agent that crashes on purpose. The improved_v6b runs (1,000,000 steps) took 70–85 minutes each with eight runs in parallel on an 8-core PC.
