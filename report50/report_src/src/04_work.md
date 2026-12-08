# Results and Discussion {#sec:work}

This chapter presents and discusses the results. It first takes the five processes one at a time. Each of these sections is complete in itself: it gives the process model, its classical PID, the training of its RL agent and the comparison of the three controllers on that process, followed by its robustness tests and a discussion. The later sections draw the results together: setpoint tracking, disturbance rejection, the edge deployment on the microcontroller, computation time and loop latency, the online gain adaptation of the agent on all five processes, and an overall discussion with the limitations of the work.

## Experimental set-up and the three controllers {#sec:setup}

All experiments were run with the software tools of [@tbl:tools]. Every process is one Python file with the same layout (model, sample time, limits, setpoints, test settings), so the learning code, the grid search and all tests work unchanged for every process. Every experiment script writes its table to a text file and its plot to an image, so each number in this report can be traced to a file in the project repository. A 1,000,000-step training run took 70–85 minutes on an 8-core normal computer for CS1–CS3, about 13 minutes for one CS4 run and about 16 minutes for the CS5 run.

| Tool | Version | Used for |
|---|---|---|
| Python / NumPy [@numpy] | 3.14 / 2.5 | process models, PID, metrics, grid search |
| gymnasium [@towers] | 1.3 | the RL environment interface |
| Stable-Baselines3 [@raffin] / PyTorch [@pytorch] | 2.9 / 2.14 (CPU) | PPO training and the agents' networks |
| Matplotlib [@matplotlib] | 3.11 | all plots |
| arm-none-eabi-gcc / STM32CubeF4 | 13.3 / 1.28.3 | firmware build |
| pyOCD / ST-LINK | – | flashing and live memory access over SWD |

