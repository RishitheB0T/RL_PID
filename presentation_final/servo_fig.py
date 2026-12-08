import sys, json; sys.path.insert(0, "/home/user/repo")
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from cases import load_case
plt.rcParams.update({"font.family": "DejaVu Serif", "font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#e6e6e6", "legend.frameon": False})
S = json.load(open("/home/user/work/servo.json"))
COL = {"cl": "#f47230", "edge": "#257de0", "pc": "#8a8a8a"}
TW = {"cs1": 4, "cs2": 15, "cs3": 40, "cs4": 2.0, "cs5": 1.0}
UNIT = {"cs1": "s", "cs2": "s", "cs3": "samples", "cs4": "s", "cs5": "s"}
YL = {"cs1": "output y", "cs2": "output y", "cs3": "output y", "cs4": "angle (deg)", "cs5": "angle (deg)"}
UL = {"cs1": "control input u", "cs2": "control input u", "cs3": "control input u", "cs4": "force (N)", "cs5": "torque (N·m)"}
def fig(ids, name):
    n = len(ids); f, ax = plt.subplots(2, n, figsize=(5.0 * n, 6.4), squeeze=False)
    for j, cid in enumerate(ids):
        c = load_case(cid); w = c.WARMUP_STEPS; link = "2 ms" if cid == "cs5" else "16 ms"
        lab = {"cl": "Classical PID", "edge": "Proposed edge-deployed RL-PID", "pc": f"Computer-based RL-PID ({link} link)"}
        for k in ["cl", "pc", "edge"]:
            d = S[cid][k]; y = np.array(d["y"]); u = np.array(d["u"]); r = np.array(d["r"][:len(y)])
            t = (np.arange(len(y)) - w) * c.DT; m = (t >= -0.1 * TW[cid]) & (t <= TW[cid])
            ax[0, j].plot(t[m], y[m], color=COL[k], lw=2.2 if k == "edge" else 1.5, ls="--" if k == "pc" else "-", label=lab[k])
            ax[1, j].step(t[m], u[m], color=COL[k], lw=2.0 if k == "edge" else 1.4, ls="--" if k == "pc" else "-", where="post")
        ax[0, j].step(t[m], r[m], ":", color="#333333", lw=1.1, where="post", label="setpoint")
        for a in ax[:, j]: a.set_xlim(-0.1 * TW[cid], TW[cid] * 1.02)
        ax[0, j].set_title(f"{cid.upper()}: output", fontsize=12); ax[1, j].set_title(f"{cid.upper()}: control input", fontsize=12)
        ax[0, j].set_ylabel(YL[cid]); ax[1, j].set_ylabel(UL[cid]); ax[1, j].set_xlabel(f"time ({UNIT[cid]})")
        top = {"cs2": 2.9, "cs3": 2.5}.get(cid, 1.9); ax[0, j].set_ylim(-0.15 * c.TEST_SETPOINT, top * c.TEST_SETPOINT)
    h, l = ax[0, 0].get_legend_handles_labels()
    if n == 2: l = [x.replace("(16 ms link)", "(16 ms link; CS5: 2 ms)") for x in l]
    f.legend(h, l, loc="lower center", ncol=4, fontsize=10.5)
    f.tight_layout(rect=(0, 0.06, 1, 1)); f.savefig(f"/home/user/r50/figures/{name}.png", dpi=170, facecolor="white"); plt.close(f)
fig(["cs1", "cs2", "cs3"], "servo_cs123"); fig(["cs4", "cs5"], "servo_cs45"); print("ok")

def fig1(cid):
    c = load_case(cid); w = c.WARMUP_STEPS; link = "2 ms" if cid == "cs5" else "16 ms"
    lab = {"cl": "Classical PID", "edge": "Proposed edge-deployed RL-PID", "pc": f"Computer-based RL-PID ({link} link)"}
    f, ax = plt.subplots(1, 2, figsize=(13, 4.6))
    for k in ["cl", "pc", "edge"]:
        d = S[cid][k]; y = np.array(d["y"]); u = np.array(d["u"]); r = np.array(d["r"][:len(y)])
        t = (np.arange(len(y)) - w) * c.DT; m = (t >= -0.1 * TW[cid]) & (t <= TW[cid])
        ax[0].plot(t[m], y[m], color=COL[k], lw=2.4 if k == "edge" else 1.6, ls="--" if k == "pc" else "-", label=lab[k])
        ax[1].step(t[m], u[m], color=COL[k], lw=2.2 if k == "edge" else 1.5, ls="--" if k == "pc" else "-", where="post")
    ax[0].step(t[m], r[m], ":", color="#333333", lw=1.1, where="post", label="setpoint")
    for a in ax: a.set_xlim(-0.1 * TW[cid], TW[cid] * 1.02); a.set_xlabel(f"time ({UNIT[cid]})")
    ax[0].set_title("(a) output", fontsize=12); ax[1].set_title("(b) control input", fontsize=12)
    ax[0].set_ylabel(YL[cid]); ax[1].set_ylabel(UL[cid])
    top = {"cs2": 2.9, "cs3": 2.5}.get(cid, 1.9); ax[0].set_ylim(-0.15 * c.TEST_SETPOINT, top * c.TEST_SETPOINT)
    h, l = ax[0].get_legend_handles_labels(); f.legend(h, l, loc="lower center", ncol=4, fontsize=11)
    f.tight_layout(rect=(0, 0.08, 1, 1)); f.savefig(f"/home/user/r50/figures/servo_{cid}.png", dpi=170, facecolor="white"); plt.close(f)
for cid in ["cs1", "cs2", "cs3", "cs4", "cs5"]: fig1(cid)
