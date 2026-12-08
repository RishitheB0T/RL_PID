import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
plt.rcParams["font.family"] = "DejaVu Serif"
navy = "#1F3A5F"; acc = "#2E75B6"; lite = "#EAF1FB"; org = "#C55A11"; olite = "#FBE9DD"

# ---- methodology (two phases, six steps)
fig, ax = plt.subplots(figsize=(11, 3.9), dpi=220); ax.set_xlim(0, 11); ax.set_ylim(0, 3.9); ax.axis("off")
steps = [("1  Process modelling", "Five unstable processes\nand the PID loop"),
         ("2  RL agent design", "Observation, gain outputs\n(anchor mapping), reward"),
         ("3  Training", "PPO on random setpoints\nand random processes"),
         ("4  Evaluation", "Classical PID vs RL: step,\nload, noise, Monte Carlo"),
         ("5  Edge deployment", "Network and PID in C\non the STM32F407"),
         ("6  Edge vs computer", "Computation time, latency,\ntracking, disturbance")]
for i, (t, s) in enumerate(steps):
    r, c = divmod(i, 3); x = 0.2 + c * 3.65; y = 2.15 - r * 1.85
    hw = i >= 4
    ax.add_patch(FancyBboxPatch((x, y), 3.1, 1.35, boxstyle="round,pad=0.03,rounding_size=0.1",
                                fc=olite if hw else lite, ec=org if hw else navy, lw=1.4))
    ax.text(x + 0.15, y + 1.05, t, fontsize=12, fontweight="bold", color=org if hw else navy, va="center")
    ax.text(x + 0.15, y + 0.45, s, fontsize=10.5, color="#333333", va="center")
    if c < 2: ax.annotate("", xy=(x + 3.6, y + 0.67), xytext=(x + 3.12, y + 0.67), arrowprops=dict(arrowstyle="-|>", color=navy, lw=1.5))
ax.annotate("", xy=(0.2 + 1.55, 1.65), xytext=(0.2 + 2 * 3.65 + 1.55, 2.13),
            arrowprops=dict(arrowstyle="-|>", color=navy, lw=1.3, connectionstyle="arc3,rad=0.08"))
ax.text(0.2, 3.72, "Phase I: simulation", fontsize=12, color=navy, fontweight="bold")
ax.text(10.8, 0.05, "Phase II: hardware", fontsize=12, color=org, fontweight="bold", ha="right")
plt.tight_layout(); plt.savefig("figures/methodology5.png", facecolor="white"); plt.close()

# ---- edge vs PC architecture
fig, ax = plt.subplots(figsize=(11, 5.0), dpi=220); ax.set_xlim(0, 11); ax.set_ylim(0, 5.0); ax.axis("off")
def box(x, y, w, h, t, fc=lite, ec=navy, fs=10.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.03,rounding_size=0.1", fc=fc, ec=ec, lw=1.4))
    ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=fs, color=ec, fontweight="bold")
def arr(x1, y1, x2, y2, t=None, dy=0.13, c=navy):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", lw=1.4, color=c))
    if t: ax.text((x1 + x2) / 2, (y1 + y2) / 2 + dy, t, ha="center", fontsize=9.5, color=c)
ax.text(0.1, 4.75, "(a) Normal computer-based control", fontsize=12, fontweight="bold", color=org)
box(0.2, 3.0, 2.5, 1.2, "Process\nsensor + actuator", fc="#F3F3F3", ec="#444444")
box(3.6, 3.0, 2.3, 1.2, "USB serial link\n(2 – 16 ms)", fc=olite, ec=org)
box(6.8, 3.0, 3.9, 1.2, "Normal computer: Python + PyTorch\nRL agent + PID\n(OS timing jitter)", fc=olite, ec=org)
arr(2.7, 3.85, 3.6, 3.85, "y"); arr(5.9, 3.85, 6.8, 3.85, "y")
arr(6.8, 3.35, 5.9, 3.35, "u", dy=-0.3); arr(3.6, 3.35, 2.7, 3.35, "u", dy=-0.3)
ax.text(5.5, 2.65, "loop latency = link delay + computer calculation + OS jitter", ha="center", fontsize=10, color=org, style="italic")
ax.plot([0.1, 10.9], [2.35, 2.35], color="#BBBBBB", lw=1, ls="--")
ax.text(0.1, 2.05, "(b) Edge-deployed control", fontsize=12, fontweight="bold", color=navy)
box(0.2, 0.35, 2.5, 1.2, "Process\nsensor + actuator", fc="#F3F3F3", ec="#444444")
box(3.6, 0.35, 4.3, 1.2, "STM32F407, 168 MHz\nwith floating-point unit\nRL agent + PID in C,\npaced by a hardware timer", fc=lite, ec=navy)
box(8.7, 0.35, 2.0, 1.2, "Computer (optional)\nmonitoring only\nvia SWD", fc="#F7F7F7", ec="#777777", fs=9.5)
arr(2.7, 1.2, 3.6, 1.2, "y"); arr(3.6, 0.7, 2.7, 0.7, "u", dy=-0.3)
ax.annotate("", xy=(8.7, 0.95), xytext=(7.9, 0.95), arrowprops=dict(arrowstyle="<|-|>", lw=1.1, color="#777777", ls="--"))
ax.text(5.75, 0.05, "loop latency = on-chip computation only (≤ 0.6 ms)", ha="center", fontsize=10, color=navy, style="italic")
plt.tight_layout(); plt.savefig("figures/edge_vs_pc_arch.png", facecolor="white"); plt.close()
print("ok")
