"""Build the end-sem deck on the NIT Silchar UG EIE template.
Usage: python3 -I build.py <template.pptx> <figures_dir> <refdb.py> <out.pptx>
"""
import copy, sys, re, importlib.util
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.dml.color import RGBColor
from PIL import Image

TPL, FIG, REFDB, OUT = sys.argv[1:5]
spec = importlib.util.spec_from_file_location("refdb", REFDB)
refdb = importlib.util.module_from_spec(spec); spec.loader.exec_module(refdb)
REFS = refdb.REFS

TNR = "Times New Roman"
prs = Presentation(TPL)
tpl_slides = list(prs.slides)
title_slide, toc_slide = tpl_slides[1], tpl_slides[2]

# logo and slide-number element from the template's ToC slide
logo_pic = [s for s in toc_slide.shapes if s.shape_type == 13][0]
LOGO_BLOB = logo_pic.image.blob
import io
LOGO = io.BytesIO(LOGO_BLOB)
slnum_el = [s for s in toc_slide.shapes if s.is_placeholder and s.placeholder_format.idx == 12][0]._element

LAYOUT = prs.slide_layouts[1]  # Title and Content

# ---------- citations (IEEE, numbered by first appearance in the deck) ----------
order = []
def c(*keys):
    nums = []
    for k in keys:
        assert k in REFS, k
        if k not in order:
            order.append(k)
        nums.append(order.index(k) + 1)
    return "[" + "], [".join(str(n) for n in nums) + "]"

fig_no = [0]; tab_no = [0]

# ---------- helpers ----------
def runs_into(par, text, size, bold_all=False, color=None, italic=False):
    parts = re.split(r"(\*\*[^*]+\*\*)", text)
    for part in parts:
        if not part:
            continue
        b = part.startswith("**")
        r = par.add_run()
        r.text = part[2:-2] if b else part
        f = r.font
        f.name = TNR; f.size = Pt(size); f.bold = (b or bold_all)
        if italic: f.italic = True
        if color: f.color.rgb = RGBColor.from_string(color)

def new_slide(title, notes=None):
    s = prs.slides.add_slide(LAYOUT)
    t = s.shapes.title
    t.left, t.top, t.width, t.height = Inches(0.92), Inches(0.3), Inches(10.75), Inches(0.95)
    tf = t.text_frame; tf.clear(); tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.LEFT
    runs_into(p, title, 32)
    s.shapes.add_picture(io.BytesIO(LOGO_BLOB), Inches(11.84), Inches(0.19), Inches(1.15), Inches(1.14))
    s.shapes._spTree.append(copy.deepcopy(slnum_el))
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s

def body(s, items, x=0.92, y=1.4, w=11.5, h=5.4, size=22, space=6):
    """items: str or (level, str). Uses the layout's body placeholder so bullets come from the master."""
    ph = [p for p in s.placeholders if p.placeholder_format.idx == 1][0]
    ph.left, ph.top, ph.width, ph.height = Inches(x), Inches(y), Inches(w), Inches(h)
    tf = ph.text_frame; tf.clear(); tf.word_wrap = True
    bp = tf._txBody.find('{http://schemas.openxmlformats.org/drawingml/2006/main}bodyPr')
    for a in list(bp):  # no autofit: sizes are fixed by the college format
        bp.remove(a)
    first = True
    for it in items:
        lvl, txt = (it if isinstance(it, tuple) else (0, it))
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.level = lvl
        p.space_after = Pt(space)
        runs_into(p, txt, size if lvl == 0 else size - 2)
    return ph

def drop_body(s):
    return  # empty body placeholders are removed at the end

def _drop_empty_body(s):
    for p in list(s.placeholders):
        if p.placeholder_format.idx == 1 and not p.text_frame.text.strip():
            p._element.getparent().remove(p._element)

def textbox(s, x, y, w, h, text, size=20, align=PP_ALIGN.CENTER, bold=False, italic=False, color=None):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.05); tf.margin_top = tf.margin_bottom = Inches(0.02)
    lines = text if isinstance(text, list) else [text]
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        runs_into(p, ln, size, bold_all=bold, italic=italic, color=color)
    return tb

