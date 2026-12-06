import json, numpy as np, matplotlib; matplotlib.use("Agg")
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); HERE = os.path.dirname(os.path.abspath(__file__))
import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "DejaVu Serif", "font.size": 10.5, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.8, "axes.edgecolor": "#888888",
                     "axes.titlesize": 11, "legend.frameon": False, "lines.linewidth": 2})
C = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
FIG = HERE + "/figures/"
P = json.load(open(HERE + "/pid_vs_rl.json")); E = json.load(open(HERE + "/edge_pc.json"))
IDS = ["cs1", "cs2", "cs3", "cs4", "cs5"]
XL = ["CS1\nFOUP", "CS2\nFOUPTD", "CS3\nlead–lag", "CS4\nSIMO (transl.)", "CS5\nSIMO (rotary)"]
MET = ["Overshoot (%)", "Settling time", "ISE", "IAE"]
x = np.arange(5)

def classical(cid, j):
    """Classical PID value of metric j: best published rule (CS1-CS3) per metric; fixed PID for CS4-CS5."""
    ctrl = P[cid]["ctrl"]
    rules = [v["m"][j] for k, v in ctrl.items() if k.startswith("Kaya")]
    return min(rules) if rules else ctrl["Best fixed PID"]["m"][j]

def save(f, name): f.tight_layout(); f.savefig(FIG + name, dpi=200, facecolor="white"); plt.close(f)

# ---------- 1. PID vs RL: one line graph per metric, 5 processes, normalised to the best fixed PID
f, axs = plt.subplots(2, 2, figsize=(10.5, 7.2))
for j, ax in enumerate(axs.flat):
    off = [1.0, P["cs1"]["dt"], 0, 0][j]
    def norm(cid, v): return (v + (1.0 if j == 0 else 0)) / (P[cid]["ctrl"]["Best fixed PID"]["m"][j] + (1.0 if j == 0 else 0))
    cl = [norm(c, classical(c, j)) if c in ("cs1", "cs2", "cs3") else np.nan for c in IDS]
    pi = [norm("cs1", P["cs1"]["ctrl"]["Classical PI"]["m"][j])] + [np.nan] * 4
    fx = [1.0] * 5
    tw = [norm(c, P[c]["ctrl"]["Best fixed 2-DOF PID"]["m"][j]) for c in IDS]
    rl = [norm(c, P[c]["rl_mean"][j]) for c in IDS]
    ax.plot(x, cl, "-o", color=C[1], ms=7, label="Classical PID (best published rule)")
    ax.plot(x[:1], pi[:1], "s", color=C[4], ms=8, label="Classical PI (CS1)")
    ax.plot(x, fx, "--", color="#777777", lw=1.6, label="Best fixed PID (= 1)")
    ax.plot(x, tw, "-^", color=C[2], ms=7, label="Best fixed 2-DOF PID")
    ax.plot(x, rl, "-o", color=C[0], ms=7, label="RL-tuned PID (ours)")
    ax.set_yscale("log"); ax.set_xticks(x); ax.set_xticklabels(XL, fontsize=8.5)
    ax.set_title(f"({'abcd'[j]}) {MET[j]} relative to the best fixed PID")
    ax.set_ylabel("ratio (log scale, lower = better)")
    for xi, v in zip(x, rl): ax.annotate(f"{v:.2f}", (xi, v), textcoords="offset points", xytext=(0, -14), ha="center", fontsize=8, color="#191919")
h, l = axs[0, 0].get_legend_handles_labels()
f.legend(h, l, loc="lower center", ncol=3, fontsize=9.5); f.subplots_adjust(bottom=0.16)
f.tight_layout(rect=(0, 0.07, 1, 1)); f.savefig(FIG + "pid_rl_lines.png", dpi=200, facecolor="white"); plt.close(f)

# ---------- 2. % improvement of RL over classical PID, 4 metrics, 5 processes, one graph
f, ax = plt.subplots(figsize=(9, 4.6))
imp = {}
for j, m in enumerate(MET):
    v = [100 * (classical(c, j) - P[c]["rl_mean"][j]) / classical(c, j) for c in IDS]
    imp[m] = v
    ax.plot(x, v, "-o", color=C[j], ms=7, label=m)
    ax.annotate(m, (x[-1], v[-1]), textcoords="offset points", xytext=(8, 0), va="center", fontsize=9, color="#191919")
