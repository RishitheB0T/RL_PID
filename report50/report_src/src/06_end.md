# Conclusion and Scope for Future Work {#sec:concl}

## Conclusion

This project designed an RL-tuned PID controller for open-loop unstable processes, based on the m-PPO method of our guide, Dr. Shuprajhaa T., and co-authors [@shuprajhaa], deployed it on a low-cost microcontroller, and compared the proposed edge-deployed RL-PID with the same controller on a normal computer and with the classical PID. On all five processes the proposed RL-PID tracks a setpoint step better than the classical PID. It lowers the overshoot on every process (for example from 177 % to 83 % on the process with time delay), settles 19–50 % faster, and lowers the ISE by 19–65 % on the first-order processes and by 1–12 % on the SIMO processes.

The improvement comes from the agent re-choosing the PID gains during each response, mostly in the first part of the response, while the controller itself remains an ordinary PID that plant engineers can read. The same recipe carried over to both nonlinear SIMO processes, and the agent stayed robust in 200-process Monte Carlo studies with randomly changed process models. Its main weakness is disturbance rejection, where the classical PID recovers faster on four of the five processes, because the agents were trained only on setpoint changes.

The trained controller fits a low-cost microcontroller. Four agents run together on an STM32F407, reproduce the Python results exactly and need under 0.6 ms per decision. A normal computer computes faster, but with a USB link its loop latency is 4–28 times that of the edge loop, and on the fast SIMO processes the computer-based RL-PID with a typical link oscillates or loses the process, while the edge-deployed RL-PID keeps every process at its designed performance. Where the controller runs therefore matters more than how fast its processor is, and edge deployment is the better choice for fast unstable processes.

## Scope for future work {#sec:future}

The most important next step is a physical plant. The STM32 can be connected to a real unstable laboratory process, such as a magnetic levitation rig, a thermal process or a real rotary pendulum, through its DAC and ADC, which the firmware already supports. The edge-versus-computer comparison can then be repeated with a measured communication link instead of assumed link delays.

The training can also be widened. Adding disturbances, downward steps and a range of time delays to the training and validation tests would address the slower disturbance recovery, and giving the agent the setpoint weight b as a fourth output on the first-order processes, as was done successfully for the SIMO processes, may improve them further. The rotary SIMO process needs more training seeds and runs on the board, including its measured timing, and both SIMO processes could get a second loop for the position of the arm or the carriage.

Finally, the deployment can be made cheaper and wider. Fixed-point or pruned networks would fit smaller microcontrollers and cut the 0.56 ms decision time further, and the same firmware design, with several agents in flash and one record per process, can serve several loops of a plant from one chip or be ported to an industrial programmable logic controller.

# References {.unnumbered}

::: REFS :::