def figure(s, name, caption, x, y, w, h, cap_h=0.5):
    """fit image in box (x,y,w,h) keeping aspect; caption (TNR 20) right below it."""
    fig_no[0] += 1
    path = f"{FIG}/{name}"
    iw, ih = Image.open(path).size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    px = x + (w - pw) / 2
    s.shapes.add_picture(path, Inches(px), Inches(y), Inches(pw), Inches(ph))
    textbox(s, x - 0.3, y + ph + 0.05, w + 0.6, cap_h, f"Figure {fig_no[0]}. {caption}", size=20)
    return y + ph + 0.05 + cap_h

def table(s, caption, rows, x, y, colw, size=18, row_h=0.42, bold_rows=(), cap_size=20, cap_w=None):
    """caption (TNR 20) above the table, as the college format asks."""
    tab_no[0] += 1
    W = sum(colw)
    textbox(s, x, y, cap_w or W, 0.45, f"Table {tab_no[0]}. {caption}", size=cap_size)
    y += 0.5
    nr, nc = len(rows), len(rows[0])
    gt = s.shapes.add_table(nr, nc, Inches(x), Inches(y), Inches(W), Inches(row_h * nr))
    tbl = gt.table
    for j, cw in enumerate(colw):
        tbl.columns[j].width = Inches(cw)
    for i, row in enumerate(rows):
        tbl.rows[i].height = Inches(row_h)
        for j, val in enumerate(row):
            cell = tbl.cell(i, j)
            cell.margin_left = cell.margin_right = Inches(0.06)
            cell.margin_top = cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame; tf.clear(); tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
            runs_into(p, str(val), size, bold_all=(i == 0 or i in bold_rows))
    return gt

# =====================================================================
# 1. Title slide (template slide 2, edited in place)
# =====================================================================
TITLE = "Edge-Deployed Reinforcement Learning Based Tuning of PID Controller for Unstable Process"
names = ["Rishikesh Kallapally (2315007)", "Vivek Shankar (2315008)",
         "Manvendra Kushwaha (2315011)", "Ishita Shekhawat (2315012)"]
shp = {}
for sh in title_slide.shapes:
    if sh.has_text_frame:
        shp.setdefault(sh.name, []).append(sh)
t = title_slide.shapes.title
t.top, t.height = Inches(0.25), Inches(1.35)
r = t.text_frame.paragraphs[0].runs[0]; r.text = TITLE; r.font.size = Pt(36); r.font.bold = True
t.text_frame.word_wrap = True
sub = shp["Subtitle 2"]
names_box = [x for x in sub if x.text_frame.paragraphs[0].runs and x.text_frame.paragraphs[0].runs[0].text.startswith("By")][0]
guide_box = [x for x in sub if "guidance" in x.text_frame.text][0]
dept_box = [x for x in sub if "Fulfillment" in x.text_frame.text][0]
paras = names_box.text_frame.paragraphs
paras[0].runs[0].text = "By"; paras[0].runs[0].font.size = Pt(18)
# 4 names: reuse the three name paragraphs and clone one more
p3 = paras[3]._p
p4 = copy.deepcopy(p3); p3.addnext(p4)
paras = names_box.text_frame.paragraphs
for i, nm in enumerate(names):
    pr = paras[1 + i]
    pr.runs[0].text = nm; pr.runs[0].font.size = Pt(22)
    for extra in pr.runs[1:]:
        extra._r.getparent().remove(extra._r)
# drop the trailing empty paragraph
last = names_box.text_frame.paragraphs[-1]
if not last.text.strip():
    last._p.getparent().remove(last._p)
names_box.top, names_box.height = Inches(1.7), Inches(1.95)
gp = guide_box.text_frame.paragraphs
gp[0].runs[0].text = "Under the guidance of"; gp[0].runs[0].font.size = Pt(18)
gp[1].runs[0].text = "Dr. Shuprajhaa T."; gp[1].runs[0].font.size = Pt(22)
for extra in gp[1].runs[1:]:
    extra._r.getparent().remove(extra._r)
if not gp[-1].text.strip():
    gp[-1]._p.getparent().remove(gp[-1]._p)
guide_box.top, guide_box.height = Inches(3.75), Inches(0.85)
for sh in title_slide.shapes:
    if sh.shape_type == 13:
        sh.left, sh.top, sh.width, sh.height = Inches(6.17), Inches(4.7), Inches(1.0), Inches(0.99)
