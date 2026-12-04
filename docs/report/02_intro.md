
# Introduction

## Background of the problem

A controller keeps a measured quantity (a temperature, a level, a position, an angle) at a wanted value, the *setpoint*, by adjusting an input to the process. The PID controller is by far the most common way of doing this in industry: it is cheap, well understood and has only three numbers to set.

Those three numbers are also its weakness. They are tuned once, for one operating point, and left alone; when the process behaves differently (a heavier load, a different setpoint, ageing equipment), they are no longer the best ones.

The problem is sharpest for **open-loop unstable processes**, whose output grows on its own if nobody acts: a ball balanced on a hill, a pole balanced on a hand, an exothermic reactor that heats itself faster the hotter it gets. A poorly tuned controller does not merely perform badly here: the output runs away. Classical tuning rules for unstable processes exist, but they assume one model and still give one fixed set of gains.

Reinforcement learning offers a different idea: an agent watches the loop and keeps re-choosing the gains while it runs, having learned how by practising thousands of times on a simulation. Shuprajhaa, Sujit and Srinivasan [3] showed that this works for unstable processes; their paper was the starting point of this project. Our idea is to let an RL agent adjust the PID gains while the process runs, and to run that agent on a small microcontroller beside the process, an *edge device* [2].

## Problem statement

The base paper's agent controls the unstable processes, but still overshoots strongly (57.8 % on the simplest process and 99.7 % on the hardest) and was compared mainly with a classical PID. This project asks whether the method can be reproduced, made clearly better (and why each change helps), still beat strong and fair baselines, work on harder processes (dead time, a nonlinear mechanical system), and run in real time on a low-cost microcontroller.

## Organisation of the report

Chapter 2 surveys the literature and the background theory, and Chapter 3 gives the motivation and objectives. Chapter 4 describes the methodology: the overall plan, the control and training loops, the process models, the PID, the learning set-up and the scoring. Chapter 5 presents the work done: every design decision with its reason and result, the results on the three processes, the inverted pendulum, the microcontroller implementation, the interactive showcase, verification, discussion and limitations. Chapters 6 to 8 give the future scope, the conclusion and the time frame of the project.

# Literature Survey/Background Study

## Literature survey

| Ref. | Method | Application | Key point |
|---|---|---|---|
| [3] 2022 | Modified PPO | Unstable processes | Reference method of this work: reward shaping, early stopping |
| [4] 2017 | Incremental Q-learning | Mobile robot | Real-time tuning of multiple PIDs on a real robot |
| [5] 2020 | Deep RL (actor-critic) | Mobile robots (MIMO) | Self-adaptive PIDs, tested in simulation and real time |
| [6] 2022 | Reinforcement learning | Process control | Autonomous tuning of PID gains |
| [7] 2022 | Deep RL, PID as policy | Physical process | PID as the RL policy; implementable on a standard PLC |
| [8] 2022 | Deterministic policy gradient | PID tuning (simulation) | Keeps the loop stable while learning |

: Literature survey of RL-based PID tuning

RL-based PID tuning has been applied to mobile robots [4], [5], to process control [6], [7] and to tuning that keeps the loop stable while learning [8]. The reference method of this work [3] targets open-loop unstable processes, which are the focus of this project. The theory behind the project is summarised below.

## The PID controller

**The idea in one line:** a PID controller looks at the error (setpoint minus output) and pushes the process in proportion to three things: how big the error is now, how much error has built up over time, and how fast the output is changing [1].

- **P, proportional.** Push harder the bigger the error is. On its own it usually leaves a small permanent error.
- **We, integral.** Keep adding up the error over time and push with that sum. This removes the permanent error, but too much of it causes overshoot and oscillation.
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
- **Dead time is dangerous.** If the input only reaches the process after a delay, the controller is always reacting to old information. Too high a gain then causes growing oscillation. With an unstable pole and a dead time, the controller is squeezed between a minimum and a maximum gain (Section 4.3.2 derives this window for CS2).

## Classical tuning for unstable processes

