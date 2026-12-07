::: {custom-style="Cover36"}
B. TECH. PROJECT REPORT
:::

::: {custom-style="Cover20"}
On
:::

::: {custom-style="CoverTitle"}
Edge-Deployed Reinforcement Learning Based Tuning of PID Controller for Unstable Process
:::

::: {custom-style="Cover16"}
BY
:::

::: {custom-style="Cover14B"}
RISHIKESH KALLAPALLY (2315007)
:::

::: {custom-style="Cover14B"}
VIVEK SHANKAR (2315008)
:::

::: {custom-style="Cover14B"}
MANVENDRA KUSHWAHA (2315011)
:::

::: {custom-style="Cover14B"}
ISHITA SHEKHAWAT (2315012)
:::

::: {custom-style="CoverLogo"}
![](figures/nit_logo_fmt.png){width=1.6in}
:::

::: {custom-style="Cover16B"}
DEPARTMENT OF ELECTRONICS & INSTRUMENTATION ENGINEERING
:::

::: {custom-style="Cover18B"}
NATIONAL INSTITUTE OF TECHNOLOGY SILCHAR
:::

::: {custom-style="Cover16B"}
December 2026
:::

⟦PAGEBREAK⟧

::: {custom-style="CoverTitle2"}
Edge-Deployed Reinforcement Learning Based Tuning of PID Controller for Unstable Process
:::

::: {custom-style="Cover14B"}
A PROJECT REPORT
:::

::: {custom-style="Cover14I"}
Submitted in partial fulfillment of the
:::

::: {custom-style="Cover14I"}
requirements for the award of the degree
:::

::: {custom-style="Cover14BI"}
of
:::

::: {custom-style="Cover14B"}
BACHELOR OF TECHNOLOGY
:::

::: {custom-style="Cover14B"}
in
:::

::: {custom-style="Cover14B"}
ELECTRONICS & INSTRUMENTATION ENGINEERING
:::

::: {custom-style="Cover14I"}
Submitted by:
:::

::: {custom-style="Cover14B"}
Rishikesh Kallapally (2315007)
:::

::: {custom-style="Cover14B"}
Vivek Shankar (2315008)
:::

::: {custom-style="Cover14B"}
Manvendra Kushwaha (2315011)
:::

::: {custom-style="Cover14B"}
Ishita Shekhawat (2315012)
:::

::: {custom-style="Cover14I"}
Guided by:
:::

::: {custom-style="Cover14B"}
Dr. Shuprajhaa T.
:::

::: {custom-style="Cover14B"}
Assistant Professor
:::

::: {custom-style="CoverLogo"}
![](figures/nit_logo_fmt.png){width=1.79in}
:::

::: {custom-style="Cover16B"}
NATIONAL INSTITUTE OF TECHNOLOGY SILCHAR
:::

::: {custom-style="Cover16B"}
December 2026
:::

⟦SECTION:cover⟧

# Candidate's Declaration {.front}

We hereby declare that the work presented in this project report, entitled **"Edge-Deployed Reinforcement Learning Based Tuning of PID Controller for Unstable Process"**, submitted in partial fulfillment of the requirements for the award of the degree of Bachelor of Technology in Electronics & Instrumentation Engineering at the National Institute of Technology Silchar, is an authentic record of our own work carried out during the period from August 2026 to December 2026 under the guidance of Dr. Shuprajhaa T., Assistant Professor, Department of Electronics & Instrumentation Engineering, National Institute of Technology Silchar.

The matter presented in this report has not been submitted by us for the award of any other degree or diploma of this or any other institute. Wherever the work of others has been used, it has been duly acknowledged and cited in the text.

⟦SIGNATURES⟧

Date:

Place: Silchar

⟦PAGEBREAK⟧

# Supervisor's Certificate {.front}

This is to certify that the project report entitled **"Edge-Deployed Reinforcement Learning Based Tuning of PID Controller for Unstable Process"**, submitted by Rishikesh Kallapally (2315007), Vivek Shankar (2315008), Manvendra Kushwaha (2315011) and Ishita Shekhawat (2315012) in partial fulfillment of the requirements for the award of the degree of Bachelor of Technology in Electronics & Instrumentation Engineering, is a record of bona fide work carried out by them under my supervision and guidance. To the best of my knowledge, the matter embodied in this report has not been submitted for the award of any other degree or diploma.

⟦SUPERVISOR⟧

⟦PAGEBREAK⟧

# Acknowledgements {.front}

