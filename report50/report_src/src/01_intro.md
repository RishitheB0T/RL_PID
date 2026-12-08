# Introduction {#sec:intro}

## Background

A controller keeps a measured quantity, such as a temperature, a level, a position or an angle, at a wanted value called the *setpoint*, by adjusting an input to the process. The proportional–integral–derivative (PID) controller is by far the most common way of doing this in industry: it is cheap, well understood and has only three numbers to set [@astrom]. Those three numbers are also its weakness. They are tuned once, for one operating point, and then left alone. When the process behaves differently, for example under a heavier load, at a different setpoint or as the equipment ages, the gains are no longer the best ones.

The problem is sharpest for open-loop unstable processes, whose output grows on its own if nobody acts on it. Examples are an exothermic reactor that heats itself faster the hotter it gets, a magnetically levitated ball, or a pendulum balanced upright. A poorly tuned controller does not merely perform badly on such a process: the output runs away. Classical tuning rules for unstable processes exist [@kaya], but they assume one model and give one fixed set of gains.

Reinforcement learning (RL) offers a different idea: an *agent* watches the loop and keeps re-choosing the gains while it runs, having learned how to do so by practising on a simulation [@sutton]. Our guide, Dr. Shuprajhaa T., with Sujit and Srinivasan, showed that this works for unstable processes with a modified PPO algorithm (m-PPO) [@shuprajhaa]. That work is the starting point of this project.

A learned controller is only useful in practice if it can run where the process is: on a small, low-cost microcontroller placed beside the plant, an *edge device* [@shi_edge; @tflm]. The alternative, a normal computer that receives the measurement over a cable or a network, computes the control input and sends it back, puts a communication link inside the feedback loop. The delay and timing jitter of that link are known to degrade, and can even destabilise, a feedback loop [@zhang_ncs]. This project therefore covers both the learning method and its deployment on an edge device, and compares the edge-deployed controller with the same controller running on a normal computer.

## Open-loop unstable processes

A first-order process is described by

$$\frac{dy}{dt} = a\,y + K\,u \quad\Longleftrightarrow\quad G(s) = \frac{K}{s - a}$$ {#eq:first}

If *a* is positive, the output grows like e^at^ on its own: the pole of G(s) lies in the right half of the s-plane and the process is open-loop unstable [@ogata]. For a = 1 the output doubles every ln 2 / a ≈ 0.69 s if nothing acts on it. Two features make such processes difficult to control:

- A minimum gain is needed. With proportional control u = −Kp·y, the closed loop of [@eq:first] becomes dy/dt = (a − K·Kp)·y, which is stable only if K·Kp > a.
- Time delay is dangerous. If the input reaches the process only after a delay, too high a gain causes growing oscillation. With an unstable pole *and* a delay, the controller is squeezed between a minimum and a maximum gain ([@sec:cs2] derives this window).

Mechanical systems that must be balanced, such as an upright pendulum driven by a cart or by a rotating arm, are unstable too, and in addition they are nonlinear and have more than one moving part driven by a single actuator. We call them single-input multi-output (SIMO) processes: one motor input, but two coupled motions (the drive and the pendulum).

## Classical tuning for unstable processes

Many tuning formulas exist for stable processes, such as Ziegler–Nichols [@zn], Cohen–Coon [@cohen] and internal model control [@rivera]. For unstable processes with time delay, K·e^−θs^/(Ts − 1), simple closed-form PI and PID rules have been published, each fitted to minimise one of two error criteria (ISTE, the integral of time-weighted squared error, and IST²E, its time-squared version) [@kaya]. We implemented all four rules; an automatic test checks that they reproduce the worked examples of [@kaya] to within 0.4 %. For each first-order process the rule with the lowest ISE is used as the classical PID of that process.

## Reinforcement learning and PPO

In RL an *agent* learns what to do by trying actions in an *environment* and receiving a *reward* that says how good the result was [@sutton]. Here the environment is the simulated process with its PID; the agent is a small neural network; its observation is the setpoint, the output now and the output one sample ago; its action is a new set of PID gains every two samples; and its reward is high when the output tracks the setpoint and very low when it runs away. A trained agent is a fixed network: at test time it simply maps what it sees to a set of gains.

PPO [@schulman] is the most widely used deep-RL algorithm for continuous actions and is the default algorithm in the Stable-Baselines3 library [@raffin]. After each batch of experience it improves the policy, but *clips* the update so that the new policy cannot move too far from the old one in a single step, which keeps training stable. During training a random exploration noise is added to the action; at test time only the mean action is used.

## Edge deployment of learned controllers {#sec:edgeintro}

Edge computing means doing the computation next to where the data are produced, instead of sending the data to a distant computer and waiting for the answer [@shi_edge]. For a control loop, the edge device is a small processor placed beside the plant: it reads the sensor, computes the control input and drives the actuator itself. A typical edge device is a microcontroller, a single low-cost chip that contains a processor, memory and input–output pins, and runs one program without a desktop operating system.

Running the controller at the edge has three advantages for feedback control. First, no communication link sits inside the loop, so the time from measurement to action is only the computation time. Second, a hardware timer paces the loop, so every sample is taken at exactly the right moment; a desktop operating system, in contrast, can delay a task unpredictably, and such delays and jitter are known to degrade or even destabilise a feedback loop [@zhang_ncs]. Third, a microcontroller is cheap, small and uses little power, so one can be placed at every loop of a plant.

The price is limited resources. A microcontroller has a clock of tens to a few hundred megahertz and a few hundred kilobytes of memory, so a learned controller must be small and its code must be efficient. Frameworks now exist for running small neural networks on microcontrollers [@tflm], but measured results of a learned PID tuner running in real time on such a chip, compared with the same controller on a normal computer, are rarely reported. In this project the trained agent is converted to plain C and deployed on an STM32F407 microcontroller (ARM Cortex-M4F, 168 MHz), and its performance is compared with the same agent running on a normal computer.

## Organisation of the report

Chapter 2 reviews the literature and states the motivation and objectives. Chapter 3 presents the methodology: the PID controller, the design of the RL-tuned PID and its actor–critic network, the performance metrics, the deployment of the trained agent on the edge device, the edge-versus-computer comparison method and our modifications to the m-PPO method. Chapter 4 presents the five processes one by one; each section gives the process model, its classical PID, the training of its agent and the full comparison of the proposed edge-deployed RL-PID, the computer-based RL-PID and the classical PID on that process. Chapter 5 discusses the results: setpoint tracking, disturbance rejection, computation time, loop latency and how the agent adapts its gains. Chapter 6 concludes the report and gives the scope for future work.
