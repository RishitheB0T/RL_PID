
# Introduction

## Motivation

A controller's job is simple to state: keep a measured quantity (a temperature, a level, a position, an angle) at a wanted value, called the *setpoint*, by adjusting an input to the process. The PID controller is by far the most common way of doing this in industry. It is cheap, it is understood by every control engineer, and it has only three numbers to set.

Those three numbers are also its weakness. They are normally tuned once, for one operating point, and then left alone. When the process behaves differently (a heavier load, a different setpoint, ageing equipment), the fixed gains are no longer the best ones.

The problem is sharpest for **open-loop unstable processes**. A stable process left alone settles somewhere; an unstable one does not. Its output grows on its own, like a ball balanced on top of a hill, a pole balanced on a hand, or an exothermic reactor that heats itself faster the hotter it gets. For such processes a poorly tuned controller does not merely perform badly: the output runs away. Classical tuning rules for unstable processes exist, but they are derived for one assumed model and still give one fixed set of gains.

Reinforcement learning offers a different idea. Instead of choosing the gains once, an agent watches the loop and keeps re-choosing the gains while it runs. It learns how to do this by practising thousands of times on a simulation and being rewarded for good behaviour. Shuprajhaa, Sujit and Srinivasan [1] showed that this works for unstable processes. Their paper was the starting point of this project.

## Problem statement

The base paper's agent controls the unstable processes, but its responses still overshoot strongly (57.8 % on the simplest process and 99.7 % on the hardest), and it was compared mainly with a classical PID. The questions this project set out to answer were:

1. Can the published RL-tuned PID be reproduced from its description and code?
2. Can it be made clearly better, and *why* does each change help?
3. Does the improved method still beat strong, fair baselines (the best published tuning rules and the best possible fixed PID), not just a weak classical controller?
4. Does it work on harder processes: one with dead time, and a nonlinear mechanical one?
5. Can the trained controller run in real time on a low-cost microcontroller?

## Objectives

- Reproduce the base paper's RL-tuned PID on its case study 1, G(s) = 1/(s − 1).
- Redesign the reward and the training so that the agent beats the authors' agent on all four step-test metrics: overshoot, settling time, ISE and IAE.
- Extend the method to three unstable processes (easy, medium with dead time, hard) and test it against targets that are fixed *before* training.
- Test robustness: sensor noise, model mismatch, load disturbances, new setpoints, a 9 × 9 operating envelope and a 200-process Monte Carlo study.
- Add a nonlinear case study, the inverted pendulum on a cart.
- Port the trained controller to C and run it on an STM32F407 microcontroller, checking that the results are identical to Python.
- Build an interactive demonstration that shows the controller working, on screen and on the board.

## What was achieved, in brief

| Area | Outcome |
|---|---|
| Reproduction | The authors' reward and settings reproduce their behaviour (55.4 % overshoot against their 57.8 %). Their published step responses were replayed through my simulation to within 1.3 × 10⁻¹⁵. |
| Improvement on CS1 | improved_v4n2 beats the authors' agent on all four metrics for each of its 3 seeds; the final improved_v6b improves further (19.4 % / 1.20 s / 0.112 / 0.204). |
| Three processes | improved_v6b meets every pre-set target on average on CS1, CS2 and CS3; 5 of 5 seeds pass on CS2 and CS3, 3 of 5 on CS1. |
| Robustness | Lowest median and 90th-percentile ISE in a 200-process Monte Carlo study on all three processes; never ran away. |
| Pendulum (CS4) | Four training rounds; the final agent (improved_v7b) has 3.1 % average overshoot against 15.9 % for the best fixed PID, and halves the typical overshoot of the best fixed 2-DOF PID over 200 random pendulums. |
| Hardware | All four agents run together on an STM32F407; on-chip step tests equal Python's; one decision takes 555–584 µs at 168 MHz. |
| Demonstration | A browser showcase with the same maths as Python (matched to about 10⁻⁶), able to drive the real board live. |

## Organisation of this report

Chapter 2 explains the background: PID control, unstable processes, reinforcement learning and the base paper. Chapter 3 derives the models of the four processes. Chapter 4 describes how the RL problem was set up and how controllers are scored. Chapter 5 is the heart of the report: the sequence of design decisions, each with its reason, the alternatives and the result. Chapter 6 gives the results on CS1–CS3, and Chapter 7 covers the inverted pendulum. Chapter 8 describes the embedded implementation, Chapter 9 the interactive showcase, and Chapter 10 how the work was verified. Chapters 11 to 13 discuss the results, the limitations and future work, and Chapter 14 concludes.

# Background

## The PID controller

**The idea in one line:** a PID controller looks at the error (setpoint minus output) and pushes the process in proportion to three things: how big the error is now, how much error has built up over time, and how fast the output is changing.

- **P, proportional.** Push harder the bigger the error is. On its own it usually leaves a small permanent error.
- **I, integral.** Keep adding up the error over time and push with that sum. This removes the permanent error, but too much of it causes overshoot and oscillation.
- **D, derivative.** Look at how fast the output is moving and brake against it. It damps the response.

In the form used throughout this project, with setpoint *r*, output *y* and error *e = r − y*:

