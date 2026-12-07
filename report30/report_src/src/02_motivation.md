# Motivation and Objectives {#sec:motiv}

## Motivation

**Fixed gains cannot adapt.** A PID tuned for one operating point is a compromise everywhere else, and on an unstable process a poor compromise can cost the whole run. A controller that re-chooses its gains as the response develops can do better than any single fixed choice.

**The improvement must be real and explainable.** A useful result must beat the published classical tuning rules, be repeatable over several independently trained agents, and have a measured reason for every design change.

**A controller must run where the process is.** If the learned controller runs on a normal computer, the delay and jitter of the communication link become part of the loop. An edge device beside the process removes the link, but has far less memory and computing power; whether a learned PID fits on it, and what the loop gains, had to be measured.

## Objectives

The objectives of the project were to:

1. reproduce the reference agent [@shuprajhaa] and redesign the reward and training so that the agent beats it on all four step-test metrics (overshoot, settling time, ISE and IAE);
2. compare the RL-tuned PID with classical PID control (published tuning rules for unstable processes and a classical PI), on five unstable processes of increasing difficulty, with targets fixed before training;
3. extend the method to two nonlinear second-order unstable SIMO processes and test its robustness to noise, model mismatch and load disturbances;
4. port the trained controllers to C and run them in real time on an STM32F407 microcontroller with results identical to Python;
5. compare the edge-deployed controller with the same controller running on a normal computer in computation time, loop latency, setpoint tracking and disturbance rejection.

## Scope of the work

The controller runs in real time on a real microcontroller, but the processes are simulated on the same chip; a physical plant is future work ([@sec:future]). Assumed numbers, such as USB link delays, are labelled.