ax.axhline(0, color="#999999", lw=1)
ax.set_xticks(x); ax.set_xticklabels(XL, fontsize=9); ax.set_xlim(-0.3, 5.1)
ax.set_ylabel("reduction vs classical PID (%)\n(higher = RL better)")
ax.legend(loc="lower left", fontsize=9, ncol=2)
save(f, "pid_rl_improvement.png")
json.dump(imp, open(HERE + "/improvement.json", "w"))

# ---------- 3. step responses, 5 processes
f, axs = plt.subplots(1, 5, figsize=(14, 3.6))
TW = {"cs1": 5, "cs2": 15, "cs3": 40, "cs4": 2.0, "cs5": 1.0}
for ax, c, t in zip(axs, IDS, XL):
    d = P[c]; dt = d["dt"]; w = d["warm"]; st = d["step"]
    def tr(y): y = np.array(y); tt = (np.arange(len(y)) - w) * dt; k = tt <= TW[c]; return tt[k], y[k] / st
    lab = ("Classical PID (best rule)", None)
    if c in ("cs1", "cs2", "cs3"):
        best = min([k for k in d["ctrl"] if k.startswith("Kaya")], key=lambda k: d["ctrl"][k]["m"][2])
        ax.plot(*tr(d["ctrl"][best]["y"]), color=C[1], lw=1.6, label="Classical PID (best rule)")
    ax.plot(*tr(d["ctrl"]["Best fixed PID"]["y"]), "--", color="#777777", lw=1.6, label="Best fixed PID")
    ax.plot(*tr(d["ctrl"]["RL agent (shown seed)"]["y"]), color=C[0], lw=2, label="RL-tuned PID")
    ax.axhline(1, color="#bbbbbb", lw=1)
    ax.set_title(t.replace("\n", ": "), fontsize=10); ax.set_xlabel("time (s)" if c != "cs3" else "time (samples)")
    ax.set_ylim(-0.1, 2.6 if c == "cs2" else 1.8)
axs[0].set_ylabel("output / step size")
h, l = axs[0].get_legend_handles_labels(); f.legend(h, l, loc="lower center", ncol=3, fontsize=9.5)
f.tight_layout(rect=(0, 0.08, 1, 1)); f.savefig(FIG + "five_responses.png", dpi=200, facecolor="white"); plt.close(f)

# ---------- 4. CS5 training curve
import csv
rows = list(csv.DictReader(open(ROOT + "/runs/cs5/improved_v7b_seed0/validation.csv")))
s = np.array([float(r["steps"]) for r in rows]) / 1e6; sc = np.array([float(r["score"]) for r in rows])
f, ax = plt.subplots(figsize=(7.5, 3.6))
ax.plot(s, sc, "-o", color=C[0], ms=5, label="validation score")
ax.axhline(1, color="#777777", ls="--", lw=1.4); ax.annotate("anchor (best fixed 2-DOF PID) = 1", (0.55, 1.02), fontsize=9, color="#444444")
i = int(np.argmin(sc)); ax.plot(s[i], sc[i], "o", ms=11, mfc="none", mec=C[1], mew=2)
ax.annotate(f"checkpoint kept: {sc[i]:.3f} at {int(s[i]*1e6):,} steps", (s[i], sc[i]), xytext=(0.12, 0.62), fontsize=9,
            arrowprops=dict(arrowstyle="-", color="#888888"))
ax.set_xlabel("training steps (millions)"); ax.set_ylabel("score (lower = better)")
save(f, "cs5_training.png")

# ---------- 5. edge vs PC: computation time
f, ax = plt.subplots(figsize=(9, 4.6))
pcm = [E[c]["pc_compute_ms"]["median"] for c in IDS]; pcp = [E[c]["pc_compute_ms"]["p99"] for c in IDS]
pcx = [E[c]["pc_compute_ms"]["max"] for c in IDS]
ax.fill_between(x[:4], 0.555, 0.584, color=C[0], alpha=0.25, lw=0)
ax.plot(x[:4], [0.5695] * 4, "-o", color=C[0], ms=7, label="STM32 edge (measured on board, 555–584 µs)")
ax.plot(x[3:], [0.5695, 0.5695], ":", color=C[0], lw=2); ax.plot(x[4], 0.5695, "o", mfc="white", mec=C[0], ms=8, mew=2, label="STM32, CS5 (estimate, same network size)")
ax.plot(x, pcm, "-s", color=C[1], ms=7, label="PC median (measured)")
ax.plot(x, pcp, "--s", color=C[3], ms=6, label="PC 99th percentile")
ax.plot(x, pcx, "-.^", color=C[7], ms=7, label="PC worst of 3,000")
ax.set_yscale("log"); ax.set_xticks(x); ax.set_xticklabels(XL, fontsize=9)
ax.set_ylabel("time per decision (ms, log scale)"); ax.legend(fontsize=8.5, loc="upper left", ncol=2)
ax.set_ylim(0.05, 8)
save(f, "edge_pc_compute.png")

