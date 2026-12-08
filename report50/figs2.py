# Per-process figures for the restructured report: three controllers, bar charts, no lines across processes.
import sys, json, numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, "/home/user/repo")
from cases import load_case
plt.rcParams.update({"font.family": "DejaVu Serif", "font.size": 10.5, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#e6e6e6", "axes.edgecolor": "#888888", "legend.frameon": False,
                     "axes.axisbelow": True})
FIG = "/home/user/r50/figures/"
E = json.load(open("edge_pc.json")); K = json.load(open("classical.json"))
# CS5: the 16 ms link loses the process, so the computer-based RL-PID is shown with the best-case 2 ms link
E["cs5"]["pc_usb_ftdi"] = E["cs5"]["pc_usb_fast"]
IDS = ["cs1", "cs2", "cs3", "cs4", "cs5"]
COL = {"cl": "#f47230", "edge": "#257de0", "pc": "#8a8a8a", "pc2": "#7fb77e"}
LAB = {"cl": "Classical PID", "edge": "Proposed edge-deployed RL-PID", "pc": "Computer-based RL-PID (16 ms link)", "pc2": "Computer-based RL-PID (2 ms link)"}
UNIT = {"cs1": "s", "cs2": "s", "cs3": "samples", "cs4": "s", "cs5": "s"}
YU = {"cs1": "", "cs2": "", "cs3": "", "cs4": " (deg)", "cs5": " (deg)"}
TW = {"cs1": 5, "cs2": 15, "cs3": 40, "cs4": 2.0, "cs5": 1.0}

def series(cid):
    e = E[cid]
    return {"cl": (K[cid]["track"], K[cid]["track_ok"], K[cid]["y"], K[cid]["dist"], K[cid]["dist_ok"], K[cid]["yd"]),
            "edge": (e["edge"]["track"], e["edge"]["track_ok"], e["edge"]["y"], e["edge"]["dist"], e["edge"]["dist_ok"], e["edge"]["yd"]),
            "pc": (e["pc_usb_ftdi"]["track"], e["pc_usb_ftdi"]["track_ok"], e["pc_usb_ftdi"]["y"], e["pc_usb_ftdi"]["dist"], e["pc_usb_ftdi"]["dist_ok"], e["pc_usb_ftdi"]["yd"]),
            "pc2": (e["pc_usb_fast"]["track"], e["pc_usb_fast"]["track_ok"], e["pc_usb_fast"]["y"], e["pc_usb_fast"]["dist"], e["pc_usb_fast"]["dist_ok"], e["pc_usb_fast"]["yd"])}

for cid in IDS:
    c = load_case(cid); S = series(cid); dt = c.DT; w = c.WARMUP_STEPS
    KS = ["cl", "edge", "pc"]
    LAB["pc"] = "Computer-based RL-PID (2 ms link)" if cid == "cs5" else "Computer-based RL-PID (16 ms link)"
    # ---- responses: (a) setpoint step, (b) load disturbance
    f, ax = plt.subplots(1, 2, figsize=(11, 3.7))
    for k in [x for x in ["cl", "pc", "pc2", "edge"] if x in KS]:
        y = np.array(S[k][2]); t = (np.arange(len(y)) - w) * dt; m = t <= TW[cid]
        ax[0].plot(t[m], y[m], color=COL[k], lw=2.2 if k == "edge" else 1.6, ls="--" if k == "pc" else "-", label=LAB[k])
    ax[0].axhline(c.TEST_SETPOINT, color="#444444", lw=1, ls=":")
    lo, hi = -0.2 * c.TEST_SETPOINT, 2.6 * c.TEST_SETPOINT if cid == "cs2" else 1.9 * c.TEST_SETPOINT
    ax[0].set_ylim(lo, hi); ax[0].set_xlabel(f"time ({UNIT[cid]})"); ax[0].set_ylabel("output" + YU[cid])
    ax[0].set_title("(a) setpoint step", fontsize=11)
    hold = c.HOLD_STEPS * 2; la = 2 * w + hold // 2 - 1
    sp = c.TEST_SETPOINT if cid in ("cs1", "cs2", "cs3") else 0.0
    for k in [x for x in ["cl", "pc", "pc2", "edge"] if x in KS]:
        y = np.array(S[k][5]); t = (np.arange(len(y)) - la) * dt; m = (t >= -0.1 * TW[cid]) & (t <= TW[cid] * (2 if cid in ("cs4", "cs5") else 1))
        ax[1].plot(t[m], y[m] - sp, color=COL[k], lw=2.2 if k == "edge" else 1.6, ls="--" if k == "pc" else "-")
    ax[1].axhline(0, color="#444444", lw=1, ls=":")
    yd = [abs(np.array(S[k][5])[la:] - sp).max() for k in ("cl", "edge")]
    ax[1].set_ylim(-1.6 * max(yd), 1.6 * max(yd))
    ax[1].set_xlabel(f"time after the disturbance ({UNIT[cid]})"); ax[1].set_ylabel("deviation from setpoint" + YU[cid])
    ax[1].set_title("(b) disturbance", fontsize=11)
    h, l = ax[0].get_legend_handles_labels(); f.legend(h[::-1], l[::-1], loc="lower center", ncol=len(KS), fontsize=9 if len(KS) > 3 else 9.5)
    f.tight_layout(rect=(0, 0.08, 1, 1)); f.savefig(FIG + f"{cid}_responses.png", dpi=200, facecolor="white"); plt.close(f)
    # ---- bar chart: 4 tracking metrics + 2 disturbance metrics, 3 controllers
    mets = [("Overshoot (%)", 0, 0), (f"Settling time ({UNIT[cid]})", 0, 1), ("ISE", 0, 2), ("IAE", 0, 3),
            ("Peak deviation after disturbance" + YU[cid], 1, 0), ("IAE after disturbance", 1, 1)]
    f, axs = plt.subplots(1, 6, figsize=(13, 3.3))
    for ax, (name, which, j) in zip(axs, mets):
        vals, fails = [], []
        for k in KS:
            v = (S[k][0] if which == 0 else S[k][3])[j]; ok = S[k][1] if which == 0 else S[k][4]
            vals.append(v); fails.append(not ok)
        good = [v for v, fl in zip(vals, fails) if not fl]; top = max(good) * 1.35 if good else 1
        for i, (k, v, fl) in enumerate(zip(KS, vals, fails)):
            if fl:
                ax.bar(i, top * 0.92, color="white", edgecolor=COL[k], hatch="///", lw=1.2)
                ax.text(i, top * 0.95, "lost\ncontrol", ha="center", va="bottom", fontsize=7.5)
            else:
                ax.bar(i, v, color=COL[k], width=0.7)
                lbl = "not\nsettled" if (name.startswith("Settling") and v >= c.HOLD_STEPS * c.DT - 1e-9) else f"{v:.3g}"
                ax.text(i, v + top * 0.02, lbl, ha="center", va="bottom", fontsize=7.5)
        ax.set_ylim(0, top * 1.18); ax.set_xticks([]); ax.set_title(name, fontsize=9.5); ax.grid(axis="x", visible=False)
    hs = [plt.Rectangle((0, 0), 1, 1, color=COL[k]) for k in KS]
    f.legend(hs, [LAB[k] for k in KS], loc="lower center", ncol=len(KS), fontsize=9 if len(KS) > 3 else 9.5)
    f.tight_layout(rect=(0, 0.1, 1, 1)); f.savefig(FIG + f"{cid}_bars.png", dpi=200, facecolor="white"); plt.close(f)