$$u = K_p\,(b\,r - y) + K_i \sum e\,\Delta t \;-\; K_d\,\frac{y_k - y_{k-1}}{\Delta t}$$

where *b* is the *setpoint weight* (b = 1 is an ordinary PID). The gains are expressed through an integral time τi and a derivative time τd, using the same formulas as the base paper:

$$K_i = \frac{K_p}{\tau_i + 0.01}, \qquad K_d = K_p\,\tau_d$$

The small 0.01 only prevents a division by zero when τi = 0. A long integral time means a weak integral action; a short one means a strong integral action.

## Open-loop unstable processes

A first-order process is described by

$$\frac{dy}{dt} = a\,y + K\,u \quad\Longleftrightarrow\quad G(s) = \frac{K}{s - a}$$

If *a* is negative, the output decays back towards zero when the input stops: the process is stable. If *a* is **positive**, the output grows like e^at^ on its own, and the process is open-loop unstable. The pole of G(s) lies in the right half of the s-plane. For CS1 (a = 1), the output doubles every ln 2 / a ≈ 0.69 s if nothing acts on it.

Two features make such processes difficult:

- **A minimum gain is needed.** With proportional control u = −Kp·y, the closed loop becomes dy/dt = (a − K·Kp)·y, which is stable only if K·Kp > a. A timid controller loses the process.
- **Dead time is dangerous.** If the input only reaches the process after a delay, the controller is always reacting to old information. Too high a gain then causes growing oscillation. With an unstable pole and a dead time, the controller is squeezed between a minimum and a maximum gain (Section 3.2 derives this window for CS2).

## Classical tuning for unstable processes

Many tuning formulas exist for stable processes (Ziegler–Nichols, Cohen–Coon, IMC). For unstable processes with dead time, K·e^−θs^/(Ts − 1), Kaya [3] published simple closed-form PI and PID rules, each fitted to minimise one of two error criteria (ISTE and IST²E). These are a natural, well-regarded classical baseline. I implemented all four rules (PI and PID, each for ISTE and IST²E) in `core/tuning_rules.py`, and an automatic test checks that they reproduce the worked examples of the paper to within 0.4 %.

## Reinforcement learning in plain words

**The idea in one line:** an *agent* learns what to do by trying actions in an *environment* and receiving a *reward* that says how good the result was.

In this project:

- the **environment** is the simulated process together with the PID controller;
- the **agent** is a small neural network;
- its **observation** (what it sees) is the setpoint, the output now and the output one sample ago;
- its **action** (what it does) is a new set of PID gains, chosen every two samples;
- its **reward** is high when the output tracks the setpoint closely and very low when the output runs away.

Training repeats short runs ("episodes") many times. After each batch of experience, the network is adjusted so that actions that led to higher total reward become more likely. A trained agent is a fixed network: at test time it is no longer learning, it simply maps what it sees to a set of gains.

### Proximal Policy Optimization (PPO)

PPO [2] is the most widely used deep-RL algorithm for continuous actions and is the default in the Stable-Baselines3 library [4]. Its key idea is caution: after collecting a batch of experience, it improves the policy, but it *clips* the update so that the new policy cannot move too far from the old one in a single step. This makes training stable without careful hand-tuning. The policy outputs a mean action plus a random exploration noise; during training the noise makes the agent try nearby alternatives, and at test time only the mean is used.

The base paper used a modified PPO (m-PPO). The authors' published code uses Stable-Baselines3 PPO with its default settings, and so does this project, which keeps the comparison like-for-like.

## The base paper: Shuprajhaa, Sujit and Srinivasan (2022)

T. Shuprajhaa, S. K. Sujit and K. Srinivasan, *"Reinforcement learning based adaptive PID controller design for control of linear/nonlinear unstable processes"*, Applied Soft Computing 128 (2022) 109450 [1].

The paper trains a PPO-based agent that sets the PID gains online for open-loop unstable processes, using the gain formulas given above. In the setup reproduced from the authors' code, the agent outputs three numbers between −1 and +1 that are stretched into the ranges Kp 0–20, τi 0–2 and τd 0–2, and is trained for 500,000 steps. Its reward is a small penalty on the squared error, −min(0.01·e², 5), plus a bonus of about +2 while the output is within 0.01 of the setpoint, and a penalty of −20 when the output runs away.

On case study 1, scored with the metrics of this project from the authors' own result files, their agent gives **57.8 % overshoot, 1.70 s settling time, ISE 0.142 and IAE 0.266**. On their case study 3 it gives 99.7 % overshoot, a settling time of 58 time units, ISE 11.266 and IAE 17.785. These are the numbers this project set out to beat.

While reproducing the paper I found three differences between the paper's text and the authors' code. They are listed in Section 4.7, because they affect how a fair comparison is made.

## Gap addressed by this project

- The paper's agent still overshoots heavily, and the reasons are not analysed.
- It is compared mainly with a classical PID, not with the best published rules for unstable processes or with the best fixed PID that is possible on the test.
- Robustness, dead time, a nonlinear mechanical process and an embedded implementation are not covered.

This project addresses each of these points, and keeps every comparison honest: the baselines are as strong as I could make them, and the cases where the agent loses are reported as clearly as the cases where it wins.
