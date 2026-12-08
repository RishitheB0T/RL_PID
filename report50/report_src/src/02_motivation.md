# Literature Survey, Motivation and Objectives {#sec:motiv}

## Literature survey {#sec:lit}

This section reviews the published work that this project builds on, in six groups, and closes with the research gap that the project addresses.

### Classical PID tuning

The PID controller is still the most common feedback controller in industry because its three gains have a clear physical meaning and it needs no detailed process model [@astrom].

- Ziegler and Nichols [@zn], 1942, gave the first widely used tuning rules. The rules are quick to apply but give a lightly damped loop with large overshoot.
- Cohen and Coon [@cohen], 1953, fitted a first-order model with time delay to the process reaction curve and derived gains that give a quarter-decay response.
- Rivera, Morari and Skogestad [@rivera], 1986, showed that the PID controller follows from internal model control. The single tuning parameter is the desired closed-loop time constant, which gives the designer a direct trade-off between speed and robustness.
- Skogestad [@skogestad], 2003, simplified this into the SIMC rules, designed mainly for stable and integrating processes.

These methods assume a stable or integrating process, so they do not apply directly to the unstable processes of this project.

### Tuning rules for open-loop unstable processes

An open-loop unstable process has at least one pole in the right half of the s-plane. A PID controller must first stabilise the loop, and only then can it be tuned for performance. A time delay makes the stabilising range of gains narrow.

- De Paor and O'Malley [@depaor], 1989, derived Ziegler–Nichols type controllers for a first-order unstable process with time delay. They showed that such a loop can be stabilised only while the time delay is small compared with the unstable time constant, which sets a hard limit on what any PID can achieve.
- Lee, Lee and Park [@leepark], 2000, extended the internal model control approach to integrating and unstable processes with time delay.
- Visioli [@visioli], 2001, used a genetic algorithm to find the PID gains that minimise integral error criteria (ISE, ITSE and ISTSE) for integral and unstable processes.
- The analytical rules of [@kaya], 2017, give closed-form PI and PID settings for unstable processes with time delay, each optimal for an integral error criterion (ISTE or IST²E). They are used as the classical PID baseline in this project wherever they apply.

All of these methods return one fixed set of gains for one model. They are a fair benchmark, but the gains cannot change during the transient, so one choice must balance a fast rise against a low overshoot.

### Adaptive and gain-scheduled PID control

- Åström and Wittenmark [@astrom_adaptive] describe model-reference adaptive control and self-tuning regulators, in which the controller parameters are updated online from an identified model. These need a process model and careful design.
- Zhao, Tomizuka and Isaka [@zhao_fuzzy], 1993, scheduled the PID gains with fuzzy rules based on the error and its rate of change. much like the behaviour the RL agent here learns.
- Explicit model predictive control [@bemporad], 2002, moves the heavy optimisation offline and leaves a simple piecewise function to be evaluated online, which makes an advanced controller cheap enough for embedded hardware.

So changing the gains during the response can beat a fixed PID, and heavy computation can be moved offline. Fuzzy and adaptive schedules must be designed by hand or from a model; RL can learn the schedule from simulated experience instead.

### Reinforcement learning for control

Reinforcement learning (RL) is a way for a program, called the agent, to learn a control policy by trial and error, guided by a reward signal [@sutton].

- Barto, Sutton and Anderson [@barto], 1983, used an adaptive critic to learn to balance a pole on a moving cart. Furuta *et al.* [@furuta], 1992, introduced the rotary-arm version of this benchmark, and Åström and Furuta [@astrom_furuta], 2000, gave an energy-based method to swing it up.
- Mnih *et al.* [@mnih], 2015, introduced deep RL, and Lillicrap *et al.* [@ddpg], 2016, extended deep RL to continuous actions, which control problems need.
- Schulman *et al.* introduced trust region policy optimisation [@trpo], 2015, and then the simpler proximal policy optimisation (PPO) [@schulman], 2017, used in this project.
- Henderson *et al.* [@henderson], 2018, showed that deep RL results change a great deal with the random seed and with small implementation details. so results should be reported over several trained agents.
- In process control, Spielberg, Gopaluni and Loewen [@spielberg], 2017, trained deep actor–critic agents to control single-loop and multi-loop processes without a model. Shin *et al.* [@shin_rl], 2019, and Nian, Liu and Huang [@nian], 2020, reviewed RL for process control. Both note that an agent driving the actuator directly is hard to trust in a plant.

Letting the agent choose the gains of a familiar PID keeps a structure that engineers already trust.

### Reinforcement learning for PID tuning

- Carlucho *et al.* [@carlucho17], 2017, used incremental Q-learning to tune several PID controllers of a mobile robot in real time, on the real robot. with discrete gain steps.
- Carlucho *et al.* [@carlucho20], 2020, moved to deep actor–critic RL with continuous actions to adapt the PIDs of a multi-input multi-output mobile robot.
- Dogru *et al.* [@dogru], 2022, used RL for autonomous PID tuning in process control.
- Lawrence *et al.* [@lawrence], 2022, made the PID itself the policy of the agent, so that the trained result is an ordinary PID that can run on a programmable logic controller.
- Lakhani, Chowdhury and Lu [@lakhani], 2022, used deterministic policy gradient tuning with a check that keeps the closed loop stable while the agent explores.
- Shuprajhaa, Sujit and Srinivasan [@shuprajhaa], 2022, proposed a modified PPO (m-PPO) that tunes a PID online for linear and nonlinear open-loop unstable processes. using reward shaping and early stopping. This is the starting point of this project.

Most of these studies use stable processes or mobile robots. Open-loop unstable processes, where a poor gain choice ends the episode, are covered mainly by [@shuprajhaa]. Baselines are often hand-tuned PIDs with unstated gains, and testing usually stops at simulation or a normal computer.

### Edge deployment and networked control

- Zhang, Branicky and Phillips [@zhang_ncs], 2001, analysed networked control systems and showed that the delay and jitter added by the network can destabilise a loop that is stable without them. Hespanha, Naghshtabrizi and Xu [@hespanha], 2007, surveyed later results.
- Shi *et al.* [@shi_edge], 2016, and Satyanarayanan [@satya], 2017, described edge computing, in which computing is placed next to the data source to cut latency and dependence on the network.
- Lai, Suda and Chandra [@cmsisnn], 2018, wrote optimised neural network routines for Arm Cortex-M microcontrollers, the processor family used here. David *et al.* [@tflm], 2021, presented a framework for running neural networks on microcontrollers.

Small neural networks can therefore run on microcontrollers, but measured results for an RL-tuned PID running in real time on a microcontroller, compared with the same controller on a normal computer, are rarely reported.

### Research gap

Three gaps follow from this review.

1. RL-based PID tuning has been studied mostly on stable processes and robots. Open-loop unstable processes, including nonlinear ones with more than one output, have received much less attention.
2. RL results are often compared with a PID whose tuning is not stated. Published classical tuning rules give a fairer baseline.
3. Learned PID tuners are rarely deployed on low-cost edge hardware with measured timing.

This project addresses these three gaps, as set out in the objectives below.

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
