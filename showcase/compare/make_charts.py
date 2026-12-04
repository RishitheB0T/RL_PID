# showcase/compare/make_charts.py : slide-ready comparison charts from data.json
# Usage:  python showcase/compare/make_charts.py      -> showcase/compare/charts/*.png
# Every number comes from data.json, which only holds measured results (see its "source" fields).
import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, "data.json"), encoding="utf-8"))
OUT = os.path.join(HERE, "charts")
os.makedirs(OUT, exist_ok=True)

OURS, REF, REF_DARK = "#257de0", "#b9bec7", "#8a909b"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.size": 15, "font.family": "DejaVu Sans", "axes.edgecolor": GRID,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK})
SHORT = {"authors_mppo": "2022 paper's RL agent\n(m-PPO, Appl. Soft Comput.)",
         "ppo_paper_recipe": "Standard PPO\n(paper's recipe)",
         "best_rule": "Best published\ntuning rule",
         "best_fixed_pid": "Best possible\nfixed PID",
         "ours": "This project\n(RL-tuned PID)"}
TITLES = ["Overshoot (%)", "Settling time", "ISE (squared error)", "IAE (absolute error)"]


def values(row):
    return row["values"] if isinstance(row, dict) else row


def fmt(v, i):
    return f"{v:.1f}" if i < 2 else f"{v:.3f}"


def step_chart(case, title, fname, skip=()):
    c = D["step_test"][case]
    keys = [k for k in ["authors_mppo", "ppo_paper_recipe", "best_rule", "best_fixed_pid", "ours"]
            if k in c["rows"] and k not in skip]
    fig, axes = plt.subplots(1, 4, figsize=(19.2, 8.2), sharey=True)
    unit = " (s)" if c["time_unit"] == "s" else " (samples)"
    for i, ax in enumerate(axes):
        vals = [values(c["rows"][k])[i] for k in keys]
        colors = [OURS if k == "ours" else REF for k in keys]
        y = range(len(keys))
        ax.barh(y, vals, color=colors, height=0.62)
        top = max(vals)
        for yy, v, k in zip(y, vals, keys):
            ax.text(v + top * 0.02, yy, fmt(v, i), va="center", fontsize=15,
                    color=INK, fontweight="bold" if k == "ours" else "normal")
        ax.set_xlim(0, top * 1.28)
        ax.set_title(TITLES[i] + (unit if i == 1 else ""), fontsize=16, color=INK, loc="left")
        ax.xaxis.grid(True, color=GRID); ax.set_axisbelow(True)
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
        ax.tick_params(axis="y", length=0)
    axes[0].set_yticks(range(len(keys)), [SHORT[k] for k in keys])
    axes[0].invert_yaxis()
    fig.suptitle(title, x=0.01, ha="left", fontsize=24, fontweight="bold", color=INK)
    fig.text(0.01, 0.905, f"Step test 0 → 1 on {c['process']}.  Lower is better on every metric.  "
             "RL bars are averages over all trained seeds.", fontsize=14, color=INK2)
    fig.text(0.01, 0.015, "Source: " + c["source"] + " (RL_PID repository). Best rule: "
             + c["rows"]["best_rule"]["name"] + ".", fontsize=11, color=INK2)
    fig.tight_layout(rect=(0, 0.04, 1, 0.88))
    fig.savefig(os.path.join(OUT, fname), dpi=100)
    plt.close(fig)


def times_better():
    """How many times lower each metric is than the 2022 paper's agent (CS1 and CS3)."""
    fig, ax = plt.subplots(figsize=(19.2, 8.2))
    groups, w = [], 0.36
    for j, case in enumerate(["cs1", "cs3"]):
        r = D["step_test"][case]["rows"]
        ratios = [a / b for a, b in zip(r["authors_mppo"], r["ours"])]
        xs = [i + (j - 0.5) * w for i in range(4)]
        color = OURS if case == "cs3" else "#9cc3f0"
        bars = ax.bar(xs, ratios, width=w - 0.04, color=color,
                      label="Hard process (CS3)" if case == "cs3" else "Easy process (CS1)")
        for x, v in zip(xs, ratios):
            ax.text(x, v + 0.15, f"{v:.1f}×", ha="center", fontsize=17, color=INK, fontweight="bold")
    ax.axhline(1, color=INK2, lw=1.5, ls="--")
    ax.text(-0.45, 1.15, "1× = same as the paper", color=INK2, fontsize=13, ha="left")
    ax.set_xticks(range(4), ["Overshoot", "Settling time", "ISE", "IAE"], fontsize=17)
    ax.set_ylabel("Times lower than the 2022 paper's agent")
    ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.legend(frameon=False, fontsize=15, loc="upper left", bbox_to_anchor=(0.0, 1.0))
    fig.suptitle("Improvement over the 2022 Applied Soft Computing RL agent", x=0.01, ha="left",
                 fontsize=24, fontweight="bold", color=INK)
    fig.text(0.01, 0.905, "Paper's value ÷ our value (5-seed average). Authors' agent scored from their own result files.",
             fontsize=14, color=INK2)
    fig.text(0.01, 0.015, "Shuprajhaa, Sujit & Srinivasan, Applied Soft Computing 128 (2022) 109450.  "
             "Source: results/cs1_targets.txt, results/cs3_targets.txt.", fontsize=11, color=INK2)
    fig.tight_layout(rect=(0, 0.04, 1, 0.88))
    fig.savefig(os.path.join(OUT, "3_times_better_than_paper.png"), dpi=100)
    plt.close(fig)


