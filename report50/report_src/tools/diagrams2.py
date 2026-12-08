import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle
plt.rcParams["font.family"] = "DejaVu Serif"
navy = "#1F3A5F"; lite = "#EAF1FB"; org = "#C55A11"; olite = "#FBE9DD"; grey = "#555555"

def box(ax, x, y, w, h, t, s=None, fc=lite, ec=navy, fs=12):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=ec, lw=1.4))
    if s:
        ax.text(x + w / 2, y + h * 0.66, t, ha="center", va="center", fontsize=fs, fontweight="bold", color=ec)
        ax.text(x + w / 2, y + h * 0.30, s, ha="center", va="center", fontsize=fs - 2, color="#333333")
    else:
        ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=fs, fontweight="bold", color=ec)

# ---- methodology: vertical, one block below another
steps = [("Process modelling", "five open-loop unstable processes and the PID loop"),
         ("RL agent design", "observation, gain outputs with anchor mapping, reward"),
         ("Training with PPO", "random setpoints and randomly changed processes"),
         ("Evaluation", "setpoint step, load disturbance, noise and model changes"),
         ("Edge deployment", "network and PID in C on the STM32F407 microcontroller"),
         ("Edge versus normal computer", "computation time, loop latency, tracking, disturbance")]
fig, ax = plt.subplots(figsize=(6.2, 8.4), dpi=220); ax.set_xlim(0, 6.2); ax.set_ylim(0, 8.4); ax.axis("off")
for i, (t, s) in enumerate(steps):
    y = 7.25 - i * 1.4
    box(ax, 0.4, y, 5.4, 1.0, t, s, fs=12.5)
    if i < len(steps) - 1:
        ax.annotate("", xy=(3.1, y - 0.38), xytext=(3.1, y - 0.02), arrowprops=dict(arrowstyle="-|>", color=navy, lw=1.6))
plt.tight_layout(); plt.savefig("figures/methodology_v.png", facecolor="white"); plt.close()

# ---- actor-critic network
fig, ax = plt.subplots(figsize=(11, 5.9), dpi=220); ax.set_xlim(0, 11); ax.set_ylim(-0.3, 5.6); ax.axis("off")
def layer(x, ys, col, r=0.13):
    for y in ys: ax.add_patch(Circle((x, y), r, fc=col, ec=navy, lw=1))
def connect(x1, ys1, x2, ys2):
    for a in ys1:
        for b in ys2: ax.plot([x1, x2], [a, b], color="#b8c4d6", lw=0.35, zorder=0)
inp = [2.3, 2.8, 3.3]
ax.text(0.15, 3.75, "Observation\n(normalised)", fontsize=10.5, fontweight="bold", color=navy)
for y, t in zip(inp, ["setpoint r", "output y(t)", "output y(t−1)"][::-1]): ax.text(0.15, y, t, va="center", fontsize=10)
xi = 1.65; layer(xi, inp, "#ffffff")
import numpy as np
def hidden(x0, yc, label, col):
    ys1 = list(np.linspace(yc - 0.95, yc + 0.95, 8))
    return ys1
for name, yc, col, outs, outlab in [("Actor (policy) network", 4.25, lite, 4, ["Kp slider a₁", "τi slider a₂", "τd slider a₃", "b slider a₄ (CS4, CS5)"]),
                                    ("Critic (value) network", 1.35, olite, 1, ["value V(s)"])]:
    h1 = list(np.linspace(yc - 0.9, yc + 0.9, 8)); x1, x2, xo = 3.6, 5.6, 7.6
    connect(xi, inp, x1, h1); connect(x1, h1, x2, h1)
    oy = list(np.linspace(yc - 0.45 * (outs - 1) / 1.5, yc + 0.45 * (outs - 1) / 1.5, outs)) if outs > 1 else [yc]
    connect(x2, h1, xo, oy)
    layer(x1, h1, col); layer(x2, h1, col); layer(xo, oy, "#ffffff")
    ax.text(x1, yc + 1.15, "64 tanh", ha="center", fontsize=9.5); ax.text(x2, yc + 1.15, "64 tanh", ha="center", fontsize=9.5)
    ax.text(4.6, yc - 1.25, name, ha="center", fontsize=11, fontweight="bold", color=navy if col == lite else org)
    for y, t in zip(oy[::-1], outlab): ax.text(xo + 0.3, y, t, va="center", fontsize=10)
ax.text(xi, 1.75, "3 inputs", ha="center", fontsize=9.5); ax.text(4.6, -0.25, "(8 of the 64 units of each hidden layer are drawn)", ha="center", fontsize=9, color=grey)
ax.annotate("", xy=(10.3, 4.25), xytext=(9.9, 4.25), arrowprops=dict(arrowstyle="-|>", color=navy))
ax.text(10.35, 4.25, "anchor\nmapping\n→ gains", va="center", fontsize=9.5, color=navy)
ax.text(9.3, 1.35, "used only during\ntraining (PPO)", va="center", fontsize=9.5, color=org)
plt.tight_layout(); plt.savefig("figures/actor_critic.png", facecolor="white"); plt.close()

