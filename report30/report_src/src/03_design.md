# Concept Design and Methodology {#sec:method}

## Overall methodology

The project has two phases ([@fig:method]). In Phase I (simulation) the five processes and the PID loop are modelled, the RL agent is designed (its inputs, its gain outputs and its reward), trained with PPO on random setpoints, and evaluated with step tests, disturbance tests, noise and random-process stress tests. In Phase II (hardware) the trained network is converted to C code, deployed on the STM32F407 microcontroller and validated in real time, and the edge-deployed controller is compared with the same controller running on a normal computer.

![Overall methodology of the project](figures/methodology5.png){#fig:method width=80%}

## The PID controller

A PID controller looks at the error *e = r − y* (setpoint minus output) and pushes the process in proportion to three things [@astrom]: how big the error is now (P), how much error has built up over time (I, which removes a permanent error but can cause overshoot), and how fast the output is changing (D, which damps the response). In the discrete form used throughout this project, with sample time Δt:

$$u_k = K_p\,(b\,r_k - y_k) + K_i \sum_{j \le k} e_j\,\Delta t \;-\; K_d\,\frac{y_k - y_{k-1}}{\Delta t}$$ {#eq:pid}

where *b* is the *setpoint weight* (b = 1 is an ordinary PID; b < 1 gives a two-degree-of-freedom, 2-DOF, PID [@astrom]). The gains are expressed through an integral time τi and a derivative time τd, with the same formulas as the reference work [@shuprajhaa]:

$$K_i = \frac{K_p}{\tau_i + 0.01}, \qquad K_d = K_p\,\tau_d$$ {#eq:gains}

The small 0.01 only prevents a division by zero when τi = 0. Every process uses the same PID code, in positional form, with the derivative acting on the measurement (no 'derivative kick'), anti-windup on the integral and an output limit (±100; ±10 N and ±0.05 N·m for the SIMO processes) [@astrom].


## The five unstable processes {#sec:procs}

The method is tested on five open-loop unstable processes of increasing difficulty ([@tbl:proc]). Each is named by its control-theory class. CS1 and CS3 are the reference work's own case studies, so results can be compared directly with the reference agent. CS2 adds only a time delay to CS1, so any change in difficulty is caused by the delay alone. CS4 and CS5 test whether the method carries over to nonlinear mechanical systems with two coupled motions and a single actuator.

| Case | Process class | Model | Sample time | What makes it hard |
|---|---|---|---|---|
| CS1 | First-order unstable process (FOUP) | G(s) = 1/(s − 1) | 0.1 s | one unstable pole |
| CS2 | First-order unstable process with time delay (FOUPTD) | G(s) = e^−0.4s^/(s − 1) | 0.1 s | unstable pole plus 0.4 s delay: a narrow band of working gains |
| CS3 | First-order unstable lead–lag process | G(s) = (0.77248 s − 0.1727)/(3.1 s − 1) | 1 time unit | small gain, slow pole, coarse sampling; actuator saturates |
| CS4 | Nonlinear second-order unstable SIMO process, translational coupling | Lagrange model [@barto] | 0.02 s | nonlinear, input limited to ±10 N, unstable pole 3.97 rad/s |
| CS5 | Nonlinear second-order unstable SIMO process, rotary coupling | Furuta model [@lee_chang] | 0.01 s | nonlinear with centrifugal coupling, input limited to ±0.05 N·m, unstable pole 16.2 rad/s |

: The five unstable processes used in this project {#tbl:proc}

### CS1: first-order unstable process {#sec:cs1}

The controller is digital and holds its output constant over each sample (a zero-order hold, ZOH). For a first-order process the exact solution over one sample of length T follows from [@eq:first] [@franklin]:

$$y[k+1] = A\,y[k] + B\,u[k], \qquad A = e^{aT}, \quad B = \frac{K\,(e^{aT} - 1)}{a}$$ {#eq:zoh}

For CS1 (a = 1, K = 1, T = 0.1 s): **A = 1.10517 and B = 0.10517**, so any output that is not corrected grows by about 10.5 % every sample. [@eq:zoh] has zero integration error and is exactly what the reference code computes, so both simulations agree number for number.

### CS2: first-order unstable process with time delay {#sec:cs2}

CS2 is CS1 with the input delayed by θ = 0.4 s, exactly 4 samples. **Why the gain window is narrow.** With proportional control the loop transfer function is L(s) = Kp·e^−0.4s^/(s − 1). The lower limit, Kp > 1, comes from the unstable pole. The upper limit is reached when the phase of L(jω) is −180° while its magnitude is 1 [@ogata]:

$$0.4\,\omega = \arctan\omega \;\Rightarrow\; \omega \approx 3.16\ \text{rad/s}, \qquad K_{p,\max} = \sqrt{\omega^2 + 1} \approx 3.3$$ {#eq:kpmax}

So a proportional controller only works for **1 < Kp < 3.3**, whereas CS1 tolerates Kp up to about 20. This single number explains most of what happened on CS2 during the agent's development ([@sec:step3]).

### CS3: first-order unstable lead–lag process {#sec:cs3}

The reference work's CS3 splits into a direct term D = 0.2492 and a first-order part 0.02467/(s − 0.3226). As in the reference code, the direct term D is not added, so that our results compare like for like with the reference agent; replaying its recorded gains reproduces its output to within 1.3 × 10⁻¹⁵. CS3 is hard because the process gain is small (the ±100 limit is reached) and the sampling is coarse (the output grows by 38 % per sample).

### CS4: nonlinear second-order unstable SIMO process with translational coupling {#sec:cs4}

In CS4 a single force input F moves a carriage along a straight track, and a rigid link hinged on the carriage must be held at the wanted angle φ from vertical. One input drives two coupled motions (carriage position x and link angle φ), so the process is SIMO. The parameters (carriage 1.0 kg, link 0.1 kg, half-length 0.5 m, force limit ±10 N, sample time 0.02 s) are those of a classic learning-control benchmark [@barto]. The nonlinear equations of motion are advanced by one fourth-order Runge–Kutta (RK4) step [@butcher] per sample. Linearising around upright gives poles at ±p with

$$p = \sqrt{\frac{g}{l\left(\tfrac{4}{3} - \frac{m}{M+m}\right)}} = 3.97\ \text{rad/s}$$ {#eq:linpend}

so a small tilt grows by a factor e every 0.25 s. One PID acts on the angle in degrees, with the same PID code as CS1–CS3. The step test asks for a 5° lean, held for 4 s.

### CS5: nonlinear second-order unstable SIMO process with rotary coupling {#sec:cs5}

In CS5 a motor turns a horizontal arm in a horizontal plane, and a link hinged at the arm's tip must be held at the wanted angle α from vertical. Again one input (the motor torque τ) drives two coupled motions (arm angle θ and link angle α), so it is a SIMO process, but now the coupling is rotary: the link also feels the centrifugal effect of the spinning arm. This class of process was introduced by Furuta *et al.* [@furuta]; we use the model and the parameters of a commercial laboratory rig given by Lee and Chang [@lee_chang] (arm 0.095 kg / 0.085 m, link 0.024 kg / 0.129 m), with a torque limit of ±0.05 N·m and a sample time of 0.01 s chosen by us. Linearising around upright gives unstable poles at ±16.2 rad/s, so a small tilt grows by a factor e every 0.062 s, four times faster than CS4. The model is integrated with RK4 and controlled by the same PID on the link angle. The step test asks for a 3° lean held for 1 s.

## Design of the RL-tuned PID

### Control loop

In the control loop ([@fig:loop]) the PID computes the control input u from the error with [@eq:pid]. Every two samples the RL agent looks at the setpoint and the last two outputs and picks three "sliders" (four on CS4 and CS5, where it also sets b), which become the gains; the PID uses those gains until the agent chooses again. The agent therefore never acts on the process directly: it only re-tunes a PID, so the loop keeps the structure that plant engineers know.

![Control loop with the RL agent re-tuning the PID every two samples](figures/loop_diagram.png){#fig:loop width=72%}

### From sliders to gains: the anchor mapping

In the reference work each slider a ∈ [−1, +1] is stretched linearly over a fixed range, for example Kp from 0 to 20. Our final method instead defines the gains *around a good starting PID* of each process, the **anchor** (Kp₀, τi₀, τd₀), found offline before training by simulating a grid of gain combinations on the step test:

$$K_p = K_{p0}\cdot 2^{a_1}, \qquad \tau_i = \tau_{i0}\cdot 3^{a_2}, \qquad \tau_d = \max(0,\; \tau_{d0} + a_3\cdot\text{span}), \qquad b = \frac{a_4 + 1}{2}$$ {#eq:anchor}

With all sliders at 0 the agent *is* the anchor PID, so training only has to learn *improvements*. Kp and τi use multiplicative factors because they act on a ratio scale, so the same mapping works from CS2 (Kp ≈ 2) to CS3 (Kp ≈ 40). On CS4 and CS5 the fourth slider sets the setpoint weight b, and the anchor also includes a starting value of b.

### Reward

The reward per sample combines the squared error, a penalty on overshoot and a bonus while the output is inside the 2 % band of the last setpoint step:

$$r_k = -\min\!\left(10\,e_k^2 + 100\,\text{ov}_k^2,\; 5000\right) + \text{bonus}_k$$ {#eq:reward}

where ov~k~ is how far the output is past the setpoint in the direction of the last setpoint change. If the output runs away, the episode stops and the agent receives the worst possible penalty (−5000) for every remaining sample, so that crashing is always the worst outcome. The reasons for each term are given in [@sec:dev].

## Training loop and PPO settings

The agent is trained with PPO [@schulman] from Stable-Baselines3 [@raffin]. The simulated environment (process, PID and reward) produces observations and rewards, which are normalised and passed to the agent; its actor selects the gains and its critic estimates the future reward. After every 2,048 agent steps the network is updated in 10 passes. The network is small: about 4,600 numbers. Each training episode holds three random setpoints for 200 samples each (CS5: 100), and on CS4 and CS5 every episode uses a randomly changed process. 

The main settings are: two hidden layers of 64 tanh units (separate policy and value networks), learning rate 3 × 10⁻⁴, discount 0.99, 2,048 steps per update with batch size 64 and 10 epochs, running-mean input and reward scaling, 1,000,000 training steps and a starting exploration noise of standard deviation 0.2. The Stable-Baselines3 defaults were kept, as in the reference code, so that the effect of each of our changes can be attributed to that change. Because RL training is random, results on CS1–CS4 are averages over all five trained seeds, never the best seed. CS5 was added late in the project and was trained with one seed; its result is therefore reported as a single agent.

## Performance metrics

Every controller is scored on the same step test: a short warm-up at setpoint 0, then a setpoint step held to the end of the test (CS1–CS3: 0 → 1 for 20 s or 200 time units; CS4: 0 → 5° for 4 s; CS5: 0 → 3° for 1 s). The four metrics of [@tbl:metrics] are standard measures of the step response [@ogata]; lower is better for all four.

| Metric | Definition |
|---|---|
| **Overshoot (OS)** | (peak − setpoint) / step size × 100 % |
| **Settling time (t~s~)** | time after the step until the output stays within ±2 % of the step size |
| **ISE** | Σ e²·Δt from the step onwards: punishes large errors heavily |
| **IAE** | Σ \|e\|·Δt from the step onwards: the area between output and setpoint |

: The four performance measures {#tbl:metrics}

For disturbance rejection, a constant load is added to the process input once the output has settled, and the peak deviation and the IAE after the load are measured ([@sec:edgepc]).

## Baselines and targets {#sec:baselines}

The RL-tuned PID was compared with two baselines:

1. **Classical PID control.** On the first-order processes CS1–CS3 these are the published tuning rules for unstable processes of Kaya [@kaya] (PI and PID, each optimal for ISTE or IST²E), and a classical PI controller (Kp = 3, τi = 1.25 s) on CS1. For each metric the best value of any rule is used, so the RL-tuned PID is compared with the best that classical tuning offers. No published rule exists for the nonlinear SIMO processes CS4 and CS5, so there the classical PID is a conventional one-degree-of-freedom PID (b = 1) with constant gains, tuned offline on the step test (Kp / τi / τd: 8.0 N/° / 0.1 s / 0.08 s on CS4 and ⟦CS5PID⟧ on CS5).
2. **The reference agent** [@shuprajhaa], scored from the reference work's own result files (CS1 and CS3).

**Targets fixed before training.** To avoid choosing targets after seeing the results, the pass/fail targets for CS1–CS3 were written down before the final training rounds. For each process the agents must beat: **A.** every published tuning rule [@kaya] on all four metrics (the best value of any rule, per metric); **B.** the reference agent on all four metrics (CS1, CS3). We also limited ourselves in advance to at most three training rounds, so that the method could not slowly be tuned to the test.

## Edge deployment versus normal computer deployment {#sec:edgeconcept}

A trained agent can run in two places ([@fig:edgepc]):

- **On a normal computer.** The process sends its measurement to the normal computer over a link (here a USB serial link), the normal computer computes the gains and the PID output, and sends the control input back. The link's transfer time, the normal computer's computation time and the operating system's timing jitter all add up to a *loop latency* between measuring y and applying u.
- **At the edge.** The agent and the PID run on a microcontroller placed next to the process, which reads the sensor and drives the actuator directly. The loop latency is then only the microcontroller's own computation time, and its timing is fixed by a hardware timer.

The normal computer is a much faster computer, so it computes one decision faster; the question is what the *whole loop* gains or loses. [@sec:edgepc] measures the computation time on both, measures the normal computer's timing jitter, and simulates every process with the resulting loop latencies to compare setpoint tracking and disturbance rejection.

![The two ways of running the trained controller: on a normal computer that talks to the process over a USB link (top), and at the edge on the STM32 next to the process (bottom)](figures/edge_vs_pc_arch.png){#fig:edgepc width=82%}

## Contributions: modifications to the reference m-PPO {#sec:contrib}

The reference work [@shuprajhaa] proposed a *modified PPO* (m-PPO) for tuning a PID on unstable processes. It adds four things to standard PPO: action repeat, a modified reward, an early-stopping rule and input normalisation. We kept that framework and changed the parts that limited the result. [@tbl:contrib] compares the two designs. Only the ideas are compared here; the processes, training length and number of seeds are described elsewhere.

| Element | Reference m-PPO [@shuprajhaa] | Our m-PPO (this project) |
|---|---|---|
| Inputs to the agent | setpoint, y(t), y(t − 1) | same three inputs |
| Outputs of the agent | 3: Kp, τi, τd | 3 on CS1–CS3; 4 on the SIMO processes CS4–CS5, adding the setpoint weight b (2-DOF PID) |
| From output to gains | each output stretched linearly over a fixed range (for example Kp from 0 to 20) | anchor mapping around a starting PID ([@eq:anchor]): output 0 gives exactly that PID |
| Error term of the reward | small scaled squared error, clipped (code: −min(0.01·e², 5)) | larger scaled squared error plus an overshoot term (−min(10·e² + 100·ov², 5000)) |
| Bonus in the reward | constant c while \|e\| < 0.01 | same bonus, plus +1 per sample inside the 2 % settling band |
| Early stopping (run-away) | episode stopped, one negative reward (code: −20) | episode stopped, worst penalty (−5000) for every remaining sample |
| Starting exploration | PPO default (standard deviation 1) | small (standard deviation 0.2), so the agent tries controllers close to its start |
| Which trained agent is kept | the agent at the end of a fixed number of training steps | the checkpoint with the best score on separate validation tests, checked every 50,000 steps |
| Process during training | the nominal process only | on CS4–CS5, a randomly changed process in every episode (domain randomisation [@tobin]) |
| Network (actor and critic) | 3 hidden layers of 64 tanh units in the paper (the reference code uses 2) | 2 hidden layers of 64 tanh units, small enough for the STM32 (0.49 ms per decision) |
| Action repeat, input normalisation | used | kept unchanged (new gains every 2 samples; running mean and variance) |

: The reference m-PPO and our modified version {#tbl:contrib}

In plain words, the main changes do the following:

1. **Anchor mapping.** The agent's outputs mean "how far to move from a good starting PID", so even an untrained agent is a working controller and no gain range has to be chosen by hand.
2. **Stronger error term, overshoot term and settling-band bonus.** The agent can now tell good tracking from bad, is pushed away from overshoot (the reference agent's weakest metric) and is rewarded for settling quickly.
3. **Worst-case penalty for running away.** A crash is always the worst outcome, so the agent never learns to crash on purpose to avoid a long tracking penalty.
4. **Small starting exploration and validation checkpoint.** The agent tries small changes around its starting PID, and the agent kept is the one that scores best on tests separate from the final step test.
5. **Setpoint weight b and training on changed processes (SIMO processes).** b softens the P term's reaction to a setpoint jump, and changing the masses and lengths in every episode makes the agent work across a range of processes.
