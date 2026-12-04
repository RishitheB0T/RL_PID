# pendulum_stress.py : CS4 only - how well does each controller balance pendulums it was NOT tuned for?
# ---------------------------------------------------------------
# Usage:   .\run pendulum_stress.py          (a few minutes)
#
# Compares the best fixed PID and the best fixed 2-DOF PID (with setpoint weight b; both tuned on the
# nominal pendulum) with the improved_v6b agents (trained on the nominal pendulum), the improved_v6r
# agents (trained on randomly changed pendulums) and the improved_v7 agents (v6r + setpoint weight b).
#
# 1. ENVELOPE: a 7 x 7 grid of pole half-length 0.3 .. 0.75 m x cart mass 0.6 .. 2.0 kg (7 values each, incl. the nominal 0.5 m, 1.0 kg) (pole mass
#    0.1 kg), step test 0 -> 5 degrees in every cell. RL cell = mean ISE of its 5 seeds.
# 2. MONTE CARLO: 200 random pendulums, every parameter uniform in the TRAIN_PARAMS ranges of
#    cases/cs4.py, drawn with a fixed seed of their own (not the training draws). Draw i is run by
#    RL seed i mod 5. Reported: median and 90th-percentile ISE and overshoot, runs where the pole fell,
#    runs that never settled.
#
# Saves results/cs4_stress_test.txt and results/cs4_envelope.png.
# ---------------------------------------------------------------
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
from cases import load_case
from core.tools import (Printer, completed, find_agents, fixed, load_agent, load_fixed_gains,
                        results_path, run_test, score, version_of)

case = load_case("cs4")
LENGTHS = np.array([0.3, 0.375, 0.45, 0.5, 0.6, 0.675, 0.75])     # nominal 0.5
CART = np.array([0.6, 0.8, 1.0, 1.2, 1.4, 1.7, 2.0])            # nominal 1.0
N_DRAWS = 200
show = Printer()

g = load_fixed_gains("cs4")["best_fixed_pid"]
g2 = load_fixed_gains("cs4")["best_fixed_2dof"]
groups = {"Best fixed PID": [fixed(g["Kp"], g["tau_i"], g["tau_d"])],
          "Best fixed 2-DOF PID": [fixed(g2["Kp"], g2["tau_i"], g2["tau_d"], g2["b"])]}
for version in ("improved_v6b", "improved_v6r", "improved_v7", "improved_v7b"):
    agents = [load_agent(case, n) for n, _ in find_agents("cs4") if version_of(n) == version]
    if agents:
        groups[f"RL {version}"] = agents


def run(ctrl, params):
    """[ISE, overshoot %, fell?, never settled?] of one step test."""
    env, _ = run_test(case, ctrl, process_params=params)
    if not completed(env):
        return np.inf, np.inf, True, True
    m = score(env)
    return m[2], m[0], False, m[1] >= case.HOLD_STEPS * case.DT - 1e-9


# ===== 1. envelope =====
show(f"CS4 envelope: step test 0 -> {case.TEST_SETPOINT} degrees, pole half-length x cart mass "
     f"(pole mass {case.POLE_MASS} kg). ISE per cell (RL: mean of its seeds); 'fell' = the pole fell.")
grids = {}
for name, ctrls in groups.items():
    grid = np.zeros((len(CART), len(LENGTHS)))
    for i, M in enumerate(CART):
        for j, l in enumerate(LENGTHS):
            vals = [run(c, {"pole_half_length": l, "cart_mass": M})[0] for c in ctrls]
            grid[i, j] = np.mean(vals)
    grids[name] = grid
    show(f"\n{name}")
    show("cart kg \\ pole l m " + "".join(f"{l:8.3f}" for l in LENGTHS))
    for i, M in enumerate(CART):
        show(f"{M:18.2f} " + "".join(f"{v:8.3f}" if np.isfinite(v) else "    fell" for v in grid[i]))
base = grids["Best fixed PID"]
for name, grid in grids.items():
    if name != "Best fixed PID":
        both = np.isfinite(grid) & np.isfinite(base)
        show(f"\n{name}: lower ISE than the best fixed PID in {np.sum(grid[both] < base[both])} of {both.sum()} cells; "
             f"mean ISE ratio to it {np.mean(grid[both] / base[both]):.3f}")

# ===== 2. Monte Carlo =====
rng = np.random.default_rng(2026)
draws = [{k: float(rng.uniform(lo, hi)) for k, (lo, hi) in case.TRAIN_PARAMS.items()} for _ in range(N_DRAWS)]
show(f"\nCS4 Monte Carlo: {N_DRAWS} random pendulums from {case.TRAIN_PARAMS}")
show(f"{'Controller':22s} {'median ISE':>10s} {'90% ISE':>8s} {'median OS %':>11s} {'90% OS %':>9s} {'fell':>5s} {'never settled':>14s}")
for name, ctrls in groups.items():
    res = np.array([run(ctrls[i % len(ctrls)], p) for i, p in enumerate(draws)], dtype=float)
    ise, os_ = res[:, 0], res[:, 1]
    show(f"{name:22s} {np.median(ise):10.3f} {np.percentile(ise, 90):8.3f} {np.median(os_):11.1f} "
         f"{np.percentile(os_, 90):9.1f} {int(res[:, 2].sum()):5d} {int(res[:, 3].sum()):14d}")
show.save(results_path("cs4_stress_test.txt"))

# ===== plot: ISE ratio to the best fixed PID per cell =====
others = [n for n in grids if n != "Best fixed PID"]
fig, axes = plt.subplots(1, len(others), figsize=(5.2 * len(others), 4.4), squeeze=False)
for ax, name in zip(axes[0], others):
    ratio = grids[name] / base
    im = ax.imshow(ratio, origin="lower", cmap="RdBu_r", norm=LogNorm(vmin=0.4, vmax=2.5), aspect="auto")
    ax.set_xticks(range(len(LENGTHS)), [f"{l:.2f}" for l in LENGTHS])
    ax.set_yticks(range(len(CART)), [f"{m:.2f}" for m in CART])
    ax.set_xlabel("pole half-length (m)")
    ax.set_ylabel("cart mass (kg)")
    ax.set_title(f"{name}\nISE / best fixed PID (blue = better)")
    ax.plot(np.argmin(abs(LENGTHS - 0.5)), np.argmin(abs(CART - 1.0)), "k*", ms=12)   # nominal pendulum
    for i in range(len(CART)):
        for j in range(len(LENGTHS)):
            ax.text(j, i, f"{ratio[i, j]:.2f}", ha="center", va="center", fontsize=7)
fig.colorbar(im, ax=axes[0].tolist(), shrink=0.85)
fig.savefig(results_path("cs4_envelope.png"), dpi=150, bbox_inches="tight")
print("(plot saved to results/cs4_envelope.png)")
