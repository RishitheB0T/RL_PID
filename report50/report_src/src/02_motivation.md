# Motivation and Objectives {#sec:motiv}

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
