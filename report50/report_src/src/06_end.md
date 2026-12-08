# Conclusion and Scope for Future Work {#sec:concl}

## Conclusion

This project designed an RL-tuned PID controller for open-loop unstable processes, based on the m-PPO method of our guide, Dr. Shuprajhaa T., and co-authors [@shuprajhaa], deployed it on a low-cost microcontroller, and compared the proposed edge-deployed RL-PID with the same controller on a normal computer and with the classical PID. On all five processes the proposed RL-PID tracks a setpoint step better than the classical PID. It lowers the overshoot on every process, from 26.2 % to 15.7 % on the first-order unstable process, from 177 % to 83 % with time delay, from 134 % to 25 % on the lead–lag process, and from 16.9 % to 0 % and 29.7 % to 9.3 % on the two SIMO processes, and it settles 19–50 % faster. The ISE falls by 19–65 % on the first-order processes and by 1–12 % on the SIMO processes, where the actuator limit sets the error.

The improvement comes from the agent re-choosing the PID gains during each response, mostly in the first part of the response, while the controller itself remains an ordinary PID that plant engineers can read. With a setpoint-weight output and training on randomly changed processes, the same recipe carried over to both nonlinear SIMO processes without any change to the learning code. The agent is also robust to model changes: in 200-process Monte Carlo studies it has the lowest median and 90th-percentile ISE on each first-order process and never lost the process, and on the translational SIMO process it has the lower ISE in all 49 cells of a grid of process changes. Its main weakness is disturbance rejection, where the classical PID recovers faster on four of the five processes, because the agents were trained only on setpoint changes.

The trained controller fits a low-cost microcontroller. Four agents run together on an STM32F407 using 109 KB of flash and 32 KB of RAM, reproduce the Python results exactly and need 0.56–0.58 ms per decision, at most 6 % of the shortest sample time. A normal computer computes one decision 3–5 times faster, but with a USB link its loop latency is 4–28 times that of the edge loop. On the slow first-order processes this costs little, but on the fast SIMO processes the computer-based RL-PID with a typical link oscillates or loses the process, while the edge-deployed RL-PID keeps every process at its designed performance. Where the controller runs therefore matters more than how fast its processor is, and edge deployment is the better choice for fast unstable processes.

## Scope for future work {#sec:future}

The most important next step is a physical plant. The STM32 can be connected to a real unstable laboratory process, such as a magnetic levitation rig, a thermal process or a real rotary pendulum, through its DAC and ADC, which the firmware already supports. The edge-versus-computer comparison can then be repeated with a measured communication link instead of assumed link delays.

The training can also be widened. Adding disturbances, downward steps and a range of time delays to the training and validation tests would address the slower disturbance recovery, and giving the agent the setpoint weight b as a fourth output on the first-order processes, as was done successfully for the SIMO processes, may improve them further. The rotary SIMO process needs more training seeds and runs on the board, including its measured timing, and both SIMO processes could get a second loop for the position of the arm or the carriage.

Finally, the deployment can be made cheaper and wider. Fixed-point or pruned networks would fit smaller microcontrollers and cut the 0.56 ms decision time further, and the same firmware design, with several agents in flash and one record per process, can serve several loops of a plant from one chip or be ported to an industrial programmable logic controller.

# References {.unnumbered}

::: REFS :::
