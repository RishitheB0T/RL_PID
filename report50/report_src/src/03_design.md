# Methodology {#sec:method}

## Overall methodology

The work followed six steps, shown from top to bottom in [@fig:method]. First, each unstable process and its PID loop are modelled in simulation. Next, the RL agent is designed: what it observes, how its outputs become PID gains, and how its reward is computed. The agent is then trained with PPO on random setpoints, and the trained agent is evaluated with step tests, disturbances, noise and changed processes, always against the classical PID of the same process. The trained network is then converted to C code and deployed on the STM32F407 microcontroller, where it is checked against the simulation. Finally, the edge-deployed controller is compared with the same controller running on a normal computer.

![Overall methodology of the project](figures/methodology_v.png){#fig:method width=52%}

## The PID controller

A PID controller looks at the error *e = r − y* (setpoint minus output) and pushes the process in proportion to three things [@astrom]: how big the error is now (P), how much error has built up over time (I, which removes a permanent error but can cause overshoot), and how fast the output is changing (D, which damps the response). In the discrete form used throughout this project, with sample time Δt:

$$u_k = K_p\,(b\,r_k - y_k) + K_i \sum_{j \le k} e_j\,\Delta t \;-\; K_d\,\frac{y_k - y_{k-1}}{\Delta t}$$ {#eq:pid}

where *b* is the *setpoint weight* (b = 1 is an ordinary PID; b < 1 gives a two-degree-of-freedom PID [@astrom]). The gains are expressed through an integral time τi and a derivative time τd, with the same formulas as in [@shuprajhaa]:

$$K_i = \frac{K_p}{\tau_i + 0.01}, \qquad K_d = K_p\,\tau_d$$ {#eq:gains}

The small 0.01 only prevents a division by zero when τi = 0. Every process uses the same PID class; its implementation choices follow standard practice [@astrom]:

- Positional form: u is computed in full every sample. This is simple, and the gains can change at any sample without upsetting the controller's memory.
- Derivative on the measurement. This avoids the "derivative kick", a one-sample spike in u when the setpoint jumps.
- Anti-windup: the integral is clamped to the actuator range. Otherwise the integral grows while the actuator is saturated and causes a large overshoot.
- Output limit: ±100 on CS1–CS3, ±10 N on CS4 and ±0.05 N·m on CS5. A real actuator has limits, and [@shuprajhaa] also uses ±100.
- Setpoint weight b, with P = Kp·(b·r − y). A smaller b softens the first reaction to a setpoint step without changing disturbance rejection.
- Works on arrays of gains. Tens of thousands of PIDs can be simulated side by side, so a 68,921-point grid search takes seconds.

## Design of the RL-tuned PID {#sec:design}

This section describes the RL-tuned PID part by part: the control loop, what the agent observes, how its outputs become PID gains, the reward, the actor–critic network, the PPO training and the choice of the final agent.

### Control loop

In the control loop ([@fig:loop]) the PID computes the control input u from the error with [@eq:pid], every sample. Every two samples the RL agent looks at the setpoint and the last two outputs and picks three numbers, called sliders, each between −1 and +1 (four on CS4 and CS5, where it also sets b). The sliders become the PID gains, and the PID uses those gains until the agent chooses again. Holding each choice for two samples is called action repeat [@shuprajhaa]: it gives each choice time to show its effect and halves the work of the network.

The agent never acts on the process directly. It only re-tunes a PID, so the loop keeps the structure that plant engineers know, and if the agent were switched off, the PID would simply keep its last gains.

![Control loop with the RL agent re-tuning the PID every two samples](figures/loop_diagram.png){#fig:loop width=86%}

### Observation and input normalisation

The observation is what the agent sees at each decision: the setpoint r, the output now y(t) and the output one sample ago y(t − 1), as in [@shuprajhaa]. The difference between the two outputs tells the agent how fast the output is moving, and the difference between the setpoint and the output tells it how far it still has to go.

These three numbers have very different sizes on different processes (a few units on CS1, a few degrees on CS4 and CS5). A neural network learns best when its inputs are around 0 with a spread of about 1, so every input is normalised: its running mean is subtracted and the result is divided by its running standard deviation, both learned from the data seen during training (the VecNormalize wrapper of Stable-Baselines3 [@raffin]). After training the mean and variance are frozen and saved with the network, and the deployed controller applies exactly the same scaling. The reward is scaled in the same way during training only, which keeps the size of the network's updates steady.

### Action and the anchor mapping

The action is the set of sliders a₁ … a₄, each between −1 and +1. In [@shuprajhaa] each slider is stretched linearly over a fixed range, for example Kp from 0 to 20. With that design an untrained agent picks random gains from a wide range, and most of them are poor or unstable. Our method instead defines the gains around a good starting PID of each process, the anchor (Kp₀, τi₀, τd₀, and b₀ on CS4 and CS5):

$$K_p = K_{p0}\cdot 2^{a_1}, \qquad \tau_i = \tau_{i0}\cdot 3^{a_2}, \qquad \tau_d = \max(0,\; \tau_{d0} + a_3\cdot\text{span}), \qquad b = \frac{a_4 + 1}{2}$$ {#eq:anchor}

With all sliders at 0 the agent is exactly the anchor PID, so training only has to learn improvements. The proportional gain can move between half and twice its starting value, and the integral time between a third and three times its starting value. Kp and τi use multiplicative factors because they act on a ratio scale, so the same mapping works from CS2 (Kp ≈ 2) to CS3 (Kp ≈ 40). The derivative time moves by up to ± span, a fixed width for each process, and is never negative.

The anchor itself is found offline, before training. The step test of [@sec:metrics] is simulated for every combination on a grid of gains (68,921 combinations, which takes seconds because the PID code works on arrays of gains), and the combination with the best score becomes the anchor. Nothing about the anchor is chosen by hand, so the same procedure serves every process.

### Reward function

The reward tells the agent how good each sample was. It combines the squared error, a penalty on overshoot and a bonus while the output is close to the setpoint:

$$r_k = -\min\!\left(10\,e_k^2 + 100\,\text{ov}_k^2,\; 5000\right) + \text{bonus}_k$$ {#eq:reward}

Here e~k~ is the error and ov~k~ is how far the output is past the setpoint in the direction of the last setpoint change (zero if it has not passed it). The first term makes large errors expensive, and the second makes overshoot especially expensive. The cap of 5000 keeps a single bad sample from swamping everything else the agent has learned. The bonus has two parts: about 2 − |e~k~| while the error is within 0.01, as in [@shuprajhaa], and +1 for every sample inside the 2 % band around the setpoint, which rewards settling quickly and staying settled.

If the output runs away (for example |y| > 100 on CS1 and CS2, or a link angle beyond 45° on CS4), the episode stops and the agent receives the worst possible penalty, −5000, for every remaining sample. A crash is then always the worst possible outcome, so the agent can never learn that ending an episode early is cheaper than controlling badly.

### Actor–critic neural network

The agent consists of two separate neural networks ([@fig:ac]). Both take the three normalised inputs and pass them through two hidden layers of 64 units each. Each unit adds up its weighted inputs plus a bias and passes the sum through the tanh function, which squeezes it into the range −1 to +1 and lets the network represent curved relationships.

- The actor (policy network) is the controller. Its output layer gives one number per slider (3, or 4 on CS4 and CS5): the mean of the action. During training a random noise with a learned standard deviation is added to this mean so that the agent tries new gains; after training only the mean is used, so the deployed controller is fully deterministic. The actor has 3 × 64 + 64 × 64 + 64 × 3 weights plus biases, about 4,600 numbers.
- The critic (value network) has the same hidden layers but a single output, V(s): its estimate of the total future reward from the current situation. It is used only during training, to judge whether an action turned out better or worse than expected. It is not deployed.

Separate networks were used, as is the default in Stable-Baselines3 for PPO, so that learning the value estimate cannot disturb the controller. Two layers of 64 units was kept on purpose: it is enough for this task and small enough for a microcontroller ([@sec:edge]).

![Actor–critic structure of the agent. The actor maps the normalised observation to the sliders, which the anchor mapping turns into PID gains; the critic estimates the value V(s) and is used only during training](figures/actor_critic.png){#fig:ac width=96%}

### The PPO algorithm {#sec:ppoalgo}

PPO [@schulman] belongs to the family of policy-gradient methods: it changes the actor's network weights θ directly, in the direction that makes good actions more likely. The actor is a policy π~θ~(a | s), which for a state s gives a Gaussian distribution over the actions a (here the sliders of the PID gains); the critic V~φ~(s), with weights φ, estimates the total discounted reward that can still be collected from state s.

After a batch of experience has been collected, PPO first measures, for every stored step t, how much better the chosen action turned out than the critic expected. The one-step surprise is the temporal-difference error, and the advantage Â~t~ adds these surprises over the following steps with a decaying weight (generalised advantage estimation [@gae]):

$$\delta_t = r_t + \gamma\,V_\phi(s_{t+1}) - V_\phi(s_t), \qquad \hat{A}_t = \sum_{l=0}^{\infty} (\gamma\lambda)^l\,\delta_{t+l}$$ {#eq:gae}

Here γ = 0.99 is the discount factor and λ = 0.95 controls how far ahead the advantage looks. A positive Â~t~ means the action was better than expected.

The actor is then updated. The ratio between the probability of the stored action under the new policy and under the policy that collected the data measures how far the update has moved:

$$\rho_t(\theta) = \frac{\pi_\theta(a_t \mid s_t)}{\pi_{\theta_\text{old}}(a_t \mid s_t)}$$ {#eq:ratio}

A plain policy-gradient method would maximise ρ~t~ Â~t~, which can move the policy so far in one update that the agent forgets what it has learned. PPO instead maximises the clipped objective

$$L^{\text{CLIP}}(\theta) = \hat{\mathbb{E}}_t\!\left[\min\!\left(\rho_t(\theta)\,\hat{A}_t,\; \operatorname{clip}\!\left(\rho_t(\theta),\,1-\epsilon,\,1+\epsilon\right)\hat{A}_t\right)\right]$$ {#eq:clip}

with ε = 0.2. Once the probability of an action has grown (or shrunk) by more than 20 %, the clipped term stops rewarding further change, so each update stays close to the old policy. This is the idea of trust region methods [@trpo] in a form that needs only ordinary gradient steps. The critic is trained at the same time to predict the observed returns, and the two are combined in one loss that is minimised with the Adam optimiser:

$$L(\theta,\phi) = -L^{\text{CLIP}}(\theta) + c_1\,\hat{\mathbb{E}}_t\!\left[\left(V_\phi(s_t) - \hat{R}_t\right)^2\right] - c_2\,\hat{\mathbb{E}}_t\!\left[\mathcal{H}\!\left(\pi_\theta(\cdot \mid s_t)\right)\right]$$ {#eq:ppoloss}

where R̂~t~ = Â~t~ + V~φ~(s~t~) is the return target, c~1~ = 0.5 weights the critic error, and the entropy term 𝓗 with c~2~ = 0 (no extra exploration bonus, the Stable-Baselines3 default) is kept only for completeness. One PPO iteration, as used in this project, is:

1. Run the current actor in the simulated loop for 2,048 agent steps and store every state, action, reward and the critic's value.
2. Compute the advantages Â~t~ with [@eq:gae] and the return targets R̂~t~.
3. Repeat 10 times: shuffle the stored steps, split them into mini-batches of 64, and for each mini-batch take one gradient step on [@eq:ppoloss] (gradients clipped to a norm of 0.5).
4. Discard the stored data, set θ~old~ = θ, and start the next iteration, until 1,000,000 steps have been used.

### PPO training

The agent is trained with PPO [@schulman] from Stable-Baselines3 [@raffin] ([@fig:train]). One training episode is a warm-up at setpoint 0 followed by three random setpoints, each held for 200 samples (100 on CS5). Each iteration follows the algorithm of [@sec:ppoalgo]. The settings are given in [@tbl:env] and [@tbl:ppo].

![Training loop of the agent](figures/training_loop.png){#fig:train width=80%}

| Element | Setting |
|---|---|
| Observation | setpoint, output now, output one sample ago (as in [@shuprajhaa]) |
| Action | 3 sliders in [−1, +1] mapped to Kp, τi, τd; a 4th slider for b on CS4 and CS5; new gains every 2 samples |
| Training episode | warm-up at setpoint 0, then 3 random setpoints, each held for 200 samples (CS5: 100) |
| Random setpoints | CS1–CS3: 0 to 2; CS4: −10° to +10°; CS5: −3.5° to +3.5° |
| Random processes (CS4, CS5) | every episode uses a process with randomly changed masses and lengths (domain randomisation [@tobin]) |
| Run-away | \|y\| > 100 (CS3: 50); CS4: angle beyond 45°; CS5: angle beyond 30° |

: Training environment settings {#tbl:env}

| Setting | Value |
|---|---|
| Library | Stable-Baselines3 [@raffin] with PyTorch [@pytorch], CPU |
| Network | actor and critic separate, each 2 hidden layers of 64 tanh units |
| Learning rate / discount γ | 3 × 10⁻⁴ / 0.99 |
| Steps per update / batch size / epochs | 2048 / 64 / 10 |
| Input and reward scaling | VecNormalize (running mean and variance) |
| Training length | 1,000,000 steps |
| Starting exploration noise | standard deviation 0.2 (log-std −1.6) |
| Seeds | 5 per process for CS1–CS4; 1 for CS5 |

: PPO settings {#tbl:ppo}

The Stable-Baselines3 defaults were kept for everything not listed, so that the effect of each of our changes can be attributed to that change. The starting exploration noise is the exception: the default standard deviation of 1 is as wide as the whole slider range, so the agent's first tries would be very different controllers, mostly worse than the anchor. A standard deviation of 0.2 makes it try small changes around its good starting PID.

### Validation and choice of the final agent

RL training does not improve steadily: an agent can get better for a while and then worse again. Every 50,000 training steps the current agent is therefore scored on three validation step tests that are different from the final test (on CS1: 0 → 0.5, 0 → 1.5 and 0.8 → 1.6). The score is the agent's error divided by the anchor PID's error on the same tests, so a score below 1 means better than the starting PID. The checkpoint with the lowest score is kept as the trained agent. Because the final step test is never used to choose the agent, the final results are a fair test of a controller that has not seen them.

Because RL training is random, five agents (seeds 0–4) were trained for each of CS1–CS4, and their average is reported in addition to the deployed agent. The deployed agent of each process is the seed with the best validation score. CS5 was trained with one seed.

## Performance metrics {#sec:metrics}

Every controller is scored on the same step test: a short warm-up at setpoint 0, then a setpoint step held to the end of the test (CS1 and CS2: 0 → 1 for 20 s; CS3: 0 → 1 for 200 time units; CS4: 0 → 5° for 4 s; CS5: 0 → 3° for 1 s). The four metrics of [@tbl:metrics] are standard measures of the step response [@ogata]; lower is better for all four.

| Metric | Definition |
|---|---|
| Overshoot (OS) | (peak − setpoint) / step size × 100 % |
| Settling time (t~s~) | time after the step until the output stays within ±2 % of the step size |
| ISE | Σ e²·Δt from the step onwards: punishes large errors heavily |
| IAE | Σ \|e\|·Δt from the step onwards: the area between output and setpoint |

: The four performance measures {#tbl:metrics}

For disturbance rejection the output is first held at its setpoint (CS1–CS3: 1; CS4 and CS5: upright), and then a constant disturbance is added to the process input: 20 % of the steady-state control input on CS1–CS3, and 10 % of the actuator limit on CS4 (1 N) and CS5 (0.005 N·m). The peak deviation from the setpoint and the IAE after the disturbance are measured.

## Edge deployment of the RL agent {#sec:edge}

This section explains how the trained agent was moved from Python onto the microcontroller. The chosen edge device is the STM32F407G-DISC1 board [@um1472] ([@tbl:hw]). It is low-cost, has a hardware floating-point unit, has enough flash memory for several networks, and its on-board ST-LINK means that no extra programmer is needed.

| Item | Value |
|---|---|
| Board | STM32F407G-DISC1 (STM32F4 Discovery) [@um1472] |
| Processor | ARM Cortex-M4F with single-precision floating-point unit, 168 MHz [@rm0090] |
| Memory | 1 MB flash, 192 KB RAM |
| Connection to the normal computer | on-board ST-LINK (USB), for flashing and debugging |
| Toolchain | arm-none-eabi-gcc 13.3, STM32CubeF4 1.28.3, plain build script |

: Target hardware and toolchain {#tbl:hw}

### From the trained agent to C code

[@fig:edgeflow] shows the deployment pipeline. Only the actor and the saved input scaling are needed on the chip; the critic is left behind. An export script reads the trained agent and writes one C header per process containing the actor's weights and biases, the frozen input mean and variance, the anchor gains and span, the process model and, for checking, the step-test results of the Python agent.

![Deployment pipeline from the trained Python agent to the STM32F407 firmware](figures/edge_flow.png){#fig:edgeflow width=100%}

The controller code is plain C with no dependence on the hardware, so the same file can be compiled and tested on a normal computer before it goes on the chip. Every sample it:

1. scales the three inputs with the saved mean and variance;
2. every second sample, runs the actor 3 → 64 → 64 → 3 (or 4) with tanh and takes its output as the sliders;
3. maps the sliders to the gains with [@eq:anchor];
4. computes the PID output with [@eq:pid];
5. applies the output to the process (here a simulated process on the same chip).

The network runs in single precision, as it was trained, on the chip's floating-point unit; the process and PID run in double precision, as in Python.

### Running on the chip and reading the results

On this board the ST-LINK's virtual serial port is not wired to the STM32's USART pins [@um1472], so a plain serial link would need a separate USB-to-serial adapter. Instead, the firmware writes its step-test results, its timing and a log of the live loop into a block of RAM, and the normal computer reads that block over the ST-LINK debug link (Serial Wire Debug, SWD) while the program keeps running. The decision time of the network is measured on the chip with the processor's cycle counter.

The final firmware holds the agents of CS1–CS4 together. Each process has a record of about 1 KB holding its state, PID memory, gains and live metrics, so switching between processes is instant. The processes are simulated on the chip with the same equations as in Python, paced by the 1 ms SysTick hardware timer at each process's own sample time, so the whole loop (sense → decide → act) runs on the microcontroller with no normal computer timing inside it. Commands such as a new setpoint, a disturbance or a switch to the classical PID are passed through a small mailbox in RAM. At start-up the chip runs the step test of every agent and stores the results. The results of the deployment are given in [@sec:edgeres].

## Edge versus normal computer-based deployment {#sec:edgeconcept}

A trained agent can run in two places ([@fig:edgepc]):

- On a normal computer. The process sends its measurement to the normal computer over a link (here a USB serial link), the normal computer computes the gains and the PID output, and sends the control input back. The link's transfer time, the computation time and the operating system's timing jitter all add up to a loop latency between measuring y and applying u.
- At the edge. The agent and the PID run on a microcontroller placed next to the process, which reads the sensor and drives the actuator directly. The loop latency is then only the microcontroller's own computation time, and its timing is fixed by a hardware timer.

![The two ways of running the trained controller: on a normal computer that talks to the process over a USB link (top), and at the edge on the STM32 next to the process (bottom)](figures/edge_vs_pc_arch.png){#fig:edgepc width=95%}

A normal computer is much faster and computes one decision faster; the question is what the whole loop gains or loses. For the comparison, the same trained agents were run the usual way on a normal computer, in Python with Stable-Baselines3 and PyTorch on one thread, and three quantities were obtained:

1. Computation time (measured). Each agent's full decision (input scaling, network, gain mapping) was timed 3,000 times after 100 warm-up calls on an x86-64 machine running Linux. The median, the 99th percentile and the maximum are reported.
2. Timing jitter (measured). A Python loop that should wake up every 10 ms was run for 3,000 periods and the lateness of each wake-up was recorded. This is the extra delay a general-purpose operating system adds to a periodic control task.
3. Link delay (assumed). For a USB serial link two values are used: 16 ms, the default latency timer of common USB-to-serial converter chips [@ftdi], as the typical case, and 2 ms, one 1 ms USB full-speed frame in each direction [@usb2], as the best case.

The loop latency of the computer-based RL-PID is the sum of the link delay, the computation time and the measured jitter (a new jitter sample for every control sample). The loop latency of the proposed edge-deployed RL-PID is the slowest measured decision time on the chip, 0.584 ms. The classical PID needs no network and is simulated with the same small edge latency. Each process is then simulated with these latencies: the control input computed at sample k reaches the process after the latency, and over each sample the process receives the time-average of the inputs that were active during that sample. With zero latency this simulation reproduces the normal step tests exactly, which was checked for every process. In Chapter 4, "computer-based RL-PID" means the typical 16 ms link; the 2 ms best case is quoted in the text where it matters.

## Contributions: modifications to the m-PPO method {#sec:contrib}

The m-PPO method of [@shuprajhaa] adds four things to standard PPO for tuning a PID on unstable processes: action repeat, a modified reward, an early-stopping rule for runs that go unstable, and input normalisation. We kept that framework, kept action repeat and input normalisation unchanged, and kept the same three inputs, but changed the parts that limited the result. The changes are described below in plain words.

The first change is the anchor mapping. In the original design each output of the agent is stretched linearly over a fixed gain range, so an untrained agent picks random gains, most of them poor or unstable, and the ranges must be chosen by hand for every process. In our design the agent's outputs mean how far to move away from a good starting PID found offline ([@eq:anchor]). An untrained agent is therefore already a working controller, training only has to learn improvements, and the same mapping works for every process without hand-chosen ranges.

The second change is in the error part of the reward. The original error term, −min(0.01·e², 5) in its code, is so small and so tightly clipped that a large error and a medium error look almost the same to the agent, and overshoot costs it almost nothing. We scaled the squared error up by a factor of 1,000, raised the cap to 5000 and added a separate overshoot term, 100·ov², so that the agent can tell good tracking from bad and is pushed hard to avoid overshoot.

The third change is a settling-band bonus. The original reward gives a constant bonus while the error is within 0.01. We kept it and added +1 for every sample inside the 2 % band of the setpoint, which encourages the output to settle quickly and stay settled and so shortens the settling time.

The fourth change is in early stopping. In the original method a run that goes unstable is stopped with one small negative reward (−20 in its code). With a larger error penalty, an agent can then learn that crashing early costs less than tracking badly for the rest of the episode; one of our early agents did exactly that. We charge the worst penalty, −5000, for every remaining sample, so crashing is always the worst possible outcome.

The fifth change is a small starting exploration. Standard PPO starts with an exploration noise of standard deviation 1, as wide as the whole output range. We start at 0.2, so that the agent tries controllers close to its good starting PID instead of very different and mostly worse ones.

The sixth change is how the final agent is chosen. The original method keeps the agent at the end of a fixed number of training steps. We score the agent every 50,000 steps on validation tests that are separate from the final test and keep the best checkpoint, which avoids using a worse, later agent and avoids tuning on the final test itself.

The seventh and eighth changes were made for the two nonlinear SIMO processes. On CS4 and CS5 most of the overshoot comes from the proportional term reacting fully to a setpoint jump, so the agent gets a fourth output for the setpoint weight b, turning the PID into a two-degree-of-freedom PID. In addition, the masses and lengths of the process are changed randomly in every training episode (domain randomisation [@tobin]), so that the agent works across a range of processes and not just the nominal one.

Finally, the network was kept small on purpose. The paper describes three hidden layers of 64 tanh units, while its code uses two; we used two hidden layers of 64 units for both actor and critic. The actor is then about 4,600 numbers, which fits easily in the STM32's memory and needs about 0.5 ms per decision on the chip.
