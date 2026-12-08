# Literature Survey, Motivation and Objectives {#sec:motiv}

## Literature survey {#sec:lit}

The work most closely related to this project falls into four groups: RL-based PID tuning, classical tuning for unstable processes, unstable benchmark processes, and edge deployment of learned controllers.

- Shuprajhaa *et al.* [@shuprajhaa], 2022: a modified PPO (m-PPO) that tunes a PID online for open-loop unstable processes, using reward shaping and early stopping. This is the starting point of this project.
- Carlucho *et al.* [@carlucho17], 2017: incremental Q-learning that tunes several PIDs of a mobile robot in real time on the real robot.
- Carlucho *et al.* [@carlucho20], 2020: deep actor–critic RL for self-adaptive PIDs of multi-input multi-output mobile robots, in simulation and in real time.
- Dogru *et al.* [@dogru], 2022: reinforcement learning for autonomous tuning of PID gains in process control.
- Lawrence *et al.* [@lawrence], 2022: deep RL in which the PID itself is the policy, so that the result can be implemented on a programmable logic controller.
- Lakhani *et al.* [@lakhani], 2022: deterministic policy gradient tuning that keeps the loop stable while the agent learns.
- Analytical tuning rules [@kaya], 2017: closed-form PI and PID rules for unstable processes with time delay, each optimal for an error criterion (ISTE or IST²E).
- Barto *et al.* [@barto], 1983: an adaptive critic that learns to balance a cart-mounted pendulum, the classic benchmark of learning control.
- Furuta *et al.* [@furuta], 1992: the rotary-arm unstable mechanical benchmark and its control.
- Zhang *et al.* [@zhang_ncs], 2001: stability of networked control systems, showing that network delay and jitter can destabilise a feedback loop.
- Shi *et al.* [@shi_edge], 2016: a survey of edge computing, where computing next to the data source cuts latency.
- David *et al.* [@tflm], 2021: a framework for running neural networks on microcontrollers.

Three observations from the literature shaped this project. First, most RL-tuned PID studies use stable processes or robots; unstable processes, where a bad gain choice ends the run, are covered mainly by [@shuprajhaa]. Second, the RL results are usually compared with a hand-tuned PID whose tuning is not stated, which makes the size of the improvement hard to judge; a comparison with published classical tuning rules is clearer. Third, most studies stop at simulation or run the learned controller on a normal computer; measured timing of a learned PID on a low-cost microcontroller, and a comparison with normal computer-based execution, is rarely reported.

## Motivation

Three practical observations motivated this project.

Fixed gains cannot adapt. A PID tuned for one operating point is a compromise everywhere else. On a stable process a poor compromise costs some performance; on an unstable process it can cost the whole run, because the output escapes. A controller that can re-choose its gains as the response develops, for example a gentle integral action while the output rises and a stronger one near the setpoint, can do better than any single fixed choice.

The improvement must be real and explainable. An RL agent is easy to train badly and easy to compare unfairly. A useful result must beat a properly tuned classical PID, taken from published tuning rules for unstable processes wherever such rules exist, it must be repeatable over several independently trained agents, and every design change must have a measured reason that can be explained to a process engineer.

A controller must run where the process is. Industrial loops run on programmable logic controllers and microcontrollers, not on desktop computers. If the learned controller runs on a normal computer, the measurement and the control input travel over a communication link, and the delay and jitter of that link become part of the loop. Running the controller on an edge device beside the process removes the link from the loop, but the device has far less memory and computing power. Whether a learned PID fits on such a device, and how much the loop gains from it, had to be measured.

## Objectives

The objectives of the project were to:

1. design and train an RL agent, based on the m-PPO method [@shuprajhaa], that re-tunes a PID controller online and gives better setpoint tracking than classical PID control on five open-loop unstable processes of increasing difficulty, from a first-order unstable process to two nonlinear second-order unstable SIMO processes;
2. deploy the trained RL-tuned PID on a low-cost STM32F407 microcontroller as an edge device, running in real time with results identical to the simulation;
3. compare the proposed edge-deployed RL-PID with the same controller running on a normal computer, and with the classical PID, in computation time, loop latency, setpoint tracking and disturbance rejection.

## Scope of the work

The work covers modelling, training and evaluation in simulation, and deployment on a real microcontroller. The processes are mathematical models: the microcontroller runs the real controller in real time, but the process it controls is simulated on the same chip. Connecting a physical laboratory plant is part of the future scope ([@sec:future]). All numbers in this report come from the project's own scripts and from measurements on the real board; where a number is an assumption (for example the delay of a USB link), it is labelled as such.
