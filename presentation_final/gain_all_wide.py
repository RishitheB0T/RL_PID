import sys, os, json; sys.path.insert(0, "/home/user/repo"); sys.path.insert(0, "/home/user/work"); os.chdir("/home/user/repo")
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from cases import load_case
from core.tools import load_agent, run_test, fixed
plt.rcParams.update({"font.family": "DejaVu Serif", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#e6e6e6", "legend.frameon": False})
AG = {"cs1": "improved_v6b_seed2", "cs2": "improved_v6b_seed3", "cs3": "improved_v6b_seed3", "cs4": "improved_v7b_seed2", "cs5": "improved_v7b_seed0"}
K = json.load(open("/home/user/work/classical.json"))
TW = {"cs1": 4, "cs2": 15, "cs3": 40, "cs4": 2.0, "cs5": 1.0}
UNIT = {"cs1": "s", "cs2": "s", "cs3": "samples", "cs4": "s", "cs5": "s"}
NAME = {"cs1": "CS1", "cs2": "CS2", "cs3": "CS3", "cs4": "CS4", "cs5": "CS5"}
f, axs = plt.subplots(2, 3, figsize=(15, 6.6)); axs = axs.ravel()
summ = {}
for i, cid in enumerate(AG):
    c = load_case(cid); ag = load_agent(c, AG[cid])
    er, g = run_test(c, ag); ec, _ = run_test(c, fixed(*K[cid]["gains"]))
    g = np.array(g, dtype=float)
    t = (np.arange(len(er.r)) - c.WARMUP_STEPS) * c.DT; m = t <= TW[cid]
    two = cid in ("cs4", "cs5")
    A = c.ANCHOR_2DOF if two else c.ANCHOR_PID
    tm = (np.arange(len(g)) * c.ACTION_REPEAT - 1) * c.DT; mm = tm <= TW[cid]
    a = axs[i]
    a.step(tm[mm], g[mm, 0] / A[0], color="#257de0", lw=2.0, where="post", label="Kp / Kp0")
    a.step(tm[mm], g[mm, 1] / A[1], color="#257de0", lw=1.8, ls=":", where="post", label="τi / τi0")
    if A[2] > 0: a.step(tm[mm], g[mm, 2] / A[2], color="#7a4fb0", lw=1.5, ls="--", where="post", label="τd / τd0")
    if two: a.step(tm[mm], g[mm, 3] / A[3], color="#2a9d5c", lw=1.5, ls="-.", where="post", label="b / b0")
    a.axhline(1, color="#999999", ls="--", lw=1)
    a.set_title(f"({chr(97+i)}) {NAME[cid]}", fontsize=10.5); a.set_xlabel(f"time ({UNIT[cid]})")
    a.axvline(0, color="#444444", ls=":", lw=1); a.set_ylabel("gain / starting gain")
    s = {}
    for j, n in enumerate(["Kp", "ti", "td", "b"][: 4 if two else 3]):
        if A[j] > 0: r = g[mm, j] / A[j]; s[n] = [round(float(r.min()), 2), round(float(r.max()), 2), round(float(r[0]), 2), round(float(r[mm.sum()-1]), 2)]
    summ[cid] = s; print(cid, s)
from matplotlib.lines import Line2D
H=[Line2D([],[],color="#257de0",lw=2,label="Kp / Kp0 (proportional gain)"),Line2D([],[],color="#257de0",lw=1.8,ls=":",label="τi / τi0 (integral time)"),Line2D([],[],color="#7a4fb0",lw=1.5,ls="--",label="τd / τd0 (derivative time)"),Line2D([],[],color="#2a9d5c",lw=1.5,ls="-.",label="b / b0 (setpoint weight, CS4 and CS5)"),Line2D([],[],color="#999999",ls="--",lw=1,label="starting gains (ratio 1)"),Line2D([],[],color="#444444",ls=":",lw=1,label="setpoint step")]
axs[5].axis("off"); axs[5].legend(handles=H, loc="center", fontsize=10.5)
f.tight_layout(); f.savefig("/home/user/r50/figures/all_gains_wide.png", dpi=170, facecolor="white")
json.dump(summ, open("/home/user/work/gain_all.json", "w"))