# ---- computation time per decision: grouped bars
XL = ["CS1", "CS2", "CS3", "CS4", "CS5"]; x = np.arange(5)
f, ax = plt.subplots(figsize=(9, 4.2))
st = [0.5695] * 5; pcm = [E[c]["pc_compute_ms"]["median"] for c in IDS]; pcp = [E[c]["pc_compute_ms"]["p99"] for c in IDS]
pcx = [E[c]["pc_compute_ms"]["max"] for c in IDS]
b1 = ax.bar(x - 0.16, st, 0.3, color=COL["edge"], label="STM32F407 (measured on the board; CS5 estimated)")
b1[4].set_hatch("///"); b1[4].set_facecolor("white"); b1[4].set_edgecolor(COL["edge"])
ax.bar(x + 0.16, pcm, 0.3, color=COL["pc"], label="Normal computer, median of 3,000 calls")
for xi, v in zip(x, pcm): ax.text(xi + 0.16, v * 1.03, f"{v:.2f}", ha="center", fontsize=8)
for xi, v in zip(x, st): ax.text(xi - 0.16, v * 1.03, f"{v:.2f}", ha="center", fontsize=8)
ax.set_xticks(x); ax.set_xticklabels(XL); ax.set_ylabel("time per decision (ms)"); ax.grid(axis="x", visible=False)
ax.legend(fontsize=9, loc="upper right"); ax.set_ylim(0, 0.85)
f.tight_layout(); f.savefig(FIG + "compute_bars.png", dpi=200, facecolor="white"); plt.close(f)

# ---- loop latency as % of sample time: grouped bars (log)
jm = E["jitter_ms"]["median"]; dts = [E[c]["dt_s"] * 1000 for c in IDS]
le = [100 * 0.584 / d for d in dts]
lf = [100 * (2.0 + E[c]["pc_compute_ms"]["median"] + jm) / d for c, d in zip(IDS, dts)]
ls_ = [100 * (16.0 + E[c]["pc_compute_ms"]["median"] + jm) / d for c, d in zip(IDS, dts)]
f, ax = plt.subplots(figsize=(9, 4.2))
for off, vals, col, lab in [(-0.27, le, COL["edge"], "Edge (STM32), 0.58 ms"), (0, lf, "#c9c9c9", "Normal computer, USB 2 ms (best case)"),
                            (0.27, ls_, COL["pc"], "Normal computer, USB 16 ms (typical)")]:
    ax.bar(x + off, vals, 0.25, color=col, label=lab)
    for xi, v in zip(x, vals): ax.text(xi + off, v * 1.1, (f"{v:.0f}" if v >= 10 else f"{v:.2g}"), ha="center", fontsize=7.5)
ax.axhline(100, color="#444444", ls=":", lw=1); ax.text(-0.45, 120, "one full sample", fontsize=8.5)
ax.set_yscale("log"); ax.set_ylim(0.02, 1000); ax.set_xticks(x); ax.set_xticklabels(XL)
ax.set_ylabel("loop latency / sample time (%, log scale)"); ax.legend(fontsize=9, loc="upper left"); ax.grid(axis="x", visible=False)
f.tight_layout(); f.savefig(FIG + "latency_bars.png", dpi=200, facecolor="white"); plt.close(f)
print("ok")