# ---------- 6. loop latency, absolute and as % of the sample time
jm = E["jitter_ms"]["median"]
lat_e = [0.584] * 5
lat_f = [2.0 + E[c]["pc_compute_ms"]["median"] + jm for c in IDS]
lat_s = [16.0 + E[c]["pc_compute_ms"]["median"] + jm for c in IDS]
dts = [E[c]["dt_s"] * 1000 for c in IDS]
f, axs = plt.subplots(1, 2, figsize=(12, 4.5))
for ax, scale, ttl, yl in [(axs[0], [1] * 5, "(a) loop latency", "latency (ms, log scale)"),
                           (axs[1], dts, "(b) loop latency as a share of the sample time", "latency / sample time (%, log scale)")]:
    k = np.array(scale, float) / (1 if ttl.startswith("(a)") else 100)
    ax.plot(x, np.array(lat_e) / k, "-o", color=C[0], ms=7, label="Edge (STM32)")
    ax.plot(x, np.array(lat_f) / k, "-s", color=C[1], ms=7, label="PC, USB 2 ms (best case)")
    ax.plot(x, np.array(lat_s) / k, "-^", color=C[7], ms=7, label="PC, USB 16 ms (typical converter)")
    ax.set_yscale("log"); ax.set_xticks(x); ax.set_xticklabels(XL, fontsize=8.5); ax.set_title(ttl); ax.set_ylabel(yl)
axs[1].axhline(100, color="#999999", ls="--", lw=1); axs[1].annotate("one full sample", (0.0, 115), fontsize=8.5, color="#444444")
axs[0].legend(fontsize=9, loc="center left")
save(f, "edge_pc_latency.png")

# ---------- 7. setpoint tracking: overshoot and ISE (normalised to zero-latency ideal)
names = [("edge", "Edge (STM32)", C[0], "-o"), ("pc_usb_fast", "PC, USB 2 ms", C[1], "-s"), ("pc_usb_ftdi", "PC, USB 16 ms", C[7], "-^")]
f, axs = plt.subplots(1, 2, figsize=(12, 4.5))
for n, lab, col, st in names:
    axs[0].plot(x, [E[c][n]["track"][0] for c in IDS], st, color=col, ms=7, label=lab)
    axs[1].plot(x, [E[c][n]["track"][2] / E[c]["check_zero_latency"][1][2] for c in IDS], st, color=col, ms=7, label=lab)
axs[0].annotate("loop fell (ran away)", (4, E["cs5"]["pc_usb_ftdi"]["track"][0]), xytext=(2.2, 200), fontsize=9, arrowprops=dict(arrowstyle="-", color="#888888"))
axs[1].annotate("loop fell", (4, E["cs5"]["pc_usb_ftdi"]["track"][2] / E["cs5"]["check_zero_latency"][1][2]), xytext=(2.6, 120), fontsize=9, arrowprops=dict(arrowstyle="-", color="#888888"))
axs[0].set_title("(a) overshoot of the step test"); axs[0].set_ylabel("overshoot (%)")
axs[1].set_title("(b) ISE relative to an ideal zero-delay loop"); axs[1].set_ylabel("ISE ratio (log scale, 1 = ideal)"); axs[1].set_yscale("log")
for ax in axs: ax.set_xticks(x); ax.set_xticklabels(XL, fontsize=8.5)
axs[0].legend(fontsize=9)
save(f, "edge_pc_tracking.png")