# ---- edge deployment flow
fig, ax = plt.subplots(figsize=(11, 2.6), dpi=220); ax.set_xlim(0, 11); ax.set_ylim(0, 2.6); ax.axis("off")
items = [("Trained agent", "PyTorch network,\ninput scaling"), ("Export script", "weights and scaling\nto a C header"),
         ("C controller", "network, anchor\nmapping, PID"), ("Check against Python", "same step test,\nsame numbers"),
         ("STM32F407 firmware", "timer-paced loop,\nresults in RAM")]
for i, (t, s) in enumerate(items):
    x = 0.15 + i * 2.18
    box(ax, x, 0.5, 1.95, 1.6, t, s, fc=olite if i == 4 else lite, ec=org if i == 4 else navy, fs=10.5)
    if i < 4: ax.annotate("", xy=(x + 2.17, 1.3), xytext=(x + 1.97, 1.3), arrowprops=dict(arrowstyle="-|>", color=navy, lw=1.4))
plt.tight_layout(); plt.savefig("figures/edge_flow.png", facecolor="white"); plt.close()
print("ok")

# ---------- training loop (redrawn so every label fits inside its box)
from matplotlib.patches import FancyBboxPatch
fig, ax = plt.subplots(figsize=(10, 3.85), dpi=220); ax.set_xlim(0, 10); ax.set_ylim(0, 3.85); ax.axis("off")
def rbox(x, y, w, h, ec, fc, lw=1.6):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.12", ec=ec, fc=fc, lw=lw))
RED, BLU, GRY, YEL = "#C8562E", "#2F6DB5", "#8E9BB5", "#D8931F"
rbox(1.5, 3.12, 7.0, 0.58, YEL, "#FDF3E1")
ax.text(5.0, 3.41, "Repeat: collect 2,048 agent steps → update (10 passes)", ha="center", va="center", fontsize=10.5, color="#9A5D00", fontweight="bold")
rbox(0.1, 1.0, 3.25, 1.6, RED, "#FAECE6")
ax.text(1.72, 2.25, "Simulation environment", ha="center", fontsize=11.5, color=RED, fontweight="bold")
for i, t in enumerate(["Process + PID + reward", "3 random setpoints per episode", "Episode ends if |y| > 100"]):
    ax.text(1.72, 1.95 - 0.27 * i, t, ha="center", fontsize=9.5, color="#555555")
rbox(4.0, 1.85, 2.0, 1.1, GRY, "white")
ax.text(5.0, 2.62, "Normalisation", ha="center", fontsize=11.5, color="#1F3A5F", fontweight="bold")
ax.text(5.0, 2.33, "Scales inputs", ha="center", fontsize=9.5, color="#555555"); ax.text(5.0, 2.07, "and rewards", ha="center", fontsize=9.5, color="#555555")
rbox(6.6, 1.0, 3.3, 1.6, BLU, "#E8F0FA")
ax.text(8.25, 2.25, "PPO agent", ha="center", fontsize=11.5, color=BLU, fontweight="bold")
for i, t in enumerate(["Actor: selects Kp, τi, τd", "Critic: estimates future reward", "Clipped policy updates"]):
    ax.text(8.25, 1.95 - 0.27 * i, t, ha="center", fontsize=9.5, color="#555555")
kw = dict(arrowstyle="-|>", lw=1.6, color="#1F3A5F", mutation_scale=14)
ax.annotate("", xy=(4.0, 2.2), xytext=(3.38, 2.2), arrowprops=kw); ax.text(3.69, 2.3, "state,\nreward", ha="center", fontsize=8, color="#666666")
ax.annotate("", xy=(6.6, 2.4), xytext=(6.0, 2.4), arrowprops=kw); ax.text(6.3, 2.5, "scaled", ha="center", fontsize=8.5, color="#666666")
ax.plot([8.25, 8.25, 1.75], [1.0, 0.3, 0.3], color=BLU, lw=1.8)
ax.annotate("", xy=(1.75, 1.0), xytext=(1.75, 0.3), arrowprops=dict(arrowstyle="-|>", lw=1.8, color=BLU, mutation_scale=14))
ax.text(5.0, 0.42, "action: 3 values in [−1, 1]  →  Kp, τi, τd", ha="center", fontsize=10, color=BLU)
plt.savefig("figures/training_loop.png", facecolor="white", bbox_inches="tight", pad_inches=0.1); plt.close()