dp = dept_box.text_frame.paragraphs
dp[0].runs[0].text = "In Partial Fulfillment of the Fourth year UG Project Work"; dp[0].runs[0].font.size = Pt(18)
dp[1].runs[0].text = "Department of Electronics & Instrumentation Engineering"; dp[1].runs[0].font.size = Pt(24)
for extra in dp[1].runs[1:]:
    extra._r.getparent().remove(extra._r)
dp[2].runs[0].font.size = Pt(24)
dept_box.top, dept_box.height = Inches(5.75), Inches(1.4)
dept_box.left, dept_box.width = Inches(1.4), Inches(10.53)
names_box.left, names_box.width = Inches(1.65), Inches(10.03)
guide_box.left, guide_box.width = Inches(1.65), Inches(10.03)
title_slide.notes_slide.notes_text_frame.text = (
    "Good morning. We are Team Viper. Our project is about letting a small neural network re-tune a PID controller "
    "while it runs, for processes that are unstable on their own, and then running that controller on a cheap microcontroller.")

# =====================================================================
# 2. Table of contents (template slide 3, edited in place)
# =====================================================================
toc_slide.shapes.title.text_frame.paragraphs[0].runs[0].text = "Table of Contents"
tp = [sh for sh in toc_slide.placeholders if sh.placeholder_format.idx == 1][0]
tp.text_frame.paragraphs[0].runs[0].text = "Introduction"
toc_slide.notes_slide.notes_text_frame.text = "The talk follows the department format: from the problem, through our method and work, to the results."

# remove the "Time frame" line from the ToC (section removed from the report)
for p in list(tp.text_frame.paragraphs):
    if "Time frame" in p.text:
        p._p.getparent().remove(p._p)

# =====================================================================
# Introduction
# =====================================================================
s = new_slide("Introduction",
    "This project builds an RL agent that re-tunes a PID online for unstable processes and runs it on a low-cost microcontroller.")
body(s, [
    "**Problem:** a PID with fixed gains is a compromise; on an open-loop unstable process a poor choice can make the output run away",
    f"**Our idea:** a reinforcement learning agent, based on our guide's m-PPO method {c('shuprajhaa')}, re-chooses the PID gains every two samples while the process runs",
    "**What we did:**",
    (1, "Trained the agent with PPO on five unstable processes, from a first-order process to two nonlinear SIMO processes"),
    (1, "Deployed the trained agent in C on an STM32F407 microcontroller (edge device) beside the process"),
    (1, "Compared the proposed edge-deployed RL-PID with the same agent on a normal computer and with the classical PID"),
    "**Outcome:** lower overshoot and faster settling than the classical PID on all five processes, under 0.6 ms per decision on the chip",
], size=20)

# =====================================================================
# Literature survey
# =====================================================================
s = new_slide("Literature Survey (1/2): PID Tuning and RL for Control",
    "Classical rules give one fixed set of gains; RL can learn to change them, but results vary with the training seed.")
body(s, [
    f"**Classical PID:** gains from simple rules; mature, but tuned for one operating point {c('astrom')}",
    f"**Unstable processes:** a PID must first stabilise the loop; with time delay the stable gain range is narrow",
    (1, f"Optimal-criterion tuning for integral and unstable processes {c('visioli')}"),
    (1, f"Closed-form PI/PID rules for unstable processes with delay; our classical PID baseline {c('kaya')}"),
    (1, "Limit: one fixed gain set, a compromise between fast rise and low overshoot"),
    f"**RL for control:** learning control on the cart-and-pole benchmark {c('barto')}; PPO, a stable and simple policy-gradient method {c('schulman')}",
    f"Deep RL results change a lot with the random seed, so report several trained agents {c('henderson')}",
], size=21)

s = new_slide("Literature Survey (2/2): RL-PID Tuning and Edge",
    "Most RL-PID work uses stable processes or robots, compares with an unstated PID, and stops at simulation.")
body(s, [
    f"**RL-based PID tuning:**",
    (1, f"m-PPO tunes a PID online for open-loop unstable processes; starting point of this work {c('shuprajhaa')}"),
    (1, f"Deep actor–critic PID tuning for mobile robots {c('carlucho20')}; autonomous PID tuning in process control {c('dogru')}"),
    (1, f"PID as the RL policy, runs on a PLC {c('lawrence')}; stability-preserving RL tuning {c('lakhani')}"),
    f"**Edge and networked control:** network delay and jitter can destabilise a loop {c('zhang_ncs')}; edge computing cuts latency {c('shi_edge')}; neural networks on microcontrollers {c('tflm')}",
    "**Research gap:**",
    (1, "Unstable processes rarely studied with RL-PID"),
    (1, "Weak baselines: PID tuning often not stated"),
    (1, "Measured timing of a learned PID on a low-cost microcontroller, versus a normal computer, rarely reported"),
], size=21)