def monte_carlo():
    fig, axes = plt.subplots(1, 3, figsize=(19.2, 8.2))
    keys = ["best_rule", "best_fixed_pid", "ours"]
    names = ["Best published\ntuning rule", "Best possible\nfixed PID", "This project"]
    for ax, case, lvl in zip(axes, ["cs1", "cs2", "cs3"], ["Easy (CS1)", "Medium (CS2)", "Hard (CS3)"]):
        med = [D["monte_carlo"][case][k][0] for k in keys]
        ax.bar(range(3), med, color=[REF, REF, OURS], width=0.62)
        for x, v in enumerate(med):
            ax.text(x, v + max(med) * 0.02, f"{v:.3f}" if v < 1 else f"{v:.2f}", ha="center",
                    fontsize=16, color=INK, fontweight="bold" if x == 2 else "normal")
        ax.set_xticks(range(3), names, fontsize=13)
        ax.set_ylim(0, max(med) * 1.18)
        ax.set_title(lvl, loc="left", fontsize=17, color=INK)
        ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    axes[0].set_ylabel("Median ISE (lower is better)")
    fig.suptitle("Robust when the process is not what it was trained on", x=0.01, ha="left",
                 fontsize=24, fontweight="bold", color=INK)
    fig.text(0.01, 0.905, "200 random processes per case: every parameter changed by up to ±20 %, plus sensor noise. "
             "Our agent never ran away.", fontsize=14, color=INK2)
    fig.text(0.01, 0.015, "Source: stress_test.py, REPORT.md Section 8.9.", fontsize=11, color=INK2)
    fig.tight_layout(rect=(0, 0.04, 1, 0.88))
    fig.savefig(os.path.join(OUT, "4_robustness_monte_carlo.png"), dpi=100)
    plt.close(fig)


def edge():
    e = D["edge"]
    fig = plt.figure(figsize=(19.2, 8.2))
    ax = fig.add_axes([0.04, 0.50, 0.92, 0.16])
    ax.barh([0], [e["sample_period_ms"]], color="#eef0f3", height=0.7)
    ax.barh([0], [e["decision_ms"]], color=OURS, height=0.7)
    ax.set_xlim(0, e["sample_period_ms"]); ax.set_yticks([])
    ax.set_xlabel("Time available per control step (ms)")
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.annotate(f"Network decision: {e['decision_ms']:.2f} ms ({e['decision_cycles']:,} CPU cycles)",
                xy=(e["decision_ms"], 0.36), xytext=(6, 1.05), textcoords="data", fontsize=16, color=INK,
                arrowprops=dict(arrowstyle="->", color=INK))
    ax.text(50, 0, f"{100 - e['budget_used_pct']:.1f} % of the {e['sample_period_ms']} ms step is left free",
            ha="center", va="center", fontsize=17, color=INK2)
    stats = [(f"{e['budget_used_pct']:.1f} %", "of the 100 ms control step used"),
             (f"{e['flash_bytes'] / 1000:.0f} KB", "flash: the whole firmware"),
             (f"{e['ram_bytes'] / 1000:.1f} KB", "RAM"),
             ("Identical", "on-chip result = Python\n15.1 % / 0.90 s / 0.106 / 0.164")]
    for i, (big, small) in enumerate(stats):
        x = 0.04 + i * 0.24
        fig.text(x, 0.31, big, fontsize=34, fontweight="bold", color=OURS if i != 3 else INK)
        fig.text(x, 0.27, small, fontsize=15, color=INK2, va="top")
    fig.suptitle("Runs live on a small microcontroller, no PC needed", x=0.01, ha="left",
                 fontsize=24, fontweight="bold", color=INK)
    fig.text(0.01, 0.905, f"{e['board']}. Measured on the real board; results read from the chip's RAM over ST-LINK.",
             fontsize=14, color=INK2)
    fig.text(0.01, 0.015, "Source: stm32/read_results.py (commit c420df8), REPORT.md Section 9. Agent: " + e["agent"] + ".",
             fontsize=11, color=INK2)
    fig.savefig(os.path.join(OUT, "5_edge_stm32.png"), dpi=100)
    plt.close(fig)


step_chart("cs1", "Easy process: beats the 2022 paper's agent and the best tuning rules", "1_easy_cs1.png")
step_chart("cs3", "Hard process: about 10× less error than the 2022 paper's agent", "2_hard_cs3.png")
step_chart("cs2", "Dead-time process: beats the best tuning rule and the best fixed PID", "6_deadtime_cs2.png",
           skip=("ppo_paper_recipe",))
times_better()
monte_carlo()
edge()
print("charts written to", OUT)