Many tuning formulas exist for stable processes (Ziegler–Nichols, Cohen–Coon, IMC). For unstable processes with dead time, K·e^−θs^/(Ts − 1), Kaya [12] published simple closed-form PI and PID rules, each fitted to minimise one of two error criteria (ISTE and IST²E). These are a natural, well-regarded classical baseline. We implemented all four rules (PI and PID, each for ISTE and IST²E) in `core/tuning_rules.py`, and an automatic test checks that they reproduce the worked examples of the paper to within 0.4 %.

## Reinforcement learning in plain words

**The idea in one line:** an *agent* learns what to do by trying actions in an *environment* and receiving a *reward* that says how good the result was.

In this project the **environment** is the simulated process with its PID; the **agent** is a small neural network; its **observation** is the setpoint, the output now and the output one sample ago; its **action** is a new set of PID gains every two samples; and its **reward** is high when the output tracks the setpoint closely and very low when it runs away.

Training repeats short runs ("episodes") many times. After each batch of experience, the network is adjusted so that actions that led to higher total reward become more likely. A trained agent is a fixed network: at test time it is no longer learning, it simply maps what it sees to a set of gains.

### Proximal Policy Optimization (PPO)

PPO [10] is the most widely used deep-RL algorithm for continuous actions and is the default in the Stable-Baselines3 library [11]. Its key idea is caution: after collecting a batch of experience, it improves the policy, but it *clips* the update so that the new policy cannot move too far from the old one in a single step. This makes training stable without careful hand-tuning. The policy outputs a mean action plus a random exploration noise; during training the noise makes the agent try nearby alternatives, and at test time only the mean is used.

The base paper used a modified PPO (m-PPO). The authors' published code uses Stable-Baselines3 PPO with its default settings, and so does this project, which keeps the comparison like-for-like.

## The base paper: Shuprajhaa, Sujit and Srinivasan (2022) [3]

The paper trains a PPO-based agent that sets the PID gains online for open-loop unstable processes, using the gain formulas given above. In the setup reproduced from the authors' code, the agent outputs three numbers between −1 and +1 that are stretched into the ranges Kp 0–20, τi 0–2 and τd 0–2, and is trained for 500,000 steps. Its reward is a small penalty on the squared error, −min(0.01·e², 5), plus a bonus of about +2 while the output is within 0.01 of the setpoint, and a penalty of −20 when the output runs away.

On case study 1, scored with the metrics of this project from the authors' own result files, their agent gives **57.8 % overshoot, 1.70 s settling time, ISE 0.142 and IAE 0.266**. On their case study 3 it gives 99.7 % overshoot, a settling time of 58 time units, ISE 11.266 and IAE 17.785. These are the numbers this project set out to beat.

While reproducing the paper we found three differences between the paper's text and the authors' code. They are listed in Section 4.10, because they affect how a fair comparison is made.

## Gap addressed by this project

The paper's agent still overshoots heavily, the reasons are not analysed, it is compared mainly with a classical PID rather than the best published rules or the best possible fixed PID, and robustness, dead time, a nonlinear process and an embedded implementation are not covered. This project addresses each of these points and keeps every comparison honest: the baselines are as strong as we could make them, and the cases where the agent loses are reported as clearly as those where it wins.

# Motivation and Objective

## Motivation

- Fixed PID gains are chosen once and cannot adapt when the process changes.
- Unstable processes are risky: one bad choice and the output runs away.
- A learned controller must be small enough for a low-cost chip.

## Objectives

- Reproduce the base paper's RL-tuned PID on its case study 1, G(s) = 1/(s − 1).
- Redesign the reward and the training so that the agent beats the authors' agent on all four step-test metrics: overshoot, settling time, ISE and IAE.
- Extend the method to three unstable processes (easy, medium with dead time, hard) and test it against targets that are fixed *before* training.
- Test robustness: sensor noise, model mismatch, load disturbances, new setpoints, a 9 × 9 operating envelope and a 200-process Monte Carlo study.
- Add a nonlinear case study, the inverted pendulum on a cart.
- Port the trained controller to C and run it on an STM32F407 microcontroller, checking that the results are identical to Python.
- Build an interactive demonstration that shows the controller working, on screen and on the board.

