---
title: "Reinforcement-Learning-Tuned PID Control of Open-Loop Unstable Processes"
subtitle: "Reproduction, improvement and embedded deployment of an RL-based adaptive PID controller"
author: "Rishikesh Kallapally"
date: "Final Year Project Report · December 2026"
---

# Abstract {.unnumbered}

Many industrial processes are *open-loop unstable*: if nobody acts on them, their output runs away on its own. A PID controller can hold such a process, but only if its three gains are chosen well, and fixed gains that work at one operating point can be poor at another. Shuprajhaa, Sujit and Srinivasan (Applied Soft Computing, 2022) proposed letting a reinforcement learning (RL) agent re-tune the PID gains online while the loop runs.

In this project I first reproduced that RL-tuned PID on the authors' simplest unstable process, G(s) = 1/(s − 1), and then improved it step by step. Each change to the reward, the gain ranges and the training procedure was made for a measured reason and is recorded in this report together with its result. The final method, called **improved_v6b**, anchors the agent's gains on the best fixed PID, explores close to it, and chooses its checkpoint on validation tests that are separate from the final test.

The method was tested on three unstable processes of increasing difficulty: the authors' CS1, the same process with 0.4 s dead time (CS2), and the authors' hardest case CS3. Before any training I fixed three targets for each process: beat every published tuning rule for unstable processes (Kaya, 2017) on all four metrics, beat the authors' trained agent on all four metrics, and beat the best possible fixed PID (found by a grid search on the test itself) on ISE and IAE. Averaged over five independently trained agents, improved_v6b meets every target on all three processes. On CS3 its ISE is 1.174 against 11.266 for the authors' agent, about ten times lower. In 200 randomly perturbed processes it has the lowest median and 90th-percentile ISE of all the controllers tested, and it never ran away.

The work was extended in three directions. A fourth case study, an inverted pendulum on a cart (a nonlinear mechanical process), took four further training rounds; the final agent, which also chooses the PID's setpoint weight, halves the typical overshoot of the best fixed two-degree-of-freedom PID across 200 random pendulums. The trained controllers were ported to C and run on an STM32F407 microcontroller (ARM Cortex-M4, 168 MHz), where all four agents run together, give exactly the same step-test results as Python, and need about 0.56 ms per decision. Finally, a browser-based showcase runs the same mathematics as the Python code, can drive the real board live over the debug cable, and lets a viewer race the RL agent against the best fixed PID under identical conditions.

The report also states plainly where the agents are weaker: steps downward, load disturbances on CS3, a longer dead time on CS2, and the fact that a fixed PID with a tuned setpoint weight remains a very strong opponent.

**Keywords:** PID control, unstable processes, reinforcement learning, proximal policy optimization, adaptive control, dead time, inverted pendulum, STM32, embedded control.

# List of abbreviations {.unnumbered}

| Short form | Meaning (in plain words) |
|---|---|
| PID | Proportional–Integral–Derivative controller: reacts to the present error, the accumulated past error and the trend of the output |
| 2-DOF PID | Two-degree-of-freedom PID: a PID with an extra setpoint weight *b* that softens its first reaction to a setpoint change |
| RL | Reinforcement learning: learning by trial and error from a reward signal |
| PPO | Proximal Policy Optimization, the RL algorithm used here |
| m-PPO | The modified PPO agent of the 2022 base paper |
| CS1–CS4 | Case studies 1 to 4 (the four processes controlled in this project) |
| ISE | Integral of squared error: Σ e²·Δt (punishes large errors strongly) |
| IAE | Integral of absolute error: Σ \|e\|·Δt (the area between output and setpoint) |
| ZOH | Zero-order hold: the control input is held constant during each sample |
| RK4 | Fourth-order Runge–Kutta method for stepping a differential equation forward in time |
| SWD | Serial Wire Debug, the two-wire debug interface of ARM Cortex-M chips |
| HIL | Hardware in the loop: the controller runs on real hardware while the process is simulated |
| MCU | Microcontroller unit |


# Contents {.unnumbered}

```{=openxml}
<w:p><w:r><w:fldChar w:fldCharType="begin" w:dirty="true"/></w:r><w:r><w:instrText xml:space="preserve"> TOC \o "1-2" \h \z \u </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>Right-click and choose Update Field to show the contents.</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>
```