# =====================================================================
# Motivation and objectives
# =====================================================================
s = new_slide("Motivation and Objective",
    "Fixed gains cannot adapt, the gain must be real, and the controller must run where the process is.")
body(s, [
    "**Motivation:**",
    (1, "Fixed gains cannot adapt: a PID tuned for one point is a compromise elsewhere, and on an unstable process a poor compromise makes the output run away"),
    (1, "The improvement must be real: an RL agent must beat a properly tuned classical PID from published rules, over several trained agents"),
    (1, "The controller must run where the process is: on a normal computer the link adds delay and jitter to the loop; an edge device removes the link but has little memory and computing power"),
    "**Objectives:**",
    (1, "Design and train an RL agent, based on m-PPO, that re-tunes a PID online and tracks better than the classical PID on five unstable processes"),
    (1, "Deploy the trained agent on a low-cost STM32F407 microcontroller, running in real time with results identical to the simulation"),
    (1, "Compare the edge-deployed RL-PID with the computer-based RL-PID and the classical PID in computation time, loop latency, tracking and disturbance rejection"),
], size=20, space=4)

# =====================================================================
# Methodology
# =====================================================================
s = new_slide("Methodology",
    "Six steps from top to bottom: model, design the agent, train, evaluate, deploy on the chip, compare edge with computer.")
figure(s, "methodology_v.png", "Overall methodology", 0.9, 1.3, 3.9, 4.9)
body(s, [
    "Model each unstable process and its PID loop in simulation",
    "Design the agent: what it observes, how its outputs become gains, its reward",
    "Train with PPO on random setpoints",
    "Evaluate: step tests, disturbances, noise, changed processes, against the classical PID",
    "Convert to C and deploy on the STM32F407",
    "Compare edge-deployed and computer-based execution",
], x=5.3, y=1.5, w=7.4, h=5.0, size=20)

s = new_slide("Methodology: Control Loop and Observation",
    "The agent never drives the process directly; it only re-tunes the PID every two samples.")
end = figure(s, "loop_diagram.png", "Control loop with the RL agent re-tuning the PID every two samples", 0.9, 1.3, 7.0, 2.95, cap_h=0.8)
body(s, [
    "Every 2 samples the agent picks 3 sliders in [−1, 1] (4 on CS4, CS5: also b)",
    "Observation: setpoint r, output y(t), output y(t − 1)",
    "Inputs normalised by running mean and variance (VecNormalize), frozen after training",
], x=8.1, y=1.4, w=4.6, h=5.2, size=20)

s = new_slide("Methodology: Anchor Mapping, Reward and Our Changes",
    "The sliders move the gains around a good starting PID; the reward punishes error, overshoot and crashes.")
body(s, [
    "**Anchor mapping** around a starting PID (Kp₀, τi₀, τd₀) found by offline grid search:",
    (1, "Kp = Kp₀·2^a₁,  τi = τi₀·3^a₂,  τd = τd₀ + a₃·span,  b = (a₄ + 1)/2"),
    (1, "Sliders at 0 = the starting PID, so training only learns improvements"),
    "**Reward** per sample:",
    (1, "r = −min(10e² + 100·ov², 5000) + bonus"),
    (1, "bonus ≈ 2 − |e| while |e| ≤ 0.01, plus 1 per sample inside the 2 % band"),
    (1, "Run-away: −5000 for every remaining sample, so a crash is always the worst outcome"),
    "**Other changes to m-PPO:** exploration std 0.2; checkpoint chosen on validation tests; on SIMO processes a setpoint-weight output b and a random process in every episode",
], size=20)

s = new_slide("Methodology: Actor–Critic Neural Network",
    "Actor = the controller, deployed on the chip. Critic = the judge, used only while training.")
figure(s, "actor_critic.png", "Actor–critic structure of the agent (2 hidden layers of 64 tanh units each)", 0.9, 1.3, 7.6, 4.1, cap_h=0.8)
body(s, [
    "**Actor:** 3 inputs → 64 → 64 → 3 (or 4) slider means; about 4,600 numbers",
    "**Critic:** same hidden layers, one output: the expected future reward V(s)",
    "Exploration noise only in training; deployed actor is deterministic",
], x=8.7, y=1.4, w=4.1, h=5.3, size=20)

