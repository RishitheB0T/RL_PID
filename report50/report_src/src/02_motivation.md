# Literature Survey, Motivation and Objectives {#sec:motiv}

## Literature survey {#sec:lit}

This section reviews the published work that this project builds on. It is organised in six groups: classical PID tuning, tuning rules for open-loop unstable processes, adaptive and gain-scheduled PID control, reinforcement learning for control, reinforcement learning for PID tuning, and the deployment of learned controllers on edge devices. Each group ends with what it means for this project, and the section closes with the research gap that the project addresses.

### Classical PID tuning

The PID controller is still the most common feedback controller in industry because its three gains have a clear physical meaning and it needs no detailed process model [@astrom]. The early tuning methods were empirical.

- Ziegler and Nichols [@zn], 1942, gave the first widely used tuning rules. The gains are read from either the step response of the open-loop process or from the gain and period at which a proportional loop just starts to oscillate. The rules are quick to apply but give a lightly damped loop with large overshoot.
- Cohen and Coon [@cohen], 1953, fitted a first-order model with time delay to the process reaction curve and derived gains that give a quarter-decay response. Their rules suit processes with larger time delays than the Ziegler–Nichols rules.
- Rivera, Morari and Skogestad [@rivera], 1986, showed that the PID controller follows from internal model control. The single tuning parameter is the desired closed-loop time constant, which gives the designer a direct trade-off between speed and robustness.
- Skogestad [@skogestad], 2003, simplified this into the SIMC rules, with a "half rule" to reduce a higher-order model to first order with time delay. The rules are designed mainly for stable and integrating processes.

These methods assume that the open-loop process is stable, or at worst integrating. They cannot be applied directly to the processes in this project, whose output keeps growing without feedback. This is why separate rules for unstable processes are needed.

### Tuning rules for open-loop unstable processes

An open-loop unstable process has at least one pole in the right half of the s-plane. A PID controller must first stabilise the loop, and only then can it be tuned for performance. When the process also has a time delay, the range of gains that stabilise the loop becomes narrow.

- De Paor and O'Malley [@depaor], 1989, derived Ziegler–Nichols type controllers for a first-order unstable process with time delay. They showed that such a loop can be stabilised only while the time delay is small compared with the unstable time constant, which sets a hard limit on what any PID can achieve.
- Lee, Lee and Park [@leepark], 2000, extended the internal model control approach to integrating and unstable processes with time delay. They approximated the ideal controller by a PID using a series expansion, giving analytical gain formulae.
- Visioli [@visioli], 2001, used a genetic algorithm to find the PID gains that minimise integral error criteria (ISE, ITSE and ISTSE) for integral and unstable processes, and fitted simple formulae to the optimal gains.
- Padma Sree, Srinivas and Chidambaram [@padmasree], 2004, proposed a simple synthesis method for stable and unstable first-order processes with time delay by matching the coefficients of the closed-loop characteristic equation.
- The analytical rules of [@kaya], 2017, give closed-form PI and PID settings for unstable processes with time delay, each optimal for an integral error criterion (ISTE or IST²E). Because they are simple, published and optimal for a stated criterion, they are used as the classical PID baseline in this project wherever they apply.

All of these methods return one fixed set of gains for one model. They are a fair benchmark for a learned controller, because they are the best that a careful engineer would choose without learning. However, the gains do not change when the error changes during the transient, and a single choice must balance a fast rise against a low overshoot.

### Adaptive and gain-scheduled PID control

The idea that PID gains should change with operating conditions is much older than reinforcement learning.

- Åström and Wittenmark [@astrom_adaptive] describe model-reference adaptive control and self-tuning regulators, in which the controller parameters are updated online from an identified model. These methods are well founded but need a process model and careful design to stay stable.
- Zhao, Tomizuka and Isaka [@zhao_fuzzy], 1993, scheduled the PID gains with fuzzy rules based on the error and its rate of change. This gives strong gains far from the setpoint and gentle gains near it, much like the behaviour the RL agent in this project learns.
- Explicit model predictive control [@bemporad], 2002, moves the heavy optimisation offline and leaves a simple piecewise function to be evaluated online, which makes an advanced controller cheap enough for embedded hardware.

These works show two things that this project relies on. Changing the gains during the response can improve on a fixed PID, and the expensive part of a controller can be done offline so that only a cheap function runs online. Fuzzy and adaptive schedules, however, have to be designed by hand or from a model. Reinforcement learning can learn the schedule from simulated experience instead.

### Reinforcement learning for control

Reinforcement learning (RL) is a way for a program, called the agent, to learn a control policy by trial and error, guided by a reward signal [@sutton].