We express our sincere gratitude to our guide, **Dr. Shuprajhaa T.**, Assistant Professor, Department of Electronics & Instrumentation Engineering, National Institute of Technology Silchar, for suggesting this problem, for sharing the reference work on which this project is built, and for her constant guidance, encouragement and critical review at every stage of the work.

We thank the Head of the Department and all the faculty members of the Department of Electronics & Instrumentation Engineering for their support and for the facilities provided. We are also thankful to the laboratory staff of the department for their help during the hardware work.

We are grateful to the developers of the open-source tools on which this project depends, in particular Stable-Baselines3, PyTorch, gymnasium, NumPy, Matplotlib and the STM32 toolchain.

Finally, we thank our families and friends for their patience and encouragement throughout the project.

::: {custom-style="SignRight"}
Rishikesh Kallapally, Vivek Shankar, Manvendra Kushwaha, Ishita Shekhawat
:::

⟦PAGEBREAK⟧

# Abstract {.front}

Many industrial processes are *open-loop unstable*: left alone, their output runs away. A PID controller can stabilise such a process, but only when its three gains are chosen well, and gains that are good at one operating point can be poor at another. The reference work of our guide (Shuprajhaa *et al.*, Applied Soft Computing, 2022) showed that a reinforcement learning (RL) agent trained with Proximal Policy Optimization (PPO) can re-tune the PID gains online while the loop runs.

In this project we reproduced the reference agent and improved it step by step. The final method anchors the agent's gains on a good starting PID found offline, explores close to it and selects its checkpoint on validation tests that are separate from the final test. It was applied to five open-loop unstable processes of increasing difficulty: a first-order unstable process (FOUP), a first-order unstable process with time delay (FOUPTD), a first-order unstable lead–lag process, a nonlinear second-order unstable single-input multi-output (SIMO) process with translational coupling, and a nonlinear second-order unstable SIMO process with rotary coupling.

Against classical PID control the RL-tuned PID gives lower error on every process. Averaged over five trained agents, it beats every published tuning rule for unstable processes on all four step-test metrics (overshoot, settling time, ISE and IAE) on the three first-order processes; on the lead–lag process its ISE is 1.174 against 3.210 for the best classical rule and 11.266 for the reference agent. On the two second-order SIMO processes it reduces the overshoot of the classical PID from 15.9 % to 3.1 % and from 28.1 % to 7.1 %.

The trained controllers were converted to C and deployed on an STM32F407 microcontroller (ARM Cortex-M4F, 168 MHz), where all four agents run together, reproduce the Python results exactly and need about 0.56 ms per decision. A comparison of the edge-deployed controller with the same controller running on a normal computer shows that, although a normal computer computes one decision faster, the edge controller removes the communication delay and timing jitter from the loop. For the fast second-order processes this keeps the overshoot and the disturbance response at their nominal values, whereas a normal computer-based loop with a typical USB link loses tracking quality or becomes unstable.

**Keywords:** PID controller, open-loop unstable process, reinforcement learning, proximal policy optimization, time delay, SIMO process, edge deployment, STM32, embedded control.

⟦PAGEBREAK⟧

# Table of Contents {.front}

⟦TOC⟧

⟦PAGEBREAK⟧

# List of Figures {.front}

⟦LOF⟧

⟦PAGEBREAK⟧

# List of Tables {.front}

⟦LOT⟧

⟦PAGEBREAK⟧

# List of Abbreviations {.front}

| Abbreviation | Meaning |
|---|---|
| PID / 2-DOF PID | Proportional–integral–derivative controller / two-degree-of-freedom PID (with setpoint weight *b*) |
| FOUP | First-order unstable process |
| FOUPTD | First-order unstable process with time delay |
| SIMO | Single-input multi-output (one actuator, more than one moving part) |
| CS1–CS5 | Case studies 1 to 5 (the five processes of this project) |
| RL / PPO | Reinforcement learning / Proximal Policy Optimization |
| ISE / IAE | Integral of squared error / integral of absolute error |
| OS / t~s~ | Percentage overshoot / settling time (2 % band) |
| ZOH / RK4 | Zero-order hold / fourth-order Runge–Kutta method |
| MCU / FPU | Microcontroller unit / floating-point unit |
| SWD / USB / UART | Serial Wire Debug / Universal Serial Bus / universal asynchronous receiver–transmitter |
| HIL | Hardware in the loop |
| p99 | 99th percentile (the value that 99 % of measurements stay below) |

⟦SECTION:front⟧