s = new_slide("Methodology: The PPO Algorithm",
    "PPO makes good actions more likely, but clips each update so the policy never moves too far at once.")
path = f"{FIG}/ppo_eq.png"; iw, ih = Image.open(path).size
ew = 6.6; eh = ew * ih / iw
s.shapes.add_picture(path, Inches(0.7), Inches(1.45), Inches(ew), Inches(eh))
body(s, [
    f"Actor πθ chooses the gain sliders; critic Vφ predicts future reward {c('schulman')}",
    "Advantage Â: how much better the action was than the critic expected (γ = 0.99, λ = 0.95)",
    "Ratio ρ: how far the new policy has moved from the old one",
    "Clip with ε = 0.2: no reward for moving an action's probability by more than 20 %, so training stays stable",
    "One iteration: collect 2,048 steps → compute Â → 10 epochs, mini-batches of 64 → repeat to 1 M steps",
], x=7.5, y=1.35, w=5.4, h=5.6, size=17, space=4)

s = new_slide("Methodology: PPO Training and Validation",
    "Collect 2,048 steps, update in 10 passes with clipping, repeat; keep the checkpoint that is best on separate validation tests.")
figure(s, "training_loop.png", "Training loop of the agent (PPO, Stable-Baselines3)", 0.9, 1.3, 6.4, 2.6)
body(s, [
    f"PPO {c('schulman')}, Stable-Baselines3 {c('raffin')}: lr 3×10⁻⁴, γ 0.99, 2048 steps, batch 64, 10 epochs",
    "1,000,000 steps; starting exploration std 0.2",
    "Every 50,000 steps: score on 3 validation step tests, keep the best",
    "5 seeds for CS1–CS4, 1 for CS5",
], x=7.5, y=1.4, w=5.3, h=5.3, size=20)
table(s, "Performance metrics (lower is better)", [
    ["Metric", "Definition"],
    ["Overshoot (OS)", "(peak − setpoint) / step × 100 %"],
    ["Settling time (tₛ)", "time to stay within ±2 %"],
    ["ISE / IAE", "Σe²·Δt / Σ|e|·Δt after the step"],
], 0.9, 4.55, [2.6, 3.9], size=16, row_h=0.38)

s = new_slide("Methodology: Edge Deployment of the RL Agent",
    "Only the actor and its input scaling go on the chip. The C code is checked against Python before it is trusted.")
figure(s, "edge_flow.png", "Deployment pipeline from the trained agent to the STM32F407 firmware", 0.9, 1.3, 11.5, 2.7, cap_h=0.5)
body(s, [
    "Export script writes a C header: actor weights, input scaling, anchor gains, process model",
    "Each sample: scale inputs → run actor every 2 samples → anchor mapping → PID → process",
    "STM32F407G-DISC1: Cortex-M4F with FPU, 168 MHz, 1 MB flash, 192 KB RAM; results read over the ST-LINK debug link (SWD)",
], y=4.6, h=2.3, size=20)

s = new_slide("Methodology: Edge versus Normal Computer",
    "The computer is faster per decision, but the link and the operating system add delay to the whole loop.")
figure(s, "edge_vs_pc_arch.png", "(a) Normal computer over a USB link, (b) edge-deployed on the STM32", 0.9, 1.3, 7.3, 3.4, cap_h=0.8)
body(s, [
    "Computer loop latency = USB link (16 ms typical, 2 ms best case; assumed) + measured compute + measured OS jitter",
    "Edge loop latency = 0.584 ms (measured on the chip)",
    "Each process simulated with these latencies",
], x=8.4, y=1.4, w=4.4, h=5.3, size=20)

# =====================================================================
# Work done
# =====================================================================
s = new_slide("Work Done: Processes and Controllers",
    "Five unstable processes of increasing difficulty; three controllers compared on each.")