- Barto, Sutton and Anderson [@barto], 1983, used an adaptive critic to learn to balance a pole on a moving cart. This cart-and-pole problem became the standard benchmark of learning control. Furuta *et al.* [@furuta], 1992, introduced the rotary-arm version of this benchmark, and Åström and Furuta [@astrom_furuta], 2000, gave an energy-based method to swing it up. These two benchmarks are the basis of the two nonlinear unstable processes in this project.
- Mnih *et al.* [@mnih], 2015, combined RL with deep neural networks (deep RL) and learned to play video games from screen pixels. Lillicrap *et al.* [@ddpg], 2016, extended deep RL to continuous actions, which control problems need.
- Schulman *et al.* introduced trust region policy optimisation [@trpo], 2015, which limits how far each update may move the policy, and then proximal policy optimisation (PPO) [@schulman], 2017, which keeps the same idea with a much simpler clipped objective. PPO is the algorithm used in this project.
- Henderson *et al.* [@henderson], 2018, showed that deep RL results change a great deal with the random seed and with small implementation details. They recommended reporting results over several independently trained agents, which this project does.
- Kober, Bagnell and Peters [@kober], 2013, surveyed RL in robotics and pointed out the gap between results in simulation and on real hardware. Tobin *et al.* [@tobin], 2017, narrowed that gap with domain randomisation, in which the simulated model parameters are varied during training.
- In process control, Spielberg, Gopaluni and Loewen [@spielberg], 2017, trained deep actor–critic agents to control single-loop and multi-loop processes without a model. Shin *et al.* [@shin_rl], 2019, and Nian, Liu and Huang [@nian], 2020, reviewed RL for process control. Both reviews note that an agent that outputs the control input directly is hard to trust and to certify in a plant, and both point to combining RL with established controllers as a practical route.

The lesson for this project is that deep RL can learn good continuous control, but an agent that directly drives the actuator is a black box that plant engineers are reluctant to accept. Letting the agent choose the gains of a familiar PID controller keeps the controller structure that engineers already understand.

### Reinforcement learning for PID tuning

Several studies have used RL to choose PID gains rather than the control input itself.

- Carlucho *et al.* [@carlucho17], 2017, used incremental Q-learning to tune several PID controllers of a mobile robot in real time, on the real robot. The action space was discrete, so the gains changed in fixed steps.
- Carlucho *et al.* [@carlucho20], 2020, moved to deep actor–critic RL with continuous actions to adapt the PIDs of a multi-input multi-output mobile robot, tested in simulation and in real time.
- Dogru *et al.* [@dogru], 2022, used RL for autonomous PID tuning in process control, with attention to keeping the loop safe during learning.
- Lawrence *et al.* [@lawrence], 2022, made the PID itself the policy of the agent, so that the trained result is an ordinary PID that can run on a programmable logic controller. They tested it on a real experimental process.
- Lakhani, Chowdhury and Lu [@lakhani], 2022, used deterministic policy gradient tuning with a check that keeps the closed loop stable while the agent explores.
- Shuprajhaa, Sujit and Srinivasan [@shuprajhaa], 2022, proposed a modified PPO (m-PPO) that tunes a PID online for linear and nonlinear open-loop unstable processes. Reward shaping and early stopping make the training stable on processes where a bad gain choice makes the output escape. This is the starting point of this project.

Most of these studies use stable processes or mobile robots. Open-loop unstable processes, where a poor gain choice ends the episode, are covered mainly by [@shuprajhaa]. The baseline PID in many studies is hand-tuned with gains that are not stated, which makes the size of the improvement hard to judge. In addition, the learned controller is usually tested in simulation or on a normal computer that talks to the process.

### Edge deployment and networked control

When the controller does not run beside the process, the measurement and the control input travel over a communication link.

- Zhang, Branicky and Phillips [@zhang_ncs], 2001, analysed networked control systems and showed that the delay and jitter added by the network can destabilise a loop that is stable without them. Hespanha, Naghshtabrizi and Xu [@hespanha], 2007, surveyed later results on delay, packet loss and sampling in such loops. Unstable processes are the most sensitive to this delay.
- Shi *et al.* [@shi_edge], 2016, and Satyanarayanan [@satya], 2017, described edge computing, in which computing is placed next to the data source to cut latency and dependence on the network.
- Lai, Suda and Chandra [@cmsisnn], 2018, wrote optimised neural network routines for Arm Cortex-M microcontrollers, the processor family used in this project, and showed several-fold speed-ups over a plain implementation. David *et al.* [@tflm], 2021, presented a framework for running neural networks on microcontrollers with a few hundred kilobytes of memory.

These works show that small neural networks can run on microcontrollers and that removing the communication link matters most for unstable loops. They concern general neural network inference or general network effects, though. Measured results for an RL-tuned PID running in real time on a microcontroller, compared with the same controller on a normal computer, are rarely reported.

### Research gap

Three gaps follow from this review.

1. RL-based PID tuning has been studied mostly on stable processes and robots. Open-loop unstable processes, including nonlinear ones with more than one output, have received much less attention.
2. RL results are often compared with a PID whose tuning is not stated. A comparison with published classical tuning rules for unstable processes, over several independently trained agents, gives a clearer and fairer measure of the improvement.
3. Learned PID tuners are rarely deployed on low-cost edge hardware with measured timing. The effect of moving the controller from a normal computer to the edge, in computation time, loop latency and control quality, has not been measured for this kind of controller.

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
