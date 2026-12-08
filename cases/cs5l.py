# cases/cs5l.py : CS5 run from a NORMAL COMPUTER over a typical USB link (16 ms) - for the report's
# "computer-based RL-PID" on CS5. Same process, limits, setpoints and tests as cs5.py; the only
# difference is that every control input reaches the motor LATENCY seconds after it was computed.
# LATENCY = 16 ms USB-serial latency timer (assumed) + 0.19 ms median Python decision + 0.15 ms median
# OS jitter (both measured, report50/edge_pc.json) = 16.34 ms, i.e. more than one 10 ms sample.
# Over one sample the motor gets the time-average of the inputs active during that sample
# (the same rule as report50/edge_pc.py's DelayedProcess, with a constant latency).
from cases.cs5 import *                  # noqa: F401,F403  everything else is the same as CS5
from cases import cs5 as _cs5

NAME = "CS5 with a 16 ms computer link (computer-based RL-PID)"
LATENCY = 0.01634


class Process(_cs5.Process):
    def reset(self):
        self.hist = [0.0, 0.0, 0.0]          # inputs computed at k-2, k-1, k
        return super().reset()

    def step(self, u):
        self.hist = self.hist[1:] + [u]
        n = int(LATENCY // DT)               # whole samples of delay (1)
        f = (LATENCY - n * DT) / DT          # fraction of this sample still on the older input (0.634)
        older, newer = self.hist[-2 - n], self.hist[-1 - n]
        return super().step(f * older + (1.0 - f) * newer)

# Finer grid at small gains: with the 16 ms delay the good controllers need a much smaller Kp than CS5's
GRID = dict(Kp=np.linspace(0.0, 0.006, 41), tau_i=np.linspace(0.1, 8.1, 41),
            tau_d=np.linspace(0.0, 0.2, 41), b=np.linspace(0.0, 1.0, 21))

# Anchor = best fixed 2-DOF PID WITH the 16 ms delay (grid_search.py cs5l, results/cs5l_fixed_gains.json)
ANCHOR_PID = (0.0012, 0.1, 0.075)
ANCHOR_TD_SPAN = 0.025
ANCHOR_2DOF = (0.00135, 3.7, 0.05, 0.6)