body(s, [
    "**Five open-loop unstable processes** (model of each on its own slide):",
    (1, "CS1: first-order unstable process"),
    (1, "CS2: first-order unstable process with time delay"),
    (1, "CS3: first-order unstable lead–lag process"),
    (1, f"CS4: nonlinear second-order unstable SIMO process, translational {c('barto')}"),
    (1, f"CS5: nonlinear second-order unstable SIMO process, rotary {c('lee_chang')}"),
    "**Three controllers on each process:**",
    (1, "Classical PID: best published rule (CS1–CS3) or offline-tuned PID with b = 1 (CS4, CS5)"),
    (1, "Proposed edge-deployed RL-PID: agent on the STM32, 0.584 ms latency"),
    (1, "Computer-based RL-PID: same agent on a normal computer over a 16 ms USB link"),
], size=20)

PROCS = [
    ("cs1", "CS1: First-Order Unstable Process", "s",
     [["Classical PID", "26.2", "1.8", "0.131", "0.294", "0.0240", "0.0174"],
      ["Proposed edge-deployed RL-PID", "15.7", "0.9", "0.106", "0.164", "0.0210", "0.0092"],
      ["Computer-based RL-PID (16 ms)", "28.1", "0.9", "0.117", "0.185", "0.0243", "0.0092"]],
     ["Edge RL-PID better on all six measures: overshoot 26.2 → 15.7 %, settling time halved, ISE −19 %",
      "Also better under the disturbance: IAE after disturbance about half",
      "16 ms link costs overshoot (28.1 %) on this slow process"]),
    ("cs2", "CS2: First-Order Unstable Process with Time Delay", "s",
     [["Classical PID", "177.3", "10.4", "2.545", "2.956", "0.157", "0.209"],
      ["Proposed edge-deployed RL-PID", "83.5", "5.7", "1.215", "1.959", "0.161", "0.278"],
      ["Computer-based RL-PID (16 ms)", "89.9", "4.9", "1.243", "1.951", "0.167", "0.277"]],
     ["Proportional control is stable only for 1 < Kp < 3.3: a narrow window",
      "Edge RL-PID: overshoot 177 → 83 %, ISE −52 %; classical PID oscillates for ~10 s",
      "Classical PID recovers faster from the disturbance (IAE 0.209 vs 0.278)"]),
    ("cs3", "CS3: First-Order Unstable Lead–Lag Process", "samples",
     [["Classical PID", "134.3", "10", "3.196", "3.583", "0.0337", "0.0575"],
      ["Proposed edge-deployed RL-PID", "25.3", "7", "1.122", "1.712", "0.0373", "0.339"],
      ["Computer-based RL-PID (16 ms)", "29.7", "5", "1.133", "1.687", "0.0374", "0.339"]],
     ["Largest tracking gain: overshoot 134 → 25 %, ISE −65 %, IAE −52 %",
      "Classical PID removes a constant disturbance faster (IAE 0.058 vs 0.339)",
      "Sample time is 1 unit, so the 16 ms link hardly matters"]),
    ("cs4", "CS4: Nonlinear SIMO Process, Translational", "s",
     [["Classical PID", "16.9", "0.42", "1.830", "0.602", "0.0914", "0.0162"],
      ["Proposed edge-deployed RL-PID", "0.0", "0.34", "1.816", "0.620", "0.116", "0.278"],
      ["Computer-based RL-PID (16 ms)", "33.4", "> 4", "3.615", "2.642", "1.094", "1.899"]],
     ["Edge RL-PID reaches the 5° setpoint with no overshoot (vs 16.9 %); ISE set by the 10 N force limit",
      "16 ms link = 80 % of the sample: sustained oscillation, 2× ISE, 9× peak after disturbance",
      "200 random processes: median overshoot 7.4 % vs 25.0 %, lower ISE in all 49 grid cells"]),
    ("cs5", "CS5: Nonlinear SIMO Process, Rotary", "s",
     [["Classical PID", "29.7", "0.67", "0.206", "0.201", "0.691", "0.160"],
      ["Proposed edge-deployed RL-PID", "9.3", "0.37", "0.181", "0.125", "0.822", "0.278"],
      ["Computer-based RL-PID (2 ms)", "27.9", "> 1", "0.357", "0.410", "0.944", "0.278"]],
     ["Edge RL-PID: overshoot 29.7 → 9.3 %, settling 0.67 → 0.37 s, IAE −38 %",
      "16 ms link is longer than the 10 ms sample: the loop loses control; an agent retrained for 16 ms is ~11× worse in ISE and falls under the disturbance",
      "Even a best-case 2 ms link triples the overshoot and doubles the ISE"]),
]
for cid, ttl, tu, rows, notes in PROCS:
    s = new_slide(ttl, "Model, then the three controllers on this process; lower is better for every measure.")
    path = f"{FIG}/{cid}_eq.png"; iw, ih = Image.open(path).size
    eh = 0.72 if ih < 200 else (1.25 if cid == "cs4" else 1.05); ew = min(11.5, eh * iw / ih); eh = ew * ih / iw
    s.shapes.add_picture(path, Inches(0.9 + (11.5 - ew) / 2), Inches(1.25), Inches(ew), Inches(eh))
    fy = 1.25 + eh + 0.15
    end = figure(s, f"{cid}_bars.png", f"{cid.upper()}: the three controllers on each metric (step test and disturbance)", 0.7, fy, 11.9, 3.15 if eh < 1 else 2.75, cap_h=0.45)
    body(s, notes, y=end + 0.05, h=7.0 - end - 0.05, size=17, space=2)
    s.notes_slide.notes_text_frame.text = " ".join(notes)

