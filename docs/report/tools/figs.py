# Redraws the two report figures that were cropped from slides: time frame and "times better".
# Numbers: the 2022 paper's agent and our 5-seed averages from results/cs1_targets.txt and results/cs3_targets.txt.
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon
plt.rcParams.update({"font.family": "Times New Roman", "font.size": 13})
NAVY, ORANGE, PEACH, LIGHT, GRID = "#1F3864", "#C55A11", "#F4B183", "#DCE6F2", "#D9D9D9"

# ---- time frame
fig, ax = plt.subplots(figsize=(11, 4.0), dpi=220)
months = ["Aug","Sep","Oct","Nov","Dec","Jan","Feb","Mar","Apr","May"]
x0 = 4.2
rows = [("Process modelling and RL agent design", [(0.0, 1.9, "c")]),
        ("Training, reward design and evaluation", [(1.0, 3.9, "c")]),
        ("Edge deployment on the microcontroller", [(2.6, 4.2, "c")]),
        ("Real-time validation on a laboratory process", [(5.0, 7.9, "p")]),
        ("Final analysis, report and presentation", [(8.0, 10.0, "p")])]
n = len(rows)
ax.set_xlim(0, x0 + 10); ax.set_ylim(-1.25, n + 1.45); ax.axis("off")
ax.add_patch(Rectangle((x0, n + 0.65), 5, 0.6, fc="#C9D7EA", ec="none"))
ax.add_patch(Rectangle((x0 + 5, n + 0.65), 5, 0.6, fc="#E7EDF6", ec="none"))
ax.text(x0 + 2.5, n + 0.95, "7th semester (2026)", ha="center", va="center", weight="bold", color=NAVY)
ax.text(x0 + 7.5, n + 0.95, "8th semester (2027)", ha="center", va="center", weight="bold", color=NAVY)
for i, m in enumerate(months):
    ax.text(x0 + i + 0.5, n + 0.25, m, ha="center", va="center", fontsize=12)
for r, (label, bars) in enumerate(rows):
    y = n - 0.5 - r
    if r % 2 == 0: ax.add_patch(Rectangle((0, y - 0.42), x0 + 10, 0.84, fc="#F2F5FA", ec="none"))
    ax.text(0.1, y, label, va="center", fontsize=12.5)
    for a, b, k in bars:
        ax.add_patch(Rectangle((x0 + a, y - 0.24), b - a, 0.48, fc=NAVY if k == "c" else PEACH, ec="none"))
for i in range(11):
    ax.plot([x0 + i] * 2, [0.05, n - 0.05], color="white", lw=0.8, zorder=0)
ye = -0.45
ax.text(0.1, ye, "Evaluations", va="center", weight="bold")
for xm, lab in [(2.5, "Mid-sem"), (4.1, "End-sem"), (7.5, "Mid-sem"), (9.7, "End-sem")]:
    cx = x0 + xm
    ax.add_patch(Polygon([[cx, ye + 0.22], [cx + 0.14, ye], [cx, ye - 0.22], [cx - 0.14, ye]], fc=ORANGE, ec="none"))
    ax.text(cx, ye - 0.45, lab, ha="center", va="center", fontsize=10.5)
ax.add_patch(Rectangle((x0 + 3.85, n + 1.0), 0.0, 0.0))
ax.add_patch(Rectangle((0.1, n + 0.78), 0.35, 0.35, fc=NAVY)); ax.text(0.55, n + 0.95, "Completed", va="center", fontsize=12)
ax.add_patch(Rectangle((1.9, n + 0.78), 0.35, 0.35, fc=PEACH)); ax.text(2.35, n + 0.95, "Planned", va="center", fontsize=12)
fig.tight_layout(); fig.savefig("figures/timeframe.png", facecolor="white"); plt.close(fig)

# ---- times better than the 2022 paper's agent
paper = {"CS1": [57.8, 1.70, 0.142, 0.266], "CS3": [99.7, 58.0, 11.266, 17.785]}
ours  = {"CS1": [19.4, 1.20, 0.112, 0.204], "CS3": [33.1, 6.2, 1.174, 1.727]}
labels = ["Overshoot", "Settling time", "ISE", "IAE"]
fig, ax = plt.subplots(figsize=(10, 4.2), dpi=220)
w = 0.36
for k, (case, col, name) in enumerate([("CS1", "#8FAADC", "Easy process (CS1)"), ("CS3", NAVY, "Hard process (CS3)")]):
    vals = [p / o for p, o in zip(paper[case], ours[case])]
    xs = [i + (k - 0.5) * w for i in range(4)]
    ax.bar(xs, vals, w * 0.92, color=col, label=name)
    for x, v in zip(xs, vals):
        ax.text(x, v + 0.15, f"{v:.1f}×", ha="center", va="bottom", fontsize=12, weight="bold", color="#222")
ax.axhline(1, color=ORANGE, ls="--", lw=1.2, label="1× = same as the paper")
ax.set_xticks(range(4), labels); ax.set_ylabel("Paper's value ÷ our value")
ax.set_ylim(0, 11.5)
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
ax.legend(frameon=False, loc="upper left")
fig.tight_layout(); fig.savefig("figures/times_better.png", facecolor="white"); plt.close(fig)
print("figures ok")
