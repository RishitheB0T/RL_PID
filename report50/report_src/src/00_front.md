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

We express our sincere gratitude to our guide, **Dr. Shuprajhaa T.**, Assistant Professor, Department of Electronics & Instrumentation Engineering, National Institute of Technology Silchar, for suggesting this problem, for sharing her earlier work on which this project is built, and for her constant guidance, encouragement and critical review at every stage of the work.

We thank the Head of the Department and all the faculty members of the Department of Electronics & Instrumentation Engineering for their support and for the facilities provided. We are also thankful to the laboratory staff of the department for their help during the hardware work.

We are grateful to the developers of the open-source tools on which this project depends, in particular Stable-Baselines3, PyTorch, gymnasium, NumPy, Matplotlib and the STM32 toolchain.

Finally, we thank our families and friends for their patience and encouragement throughout the project.

::: {custom-style="SignRight"}
Rishikesh Kallapally, Vivek Shankar, Manvendra Kushwaha, Ishita Shekhawat
:::

⟦PAGEBREAK⟧

# Abstract {.front}

Many industrial processes are *open-loop unstable*: left alone, their output runs away. A PID controller can stabilise such a process, but only when its three gains are chosen well, and gains that are good at one operating point can be poor at another. Earlier work of our guide (Shuprajhaa *et al.*, Applied Soft Computing, 2022) showed that a reinforcement learning (RL) agent trained with a modified Proximal Policy Optimization (m-PPO) can re-tune the PID gains online while the loop runs.

In this project we redesigned that method and deployed it on an edge device. The agent is a small actor–critic network that observes the setpoint and the last two outputs and, every two samples, chooses new PID gains around a good starting PID found offline. Its reward penalises error and overshoot and makes running away always the worst outcome, it explores close to the starting PID, and its final checkpoint is chosen on validation tests separate from the final test. The method was applied to five open-loop unstable processes: a first-order unstable process (FOUP), a FOUP with time delay, a first-order unstable lead–lag process, and two nonlinear second-order unstable single-input multi-output (SIMO) processes with translational and rotary coupling.

The trained controllers were converted to C and deployed on an STM32F407 microcontroller (ARM Cortex-M4F, 168 MHz), where four agents run together, reproduce the Python results exactly and need about 0.57 ms per decision. The proposed edge-deployed RL-PID was compared with the same controller running on a normal computer over a USB link and with the classical PID. It gives lower overshoot and faster settling than the classical PID on all five processes, for example 25 % instead of 134 % overshoot on the lead–lag process and 0 % instead of 16.9 % on the translational SIMO process, while the classical PID rejects load disturbances faster on four of the five processes. Although a normal computer computes one decision faster, the edge device removes the link delay and timing jitter from the loop: on the fast SIMO processes the computer-based RL-PID with a typical 16 ms USB link oscillates or loses control, while the edge-deployed RL-PID keeps its designed performance.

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