# =====================================================================
# Results & discussion
# =====================================================================
s = new_slide("Results & Discussion: Servo Responses (CS1–CS3)",
    "Setpoint step: output and control input of the three controllers.")
figure(s, "servo_cs123.png", "Servo response to a setpoint step, CS1–CS3: output (top) and control input (bottom)", 0.6, 1.3, 12.1, 5.1, cap_h=0.45)
s.notes_slide.notes_text_frame.text = "The proposed RL-PID rises as fast as the classical PID with less overshoot; on CS2 and CS3 the classical PID oscillates and its control input swings much harder. With a 16 ms link the computer-based RL-PID is close to the edge one on these slower processes."

s = new_slide("Results & Discussion: Servo Responses (CS4, CS5)",
    "On the fast SIMO processes the link delay makes the computer-based loop oscillate.")
figure(s, "servo_cs45.png", "Servo response to a setpoint step, CS4 and CS5: output (top) and control input (bottom)", 1.6, 1.3, 10.1, 5.1, cap_h=0.45)
s.notes_slide.notes_text_frame.text = "On CS4 the edge RL-PID reaches 5 degrees with no overshoot while the 16 ms computer loop oscillates with the force switching between its limits. On CS5 the edge RL-PID settles fastest; even a best-case 2 ms link leaves a sustained oscillation."

s = new_slide("Results & Discussion: Edge Deployment on the STM32F407")
table(s, "On-chip start-up step tests", [
    ["Process", "On chip (OS / ISE)", "Python"],
    ["CS1", "15.1 % / 0.106", "same"],
    ["CS2", "83.2 % / 1.214", "same"],
    ["CS3", "25.1 % / 1.122", "same"],
    ["CS4", "0.0 % / 1.812", "same"],
], 0.9, 1.3, [1.4, 2.8, 1.3], size=16, row_h=0.4)
table(s, "Measured timing and size on the board", [
    ["Measurement", "Value"],
    ["One decision (4-agent firmware)", "555–584 µs"],
    ["CPU busy at real time", "22–26 %"],
    ["Slowest sample / lost samples", "1.1 ms / none"],
    ["Flash / RAM (4 agents)", "109 KB / 32 KB"],
], 7.0, 1.3, [3.7, 2.1], size=16, row_h=0.4, cap_w=5.8)
figure(s, "stm32_live_loop.png", "Live loop read from the chip over the debug link (CS1)", 4.2, 4.0, 4.6, 2.35, cap_h=0.5)

s = new_slide("Results & Discussion: Computation Time and Loop Latency",
    "The computer computes 3–5 times faster, but its loop latency is 4–28 times longer and on CS5 exceeds a whole sample.")
figure(s, "compute_bars.png", "Time per decision (median; CS5 STM32 estimated)", 0.6, 1.3, 6.0, 2.8, cap_h=0.5)
figure(s, "latency_bars.png", "Loop latency as a share of the sample time", 6.8, 1.3, 6.0, 2.8, cap_h=0.5)
body(s, [
    "STM32: 555–584 µs per decision, steady; at most 5.8 % of the shortest sample",
    "Computer loop: ≈ 2.3 ms (best-case USB) to 16.3 ms (typical); 81 % of a sample on CS4, 163 % on CS5",
], y=4.8, h=1.9, size=20)

s = new_slide("Results & Discussion: Online Gain Adaptation",
    "On every process the agent changes the gains most at the start of the response, then holds them.")