# ---------- 8. disturbance rejection: peak deviation and IAE after the load, normalised to edge
f, axs = plt.subplots(1, 2, figsize=(12, 4.5))
for n, lab, col, st in names:
    axs[0].plot(x, [E[c][n]["dist"][0] / E[c]["edge"]["dist"][0] for c in IDS], st, color=col, ms=7, label=lab)
    axs[1].plot(x, [E[c][n]["dist"][1] / E[c]["edge"]["dist"][1] for c in IDS], st, color=col, ms=7, label=lab)
axs[0].annotate("loop fell", (4, E["cs5"]["pc_usb_ftdi"]["dist"][0] / E["cs5"]["edge"]["dist"][0]), xytext=(2.6, 30), fontsize=9, arrowprops=dict(arrowstyle="-", color="#888888"))
axs[0].set_title("(a) peak deviation after the load step"); axs[1].set_title("(b) IAE after the load step")
for ax in axs: ax.set_xticks(x); ax.set_xticklabels(XL, fontsize=8.5); ax.set_yscale("log"); ax.set_ylabel("relative to edge (log scale, 1 = edge)")
axs[0].legend(fontsize=9)
save(f, "edge_pc_disturbance.png")

# ---------- 9. latency sweep: 5 processes in one graph (baseline = edge, 0.584 ms)
f, axs = plt.subplots(1, 2, figsize=(12, 4.8))
for i, c in enumerate(IDS):
    Ls = sorted(int(k) for k in E[c]["sweep"]); sw = E[c]["sweep"]
    bt = sw["0"]["track"][2]; bd = sw["0"]["dist"][1]
    Lp = [0.584 if L == 0 else L for L in Ls]
    yt = [100 * (sw[str(L)]["track"][2] / bt - 1) if sw[str(L)]["track"] else np.nan for L in Ls]
    yd = [100 * (sw[str(L)]["dist"][1] / bd - 1) if sw[str(L)]["dist"] else np.nan for L in Ls]
    lab = XL[i].replace("\n", ": ")
    for ax, yy in ((axs[0], yt), (axs[1], yd)):
        ax.plot(Lp, yy, "-o", color=C[i], ms=5, label=lab)
        ok = [j for j, v in enumerate(yy) if not np.isnan(v)]
        if ok[-1] < len(Ls) - 1:
            ax.plot(Lp[ok[-1] + 1], 1e5 if ax is axs[0] else 1e4, "x", color=C[i], ms=11, mew=2.5)
for ax, t in zip(axs, ["(a) setpoint tracking: ISE increase", "(b) disturbance rejection: IAE increase"]):
    ax.set_xscale("log"); ax.set_yscale("symlog", linthresh=1); ax.set_xlabel("loop latency (ms, log scale)")
    ax.set_ylabel("increase over the edge loop (%, symlog)"); ax.set_title(t); ax.axvspan(2, 16, color="#f47230", alpha=0.08, lw=0)
    ax.annotate("USB serial range", (2.3, -0.7), fontsize=8.5, color="#a04010")
    ax.set_ylim(-1.5, None)
axs[0].legend(fontsize=8.5, loc="upper left")
axs[1].annotate("x = the loop fell / ran away", (1.0, 3e3), fontsize=8.5, color="#444444")
save(f, "edge_pc_sweep.png")

# ---------- 10. responses edge vs PC, 5 processes
f, axs = plt.subplots(1, 5, figsize=(14, 3.6))
for ax, c, t in zip(axs, IDS, XL):
    d = P[c]; dt = d["dt"]; w = d["warm"]; st = d["step"]
    for n, lab, col, sty in names[::-1]:
        y = np.array(E[c][n]["y"]); tt = (np.arange(len(y)) - w) * dt; k = tt <= TW[c]
        ax.plot(tt[k], y[k] / st, sty[0], color=col, lw=1.8 if n == "edge" else 1.4, label=lab)
    ax.axhline(1, color="#bbbbbb", lw=1); ax.set_ylim(-0.3, 3.0)
    ax.set_title(t.replace("\n", ": "), fontsize=10); ax.set_xlabel("time (s)" if c != "cs3" else "time (samples)")
axs[0].set_ylabel("output / step size")
h, l = axs[0].get_legend_handles_labels(); f.legend(h[::-1], l[::-1], loc="lower center", ncol=3, fontsize=9.5)
f.tight_layout(rect=(0, 0.08, 1, 1)); f.savefig(FIG + "edge_pc_responses.png", dpi=200, facecolor="white"); plt.close(f)
print("figs ok")
