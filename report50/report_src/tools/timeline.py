import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "DejaVu Serif"
navy = "#1F3A5F"; band = "#C9D7EA"; stripe = "#F0F4F9"; dia = "#C55A11"
months = ["Aug", "Sep", "Oct", "Nov", "Dec"]
tasks = [("Process modelling and RL agent design", 0.0, 1.9),
         ("Training, reward design and evaluation", 1.0, 3.9),
         ("Edge deployment on the microcontroller", 2.6, 4.2),
         ("Edge vs normal computer study and report", 4.0, 5.0)]
fig, ax = plt.subplots(figsize=(11, 3.9), dpi=220)
ax.set_xlim(-4.2, 5.05); ax.set_ylim(-1.6, len(tasks) + 1.4); ax.axis("off")
ax.add_patch(plt.Rectangle((0, len(tasks) + 0.75), 5, 0.6, color=band, lw=0))
ax.text(2.5, len(tasks) + 1.05, "7th semester (August–December 2026)", ha="center", va="center", fontsize=13, fontweight="bold", color=navy)
for i, m in enumerate(months):
    ax.text(i + 0.5, len(tasks) + 0.35, m, ha="center", va="center", fontsize=12)
for k, (name, a, b) in enumerate(tasks):
    y = len(tasks) - 1 - k
    if k % 2 == 0: ax.add_patch(plt.Rectangle((-4.2, y - 0.42), 9.25, 0.84, color=stripe, lw=0))
    ax.text(-4.1, y, name, va="center", fontsize=12.5)
    ax.add_patch(plt.Rectangle((a, y - 0.24), b - a, 0.48, color=navy, lw=0))
ax.text(-4.1, -0.9, "Evaluations", va="center", fontsize=13, fontweight="bold")
for x, lab in [(2.5, "Mid-sem"), (4.1, "End-sem")]:
    ax.plot(x, -0.9, "D", ms=11, color=dia); ax.text(x, -1.4, lab, ha="center", fontsize=11)
plt.tight_layout(); plt.savefig("figures/timeframe.png", facecolor="white"); print("ok")