figure(s, "all_gains_wide.png", "Agent's gains divided by its starting gains during the setpoint step, CS1–CS5", 0.9, 1.25, 11.5, 4.5, cap_h=0.45)
body(s, [
    "Strongest changes at the start of each response, then held: CS1–CS3 mostly the integral time τi (up to 3×), CS4–CS5 small changes and b < 1; a gain schedule a fixed PID cannot do",
], y=6.35, h=0.75, size=17, space=2)
s.notes_slide.notes_text_frame.text = "CS1: integral time about twice its start at the step, then a third. CS2: long integral time while the delayed input arrives, derivative time lowered to damp oscillation. CS3: short burst of strong integral action, then the longest integral time (3x), overshoot 134 to 25 %. CS4 and CS5: small changes and setpoint weight below 1 to soften the first reaction."

# =====================================================================
# Conclusion and future scope
# =====================================================================
s = new_slide("Conclusion")
textbox(s, 0.9, 1.4, 11.5, 5.4, [
    "The proposed RL-PID re-tunes a PID online and tracks setpoints better than the classical PID on all five unstable processes: it lowers the overshoot on every process (for example 134 → 25 % on the lead–lag process and 16.9 → 0 % on the translational SIMO process) and settles 19–50 % faster. Its weakness is disturbance rejection on CS2–CS5, because the agents were trained only on setpoint changes.",
    "",
    "Four agents run together on a low-cost STM32F407 at 0.56–0.58 ms per decision and match the Python results exactly. A normal computer computes faster, but its loop latency over USB is 4–28 times longer, and on the fast SIMO processes the computer-based loop oscillates or loses control. Edge deployment keeps every process at its designed performance.",
], size=20, align=PP_ALIGN.JUSTIFY)

s = new_slide("Future Scope")
textbox(s, 0.9, 1.5, 11.5, 5.3, [
    "The edge-deployed controller can be tested on a real unstable laboratory plant instead of a simulated one, so that its behaviour, and the benefit of running at the edge, can be confirmed under real measurement noise and real communication links. Training the agent on a wider range of conditions, such as disturbances and changing process delays, could also improve how it handles disturbances.",
    "",
    "The method can be extended to more complex and multi-loop processes, and the trained networks can be made smaller and faster so that they fit even cheaper microcontrollers or industrial controllers. In the longer term, one low-cost edge device could tune and run several control loops of a plant at once.",
], size=20, align=PP_ALIGN.JUSTIFY)
# =====================================================================
# References (IEEE, numbered by first appearance in this deck)
# =====================================================================
def plain(ref):
    return ref.replace("*", "")
per = 8
chunks = [order[i:i + per] for i in range(0, len(order), per)]
for k, chunk in enumerate(chunks):
    s = new_slide("References" if k == 0 else "References (contd.)")
    drop_body(s)
    tb = s.shapes.add_textbox(Inches(0.75), Inches(1.35), Inches(11.9), Inches(5.55))
    tf = tb.text_frame; tf.word_wrap = True
    for i, key in enumerate(chunk):
        n = order.index(key) + 1
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(4)
        runs_into(p, f"[{n}]  {plain(REFS[key])}", 18)

s = new_slide("Thank You")
drop_body(s)
s.shapes.title._element.getparent().remove(s.shapes.title._element)
textbox(s, 0.9, 3.0, 11.5, 1.0, "Thank You", size=40, bold=True)
textbox(s, 0.9, 4.1, 11.5, 0.6, "Questions?", size=24)

# =====================================================================
# drop template slides that are not used (1 and 4–13), keep title + ToC
# =====================================================================
sldIdLst = prs.slides._sldIdLst
keep = {title_slide.slide_id, toc_slide.slide_id}
tpl_ids = {sl.slide_id for sl in tpl_slides}
for sld in list(sldIdLst):
    sid = int(sld.get("id"))
    if sid in tpl_ids and sid not in keep:
        prs.part.drop_rel(sld.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"))
        sldIdLst.remove(sld)

for sl in prs.slides:
    _drop_empty_body(sl)
prs.core_properties.title = TITLE
prs.core_properties.author = "Team Viper, NIT Silchar"
prs.save(OUT)
print("slides:", len(prs.slides), "refs:", len(order))
for i, k in enumerate(order, 1):
    print(i, k)