: Software tools used in the project {#tbl:tools}

The five processes are listed in [@tbl:proc]. Each is named by its control-theory class and gets harder than the one before.

| Case | Process class | Model | Sample time |
|---|---|---|---|
| CS1 | First-order unstable process | G(s) = 1/(s − 1) | 0.1 s |
| CS2 | First-order unstable process with time delay | G(s) = e^−0.4s^/(s − 1) | 0.1 s |
| CS3 | First-order unstable lead–lag process | G(s) = (0.77248 s − 0.1727)/(3.1 s − 1) | 1 time unit |
| CS4 | Nonlinear second-order unstable SIMO process, translational coupling | [@eq:accel] | 0.02 s |
| CS5 | Nonlinear second-order unstable SIMO process, rotary coupling | [@eq:furuta] | 0.01 s |

: The five unstable processes used in this project {#tbl:proc}

On every process three controllers are compared:

1. Classical PID: one PID with constant gains. On CS1–CS3 it is the published tuning rule for unstable processes [@kaya] with the lowest ISE on that process. No published rule exists for the nonlinear SIMO processes CS4 and CS5, so there it is a conventional PID (b = 1) with constant gains tuned offline on the step test. It needs no network and is simulated with the edge latency of 0.584 ms.
2. Proposed edge-deployed RL-PID: the deployed agent of the process running on the STM32F407, simulated with the measured edge latency of 0.584 ms ([@sec:edgeres]).
3. Computer-based RL-PID: the same agent running on a normal computer and connected over a USB link with the typical 16 ms delay (assumed) plus the measured computation time and operating-system jitter ([@sec:edgeconcept]). On CS5, where the 16 ms link loses the process, the best-case 2 ms link is used ([@sec:cs5]).

The results tables give the four step-test metrics and the peak deviation and IAE after a disturbance step. The bar charts show the same six numbers for the three controllers, one panel per metric, and the response figures show (a) the setpoint step and (b) the disturbance.

## CS1: first-order unstable process {#sec:cs1}

### Process model

CS1 is a first-order unstable process, described by

$$\frac{dy}{dt} = a\,y + K\,u \quad\Longleftrightarrow\quad G(s) = \frac{K}{s - a}, \qquad a > 0$$ {#eq:first}

Its pole s = a lies in the right half of the s-plane. With proportional control u = −Kp·y the closed loop becomes dy/dt = (a − K·Kp)·y, which is stable only if K·Kp > a: the minimum gain of an unstable process. The controller is digital and holds its output constant over each sample (a zero-order hold). The exact solution of [@eq:first] over one sample of length T is [@franklin]:

$$y[k+1] = A\,y[k] + B\,u[k], \qquad A = e^{aT}, \quad B = \frac{K\,(e^{aT} - 1)}{a}$$ {#eq:zoh}

For CS1 (a = 1, K = 1, T = 0.1 s): A = 1.10517 and B = 0.10517, so any output that is not corrected grows by about 10.5 % every sample. [@eq:zoh] has zero integration error and is exactly what the code of [@shuprajhaa] computes, so our simulation and that of [@shuprajhaa] agree number for number.

### Classical PID

The classical PID of CS1 is the PI rule optimised for ISTE [@kaya], which gave the lowest ISE of the four published rules on this process: Kp = 8.087, τi = 0.693 s, τd = 0.

### Training of the RL agent

CS1 is where the method was developed. We first trained the agent with the original m-PPO reward of [@shuprajhaa] (error penalty −min(0.01·e², 5), in-band bonus, crash penalty −20, fixed gain ranges Kp 0–20, τi 0–2, τd 0–2) for 500,000 steps and three seeds. The agents gave 55.4 % overshoot, 2.23 s settling time, ISE 0.143 and IAE 0.291 on average. The reason for the large overshoot is the tiny error penalty: an error of 0.5 costs only 0.0025 per sample, so overshoot costs the agent almost nothing.

Raising the error penalty to 10·e² made two seeds better, but one seed learned to crash on purpose, because with a large penalty per sample and only −20 for crashing, ending the episode early was cheaper than staying alive. Charging −5000 for every remaining sample after a crash removed this loophole. The overshoot term 100·ov² was then added, and checks with constant gains showed that the agents were pushing against the edge of the fixed gain ranges whenever the good controllers lay outside them. This led to the anchor mapping, the settling-band bonus, the validation checkpoint and the small starting exploration of [@sec:design]. With exploration noise of standard deviation 1 no training run improved on the anchor; reducing it to 0.2 was the only change in the next round, and every later agent was trained this way (version improved_v6b).

The five trained agents average 19.4 % overshoot, 1.20 s settling time, ISE 0.112 and IAE 0.204. The deployed agent is seed 2.

### Results

[@tbl:cs1res], [@fig:cs1bars] and [@fig:cs1resp] compare the three controllers on CS1.

| Controller | OS (%) | t~s~ (s) | ISE | IAE | Peak after disturbance (output units) | IAE after disturbance |
|---|---|---|---|---|---|---|
| Classical PID | 26.2 | 1.8 | 0.131 | 0.294 | 0.0240 | 0.0174 |
| Proposed edge-deployed RL-PID | 15.7 | 0.9 | 0.106 | 0.164 | 0.0210 | 0.0092 |
| Computer-based RL-PID (16 ms link) | 28.1 | 0.9 | 0.117 | 0.185 | 0.0243 | 0.0092 |

: Step-test and disturbance results of the three controllers on CS1 (lower is better) {#tbl:cs1res}


![Comparison of the three controllers on CS1 for each metric (lower is better)](figures/cs1_bars.png){#fig:cs1bars width=100%}

![Responses of the three controllers on CS1: (a) setpoint step from 0 to 1, (b) disturbance step](figures/cs1_responses.png){#fig:cs1resp width=100%}

The proposed edge-deployed RL-PID is better than the classical PID on all six measures. It lowers the overshoot from 26.2 % to 15.7 %, halves the settling time from 1.8 s to 0.9 s and lowers the ISE by 19 % and the IAE by 44 %. It also rejects the disturbance better: the peak deviation is 12 % smaller and the IAE after the disturbance is about half. The computer-based RL-PID uses the same agent, but the 16 ms delay is 16 % of the 100 ms sample, and its overshoot rises to 28.1 % and its ISE by 10 %. With a best-case 2 ms link the computer-based loop is almost as good as the edge loop (17.4 % overshoot, ISE 0.107). On this slow process the link delay therefore costs some overshoot but does not change the outcome.

### Robustness

The agents were tested, with no retraining, under sensor noise (standard deviation 0.01 and 0.05) and under changes of the unstable pole and of the process gain by ±20 %. Averaged over the five agents, the RL-PID had a lower ISE than the classical PID in 5 of 6 scenarios; the exception is strong noise (0.188 against 0.184). In a Monte Carlo study over 200 random processes, with every parameter changed by up to ±20 % and sensor noise 0.01, the median and 90th-percentile ISE were 0.118 and 0.126 for the RL-PID against 0.132 and 0.147 for the classical PID, and no controller ran away. On a 9 × 9 grid of process changes both controllers work in all 81 cells, and the RL-PID has the lower ISE in 64 of them. The total movement of the actuator, Σ|u~k~ − u~k−1~|, is slightly higher for the RL-PID (23.9 against 20.6).

### Discussion

CS1 is the easiest process, and the RL-PID improves every measure, including disturbance rejection. The improvement comes mainly from the way the agent changes its integral action during the response, which is examined in [@sec:adapt]. The edge deployment gives the best result, but on a 100 ms sample the computer-based loop with a fast link is close to it.

## CS2: first-order unstable process with time delay {#sec:cs2}

### Process model

CS2 is CS1 with the input delayed by θ = 0.4 s, which is exactly d = 4 samples (in code, a queue of the last four inputs):

$$y[k+1] = A\,y[k] + B\,u[k-d], \qquad d = \theta/T = 4$$ {#eq:cs2}

Why the gain window is narrow. With proportional control the loop transfer function is L(s) = Kp·e^−0.4s^/(s − 1). The lower limit, Kp > 1, comes from the unstable pole. The upper limit is reached when the phase of L(jω) is −180° while its magnitude is 1 [@ogata]:

$$0.4\,\omega = \arctan\omega \;\Rightarrow\; \omega \approx 3.16\ \text{rad/s}, \qquad K_{p,\max} = \sqrt{\omega^2 + 1} \approx 3.3$$ {#eq:kpmax}

So a proportional controller only works for 1 < Kp < 3.3, whereas CS1 tolerates Kp up to about 20. This single number explains most of what happened on CS2 during the agent's development (see the training notes below).

### Classical PID

The classical PID of CS2 is the PID rule optimised for IST²E [@kaya]: Kp = 2.742, τi = 1.812 s, τd = 0.193 s.

### Training of the RL agent

The time delay made CS2 the process that shaped the final method. All the earlier reward versions, trained with three seeds each on CS2 with no other change, failed (24 agents). Versions with the small crash penalty ended up giving no control at all, and those with the worst-case crash penalty ended in a large sustained oscillation. The reason is [@eq:kpmax]: a proportional controller is stable on CS2 only for 1 < Kp < 3.3, and the fixed gain ranges used for CS1 contained no stable PID for CS2 at all. Choosing the ranges for each process by hand gave the first working CS2 agent, and the anchor mapping later made that choice automatic. With the final method all five seeds trained successfully. They average 92.5 % overshoot, 6.88 s settling time, ISE 1.332 and IAE 2.070. The deployed agent is seed 3.

### Results

| Controller | OS (%) | t~s~ (s) | ISE | IAE | Peak after disturbance (output units) | IAE after disturbance |
|---|---|---|---|---|---|---|
| Classical PID | 177.3 | 10.4 | 2.545 | 2.956 | 0.157 | 0.209 |
| Proposed edge-deployed RL-PID | 83.5 | 5.7 | 1.215 | 1.959 | 0.161 | 0.278 |
| Computer-based RL-PID (16 ms link) | 89.9 | 4.9 | 1.243 | 1.951 | 0.167 | 0.277 |

: Step-test and disturbance results of the three controllers on CS2 (lower is better) {#tbl:cs2res}


![Comparison of the three controllers on CS2 for each metric (lower is better)](figures/cs2_bars.png){#fig:cs2bars width=100%}

![Responses of the three controllers on CS2: (a) setpoint step from 0 to 1, (b) disturbance step](figures/cs2_responses.png){#fig:cs2resp width=100%}

[@tbl:cs2res], [@fig:cs2bars] and [@fig:cs2resp] show that on setpoint tracking the proposed edge-deployed RL-PID is far better than the classical PID: the overshoot falls from 177 % to 83 %, the settling time from 10.4 s to 5.7 s, the ISE by 52 % and the IAE by 34 %. The classical PID oscillates for about 10 s after the step. Under a disturbance step, however, the classical PID is better: its peak deviation is about the same (0.157 against 0.161), but its IAE after the disturbance is 25 % lower (0.209 against 0.278), because the agent was never trained with disturbances and recovers more slowly. The computer-based RL-PID is close to the edge loop on this process (overshoot 89.9 %, ISE 1.243): the 0.4 s process delay is much longer than the 16 ms link delay, so the extra delay adds little.

### Robustness

Under noise and model changes (delay 0.3 s or 0.5 s, gain ±20 %) the RL-PID had the lower ISE in all 6 scenarios. The classical PID degrades sharply with a longer delay or a higher gain: with a 0.5 s delay its ISE is 3,555 against 6.58 for the RL-PID, and with a 20 % higher gain 2,664 against 3.43, both sustained oscillations. In the Monte Carlo study the median and 90th-percentile ISE were 1.626 and 17.3 for the RL-PID against 8.649 and 12,328 for the classical PID, which ran away once. On the 9 × 9 grid, however, the classical PID works in more cells (42 against 32), because delays longer than 0.4 s were not part of the agents' training; where both work, the RL-PID has the lower ISE in 18 of 28 cells. The RL-PID also moves the actuator about half as much (17.1 against 34.1).

### Discussion

On the time-delay process the agent gives a much better and much less oscillatory setpoint response, and it tolerates the nominal changes of delay and gain better. Its two weaknesses are slower recovery from disturbances and a smaller working range for delays longer than the one it was trained on. Both come from what the training covered, not from the controller structure, and are listed as future work.

## CS3: first-order unstable lead–lag process {#sec:cs3}

### Process model

The CS3 of [@shuprajhaa] has a numerator of the same order as the denominator, so it splits into a direct term D and a strictly proper part:

$$G(s) = D + \frac{c}{s - a}, \qquad D = 0.2492, \qquad \frac{c}{s-a} = \frac{0.02467}{s - 0.3226}$$ {#eq:cs3}

The code of [@shuprajhaa] computes the output as y = C·x only, so the direct term D·u is never added [@pycontrol]. The published results were therefore obtained on c/(s − a), and we simulate CS3 the same way. Replaying the gain sequence recorded in the result files of [@shuprajhaa] through our PID and CS3 model reproduces the recorded output to within 1.3 × 10⁻¹⁵, which confirms that the model is the same. With T = 1: A = 1.38069 and B = 0.02912. CS3 is hard because the process gain is small (so the ±100 limit is reached), the sampling is coarse (the output grows by 38 % in one sample).

### Classical PID

The classical PID of CS3 is the PI rule optimised for IST²E [@kaya]: Kp = 60.356, τi = 2.985 time units, τd = 0. Its large gain reflects the small process gain.

### Training of the RL agent

CS3 was trained with the final method and no change. All five seeds trained successfully. They average 33.1 % overshoot, a settling time of 6.2 samples, ISE 1.174 and IAE 1.727. The deployed agent is seed 3.

### Results

| Controller | OS (%) | t~s~ (samples) | ISE | IAE | Peak after disturbance (output units) | IAE after disturbance |
|---|---|---|---|---|---|---|
| Classical PID | 134.3 | 10 | 3.196 | 3.583 | 0.0337 | 0.0575 |
| Proposed edge-deployed RL-PID | 25.3 | 7 | 1.122 | 1.712 | 0.0373 | 0.339 |
| Computer-based RL-PID (16 ms link) | 29.7 | 5 | 1.133 | 1.687 | 0.0374 | 0.339 |

: Step-test and disturbance results of the three controllers on CS3 (lower is better) {#tbl:cs3res}


![Comparison of the three controllers on CS3 for each metric (lower is better; times in samples)](figures/cs3_bars.png){#fig:cs3bars width=100%}

![Responses of the three controllers on CS3: (a) setpoint step from 0 to 1, (b) disturbance step](figures/cs3_responses.png){#fig:cs3resp width=100%}

On CS3 the proposed edge-deployed RL-PID gives the largest tracking improvement of the first-order processes ([@tbl:cs3res], [@fig:cs3bars], [@fig:cs3resp]): the overshoot falls from 134 % to 25 %, the settling time from 10 to 7 samples, the ISE by 65 % and the IAE by 52 %. Under a disturbance step the classical PID is clearly better: the peaks are similar (0.034 against 0.037), but the classical PID's IAE after the disturbance is about one sixth of the agent's (0.058 against 0.339), because the agent keeps a weak integral action near the setpoint and was never trained on disturbances. The sample time here is a whole time unit, so the 16 ms link delay is negligible, and the computer-based RL-PID gives almost the same result as the edge loop (overshoot 29.7 %, ISE 1.133; it settles in 5 samples instead of 7, because the slightly different response enters the 2 % band earlier).

### Robustness

Under noise and model changes the RL-PID had the lower ISE in all 6 scenarios; with a 20 % higher process gain the classical PID's ISE rose to 315 against 1.46 for the RL-PID, and with strong noise it was 8.31 against 2.64. In the Monte Carlo study the median and 90th-percentile ISE were 1.287 and 1.532 for the RL-PID against 4.000 and 269.0 for the classical PID. On the 9 × 9 grid the RL-PID works in 63 cells against 54 for the classical PID, and where both work it has the lower ISE in 36 of 54. It also moves the actuator far less (135 against 508), so the better tracking does not cost extra actuator wear.

### Discussion

CS3 is the hardest first-order process: its gain is small, the actuator saturates and the output grows by 38 % in a single sample. Here the agent gives the largest improvement in setpoint tracking and in robustness to model changes, while the classical PID remains better at removing a constant disturbance.

## CS4: nonlinear second-order unstable SIMO process, translational coupling {#sec:cs4}

### Process model

In CS4 a single force input F moves a carriage along a straight track, and a rigid link hinged on the carriage must be held at the wanted angle φ from vertical. One input drives two coupled motions (carriage position x and link angle φ), so the process is SIMO. The parameters ([@tbl:cs4par]) are those of a classic learning-control benchmark [@barto], which is also gymnasium's `CartPole-v1` environment [@towers].

| Carriage mass M | Link mass m | Link half-length l | g | Input limit | Sample time |
|---|---|---|---|---|---|
| 1.0 kg | 0.1 kg | 0.5 m | 9.8 m/s² | ±10 N | 0.02 s |

: Parameters of CS4 [@barto] {#tbl:cs4par}

Lagrange's equations for x and φ, solved for the two accelerations, give the benchmark's form [@barto]:

$$\text{tmp} = \frac{F + m\,l\,\dot\varphi^2\sin\varphi}{M+m}, \quad \ddot\varphi = \frac{g\sin\varphi - \cos\varphi\cdot\text{tmp}}{l\left(\tfrac{4}{3} - \dfrac{m\cos^2\varphi}{M+m}\right)}, \quad \ddot x = \text{tmp} - \frac{m\,l\,\ddot\varphi\cos\varphi}{M+m}$$ {#eq:accel}

Because the process is nonlinear, it is advanced by one fourth-order Runge–Kutta step [@butcher] per sample, with the force held over the sample. Linearising around upright (sin φ ≈ φ, cos φ ≈ 1) gives a second-order transfer function from force to angle with poles at ±p:

$$p = \sqrt{\frac{g}{l\left(\tfrac{4}{3} - \frac{m}{M+m}\right)}} = 3.97\ \text{rad/s}$$ {#eq:linpend}

so without control a small tilt grows by a factor e every 0.25 s. One PID acts on the angle in degrees, with exactly the same PID code as CS1–CS3; the force is F = −u. The step test asks for a 5° lean, held for 4 s. Holding a lean needs a constantly accelerating carriage, which is possible because the carriage position is not limited.

### Classical PID

No published tuning rule exists for this nonlinear process, so the classical PID is a conventional PID (b = 1) with constant gains tuned offline on the step test: Kp = 8.0 N/°, τi = 0.1 s, τd = 0.08 s.

### Training of the RL agent

CS4 was trained in four rounds. With the CS1–CS3 method unchanged, the agent only tied the classical PID, because that PID already pushes about as hard as the 10 N force limit allows. Training on a randomly changed process in every episode (link half-length 0.3–0.75 m, link mass 0.05–0.2 kg, carriage mass 0.6–2.0 kg) lowered the worst 10 % of ISE over 200 random processes by 20 %. Giving the agent a fourth output for the setpoint weight b let it soften the proportional reaction to the setpoint jump, and finally the anchor was extended with a starting b (Kp 8.0, τi 3.1 s, τd 0.06 s, b 0.95, from the same offline grid search). This final version (improved_v7b) is used for CS4 and CS5. The five seeds average 3.1 % overshoot, 0.25 s settling time, ISE 1.757 and IAE 0.548. The deployed agent is seed 2.

### Results

| Controller | OS (%) | t~s~ (s) | ISE | IAE | Peak after disturbance (deg) | IAE after disturbance |
|---|---|---|---|---|---|---|
| Classical PID | 16.9 | 0.42 | 1.830 | 0.602 | 0.0914 | 0.0162 |
| Proposed edge-deployed RL-PID | 0.0 | 0.34 | 1.816 | 0.620 | 0.116 | 0.278 |
| Computer-based RL-PID (16 ms link) | 33.4 | > 4 (not settled) | 3.615 | 2.642 | 1.094 | 1.899 |

: Step-test and disturbance results of the three controllers on CS4 (lower is better) {#tbl:cs4res}


![Comparison of the three controllers on CS4 for each metric (lower is better; angles in degrees)](figures/cs4_bars.png){#fig:cs4bars width=100%}

![Responses of the three controllers on CS4: (a) 5° setpoint step, (b) disturbance step of 1 N](figures/cs4_responses.png){#fig:cs4resp width=100%}

On CS4 ([@tbl:cs4res], [@fig:cs4bars], [@fig:cs4resp]) the proposed edge-deployed RL-PID reaches the 5° setpoint without overshoot (0 % against 16.9 %) and settles in 0.34 s against 0.42 s. The ISE and IAE are nearly the same for both (1.816 against 1.830 and 0.620 against 0.602). The error cannot shrink much on this process, because every good controller already uses the full force range during the step: tuning cannot beat a physical limit, but it can decide how smoothly the output arrives. Under a 1 N disturbance the classical PID is better: its peak is 0.091° against 0.116°, and its IAE after the disturbance is much smaller (0.016 against 0.278), again because disturbances were not part of training.

The computer-based RL-PID shows the effect of the link delay. The 16 ms delay is 80 % of the 20 ms sample, and the same agent then overshoots by 33.4 %, does not settle within the 4 s test, doubles the ISE and has a 9 times larger peak after the disturbance, all because the delayed corrections excite a sustained oscillation. With a best-case 2 ms link the computer-based loop is still close to the edge loop (0 % overshoot, ISE 1.832).

### Robustness

On 200 random CS4 processes (link length, link mass and carriage mass all changed) the RL-PID has a lower median ISE than the classical PID (1.932 against 2.042) and less than a third of its median overshoot (7.4 % against 25.0 %), and neither controller fell. Across a 7 × 7 grid of link lengths and carriage masses the RL-PID has the lower ISE in all 49 cells.

### Discussion

On the translational SIMO process the agent removes the overshoot and shortens the settling time across a wide range of process changes, while the ISE is set mainly by the actuator limit. The process is fast enough that where the controller runs matters: at the edge the agent performs as designed, while with a typical USB link to a normal computer the loop oscillates.

## CS5: nonlinear second-order unstable SIMO process, rotary coupling {#sec:cs5}

### Process model

In CS5 a motor turns a horizontal arm in a horizontal plane, and a link hinged at the arm's tip must be held at the wanted angle α from vertical. Again one input (the motor torque τ) drives two coupled motions (arm angle θ and link angle α), so it is a SIMO process, but now the coupling is rotary: the link also feels the centrifugal effect of the spinning arm. This class of process was introduced by Furuta *et al.* [@furuta]. We use the model and the parameters of Lee and Chang [@lee_chang], which are taken from a commercial laboratory rig ([@tbl:cs5par]). With q = (θ, α), their equations of motion are

$$\left(I_{10} + I_{11}\sin^2\alpha\right)\ddot\theta - I_{12}\cos\alpha\,\ddot\alpha + 2I_{11}\sin\alpha\cos\alpha\,\dot\theta\,\dot\alpha + I_{12}\sin\alpha\,\dot\alpha^2 = \tau$$ {#eq:furuta}

$$-I_{12}\cos\alpha\,\ddot\theta + I_2\,\ddot\alpha - I_{11}\sin\alpha\cos\alpha\,\dot\theta^2 - V_0\sin\alpha = 0$$ {#eq:furuta2}

with I~10~ = J~1~ + m~2~l~1~², I~11~ = m~2~l~2~²/3, I~12~ = m~2~l~1~l~2~/2, I~2~ = J~2~ + m~2~l~2~²/4 and V~0~ = m~2~l~2~g/2 [@lee_chang].

| Arm mass m₁ / length l₁ | Link mass m₂ / length l₂ | Inertias J₁ / J₂ | Torque limit | Sample time |
|---|---|---|---|---|
| 0.095 kg / 0.085 m | 0.024 kg / 0.129 m | 5.72 × 10⁻⁵ / 3.33 × 10⁻⁵ kg·m² | ±0.05 N·m (our choice) | 0.01 s (our choice) |

: Parameters of CS5 (masses, lengths and inertias from [@lee_chang]) {#tbl:cs5par}

The model is ideal (no friction), and the motor is treated as a torque source; the torque limit and the 100 Hz sample time are our own choices for a small servo drive. Linearising around upright gives

$$\ddot\alpha = \frac{I_{10}V_0\,\alpha + I_{12}\,\tau}{I_{10}I_2 - I_{12}^2} \;\Rightarrow\; \text{poles at } \pm\sqrt{\frac{I_{10}V_0}{I_{10}I_2 - I_{12}^2}} = \pm 16.2\ \text{rad/s}$$ {#eq:linfuruta}

so a small tilt grows by a factor e every 0.062 s, four times faster than CS4. The model is integrated with one fourth-order Runge–Kutta step per sample and controlled by the same PID on the link angle in degrees. The step test asks for a 3° lean held for 1 s: holding a lean needs a constantly accelerating arm, and after about 1 s the arm spins fast enough for the centrifugal term of [@eq:furuta] to change the dynamics noticeably, which is why the hold is shorter than for CS4.

### Classical PID

As for CS4, the classical PID is a conventional PID (b = 1) with constant gains tuned offline on the step test: Kp = 0.008 N·m/°, τi = 0.25 s, τd = 0.025 s.

### Training of the RL agent

CS5 was trained directly with the final CS4 method (improved_v7b), without any change to the learning code; only the process file is new. The offline grid search gave its anchor (⟦CS5PID2⟧ for Kp / τi / τd / b). Domain randomisation varied the link mass (0.016–0.034 kg), the link length (0.10–0.16 m) and the arm mass (0.07–0.13 kg), and the three validation tests (0 → 1.5°, 0 → 3.5°, 1.5° → 3.0°) were also run on three changed processes. One seed was trained for 1,000,000 steps; the checkpoint with the best validation score is the deployed agent. It gives 7.1 % overshoot, 0.30 s settling time, ISE 0.173 and IAE 0.114 without latency.

An earlier notebook study of the same process class was available as a separate report. It gives only summary numbers, no time responses and no timing, and its classical PI numbers are identical to those of the same PI on the first-order process CS1, which suggests that its baseline was run on the first-order model. For these reasons CS5 was rebuilt here from a published model, so that it can be scored, plotted and deployed exactly like the other four processes.

### Results

| Controller | OS (%) | t~s~ (s) | ISE | IAE | Peak after disturbance (deg) | IAE after disturbance |
|---|---|---|---|---|---|---|
| Classical PID | 29.7 | 0.67 | 0.206 | 0.201 | 0.691 | 0.160 |
| Proposed edge-deployed RL-PID | 9.3 | 0.37 | 0.181 | 0.125 | 0.822 | 0.278 |
| Computer-based RL-PID (2 ms link) | 27.9 | > 1 (not settled) | 0.357 | 0.410 | 0.944 | 0.278 |

: Step-test and disturbance results of the three controllers on CS5 (lower is better) {#tbl:cs5res}


![Comparison of the three controllers on CS5 for each metric (lower is better; angles in degrees; the computer-based RL-PID uses the best-case 2 ms link)](figures/cs5_bars.png){#fig:cs5bars width=100%}

![Responses of the three controllers on CS5: (a) 3° setpoint step, (b) disturbance step of 0.005 N·m (computer-based RL-PID with the 2 ms link)](figures/cs5_responses.png){#fig:cs5resp width=100%}

On CS5 ([@tbl:cs5res], [@fig:cs5bars], [@fig:cs5resp]) the proposed edge-deployed RL-PID lowers the overshoot from 29.7 % to 9.3 %, the settling time from 0.67 s to 0.37 s, the ISE by 12 % and the IAE by 38 %. Under a disturbance step the classical PID is better (peak 0.691° against 0.822°, IAE 0.160 against 0.278).

CS5 is the fastest process: its sample is 10 ms and its unstable pole is 16.2 rad/s, so a 16 ms link delay is longer than a whole sample. With the typical 16 ms link the deployed agent loses control of the process at once. To check whether this is only a matter of training, a second CS5 agent was trained with exactly the same method but with the 16 ms delay inside its training environment, starting from a PID found by the same grid search on the delayed process (Kp = 0.00135 N·m/°, τi = 3.7 s, τd = 0.05 s, b = 0.6). This delay-aware agent stays upright in the step test, but it is slow: after 1 s it holds about 2° instead of 3°, its ISE (2.000) is about 11 times that of the edge-deployed RL-PID, and it loses control under the disturbance. Even a controller trained for the delay cannot make a loop that reacts 16 ms late perform like one that reacts in 0.6 ms.

For this reason [@tbl:cs5res] and [@fig:cs5bars] show the computer-based RL-PID with the best-case 2 ms USB link, the only computer-based case that keeps control in both tests. Even then the same agent triples its overshoot (27.9 % against 9.3 %), does not settle within the 1 s test, and has about twice the ISE (0.357 against 0.181) and three times the IAE (0.410 against 0.125) of the edge loop. After the disturbance its peak is 15 % larger (0.944° against 0.822°), with the same IAE (0.278). Only the edge loop keeps this process at its designed performance.

### Robustness

CS5 was trained with domain randomisation over the ranges given above, and each validation test was run on three changed processes; the selected agent controls all of them. Because only one seed was trained, the seed-to-seed spread on CS5 is not known, and a full Monte Carlo study was not run for this process.

### Discussion

The method carried over to the rotary SIMO process without any change to the learning code and with a single training run, and it improves every tracking measure. CS5 also gives the clearest case for edge deployment: on a process this fast, the place where the controller runs decides whether the loop works at all.
