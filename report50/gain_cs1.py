import sys, os; sys.path.insert(0, "/home/user/repo"); os.chdir("/home/user/repo")
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from cases import load_case
from core.tools import load_agent, run_test, fixed, completed, score
plt.rcParams.update({"font.family": "DejaVu Serif", "font.size": 10.5, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#e6e6e6", "legend.frameon": False})
c = load_case("cs1"); ag = load_agent(c, "improved_v6b_seed2")
rules = []
for n, g in c.CLASSICAL:
    e, _ = run_test(c, fixed(*g))
    if completed(e): rules.append((score(e)[2], n, g))
cl = fixed(*min(rules)[2])
er, gains = run_test(c, ag); ec, _ = run_test(c, cl)
t = (np.arange(len(er.r)) - c.WARMUP_STEPS) * c.DT
f, ax = plt.subplots(1, 3, figsize=(12, 3.5))
ax[0].plot(t, ec.y, color="#f47230", lw=1.8, label="Classical PID"); ax[0].plot(t, er.y, color="#257de0", lw=2.2, label="Proposed RL-PID")
ax[0].step(t, er.r, "--", color="#444444", lw=1, where="post", label="setpoint"); ax[0].set_title("(a) output"); ax[0].legend(fontsize=9)
ax[1].step(t, ec.u, color="#f47230", lw=1.8, where="post"); ax[1].step(t, er.u, color="#257de0", lw=2.2, where="post"); ax[1].set_title("(b) control input u")
tm = (np.arange(len(gains)) * c.ACTION_REPEAT - 1) * c.DT
Kp0, ti0, _ = c.ANCHOR_PID
ax[2].step(tm, gains[:, 0] / Kp0, color="#257de0", lw=2.2, where="post", label="Kp / Kp0")
ax[2].step(tm, gains[:, 1] / ti0, color="#257de0", lw=2.2, ls=":", where="post", label="τi / τi0")
ax[2].axhline(1, color="#999999", ls="--", lw=1.2, label="starting gains")
ax[2].set_title("(c) gains chosen by the agent (relative)"); ax[2].legend(fontsize=9)
for a in ax: a.set_xlim(-0.5, 4); a.set_xlabel("time (s)")
f.tight_layout(); f.savefig("/home/user/r50/figures/cs1_gains.png", dpi=200, facecolor="white"); print("ok")
