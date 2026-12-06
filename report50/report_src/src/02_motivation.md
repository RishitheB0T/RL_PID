# Motivation and Objectives {#sec:motiv}

## Motivation

Three practical observations motivated this project.

**Fixed gains cannot adapt.** A PID tuned for one operating point is a compromise everywhere else. On a stable process a poor compromise costs some performance; on an unstable process it can cost the whole run, because the output escapes. A controller that can re-choose its gains as the response develops, for example a gentle integral action while the output rises and a stronger one near the setpoint, can do better than any single fixed choice.

**The improvement must be real and explainable.** An RL agent is easy to train badly and easy to compare unfairly. A useful result must beat the strongest fixed controllers available, not only a weakly tuned PI, it must be repeatable over several independently trained agents, and every design change must have a measured reason that can be explained to a process engineer.

**A controller must run where the process is.** Industrial loops run on programmable logic controllers and microcontrollers, not on desktop PCs. If the learned controller runs on a PC, the measurement and the control input travel over a communication link, and the delay and jitter of that link become part of the loop. Running the controller on an edge device beside the process removes the link from the loop, but the device has far less memory and computing power. Whether a learned PID fits on such a device, and how much the loop gains from it, had to be measured.

## Objectives

The objectives of the project were to:

1. reproduce the reference agent [@shuprajhaa] on its first-order unstable process, G(s) = 1/(s − 1);
2. redesign the reward and the training so that the agent beats the reference agent on all four step-test metrics (overshoot, settling time, ISE and IAE);
3. compare the RL-tuned PID with classical PID control (published tuning rules for unstable processes and a classical PI) and with the best possible fixed PID, on five unstable processes of increasing difficulty, with targets fixed before training;
4. extend the method to two nonlinear second-order unstable SIMO processes, one with translational and one with rotary coupling;
5. test robustness: sensor noise, model mismatch, load disturbances, new setpoints and a 200-process Monte Carlo study;
6. port the trained controllers to C and run them in real time on an STM32F407 microcontroller with results identical to Python;
7. compare the edge-deployed controller with the same controller running on a PC in computation time, loop latency, setpoint tracking and disturbance rejection.

## Scope of the work

The work covers modelling, training and evaluation in simulation (Phase I) and deployment on a real microcontroller (Phase II). The processes are mathematical models: the microcontroller runs the real controller in real time, but the process it controls is simulated on the same chip. Connecting a physical laboratory plant is part of the future scope ([@sec:future]). All numbers in this report come from the project's own scripts and from measurements on the real board; where a number is an assumption (for example the delay of a USB link), it is labelled as such.
