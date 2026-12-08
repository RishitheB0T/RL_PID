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
    "A PID has three knobs set once. An unstable process runs away on its own, so poor knobs mean the output escapes.")
body(s, [
    f"A **PID controller** keeps an output (temperature, level, angle) at a wanted value, the setpoint, using three gains: Kp, Ki and Kd {c('astrom')}",
    "The gains are normally tuned once, for one operating point, and then left fixed",
    f"An **open-loop unstable process** runs away on its own if nobody acts on it; a poorly tuned PID lets the output escape {c('ogata')}",
    f"Published tuning rules for unstable processes give one fixed set of gains for one model {c('kaya')}",
    f"**Reinforcement learning (RL):** an agent learns by trial and error on a simulation, guided by a reward {c('sutton')}; our guide's m-PPO work showed it can re-tune a PID online for unstable processes {c('shuprajhaa')}",
], h=5.4)

s = new_slide("Introduction: Edge Deployment",
    "Edge = the controller runs on a small chip beside the plant, so no cable or operating system sits inside the loop.")
body(s, [
    f"**Edge computing:** compute next to where the data are produced, not on a distant computer {c('shi_edge')}",
    "For control, the edge device is a **microcontroller** beside the plant: it reads the sensor, computes the input and drives the actuator itself",
    f"No communication link in the loop, and a hardware timer keeps the sampling exact; link delay and jitter can destabilise a loop {c('zhang_ncs')}",
    "Cheap, small and low-power, but limited memory and speed, so the learned controller must be small",
    f"Small neural networks can run on microcontrollers {c('tflm')}; here the agent runs in C on an **STM32F407** (168 MHz)",
])

# =====================================================================
# Literature survey
# =====================================================================
s = new_slide("Literature Survey/Background Study",
    "Most RL-PID work uses stable processes or robots; only the m-PPO work targets unstable processes.")
body(s, [
    f"Shuprajhaa et al. 2022 {c('shuprajhaa')}: modified PPO (m-PPO) tunes a PID online for open-loop unstable processes; starting point of this project",
    f"Carlucho et al. 2017, 2020 {c('carlucho17', 'carlucho20')}: Q-learning and deep actor–critic RL tune PIDs of mobile robots in real time",
    f"Dogru et al. 2022 {c('dogru')}: RL for autonomous PID tuning in process control",
    f"Lawrence et al. 2022 {c('lawrence')}: the PID itself is the RL policy, implementable on a PLC",
    f"Lakhani et al. 2022 {c('lakhani')}: PID tuning that stays stable while the agent learns",
    f"Analytical tuning rules 2017 {c('kaya')}: closed-form PI/PID rules for unstable processes with delay (ISTE, IST²E)",
], size=20)

s = new_slide("Literature Survey: Benchmarks, Edge and Research Gap",
    "Three gaps: unstable processes are rare, comparisons are weak, and hardware timing is rarely measured.")
body(s, [
    f"Barto et al. 1983 {c('barto')} and Furuta et al. 1992 {c('furuta')}: translational and rotary unstable mechanical benchmarks",
    f"Zhang et al. 2001 {c('zhang_ncs')}: network delay and jitter can destabilise feedback; Shi et al. 2016 {c('shi_edge')}: edge computing cuts latency",
    "**Research gap:**",
    (1, "Unstable processes, where a bad gain ends the run, are rarely studied with RL"),
    (1, "RL is usually compared with a hand-tuned PID of unstated tuning"),
    (1, "Measured timing of a learned PID on a low-cost microcontroller, against a normal computer, is rarely reported"),
], size=20)

# =====================================================================
# Motivation and objectives
# =====================================================================
s = new_slide("Motivation and Objective",
    "Fixed gains cannot adapt; the gain must be real and explainable; the controller must run where the process is.")
body(s, [
    "**Fixed gains cannot adapt:** a PID tuned for one point is a compromise elsewhere; on an unstable process this can cost the whole run",
    "**The improvement must be real:** beat a properly tuned classical PID, over several trained agents, with a measured reason for every change",
    "**The controller must run where the process is:** on a normal computer, link delay and jitter enter the loop; an edge device removes them but has little memory",
])

s = new_slide("Objectives")
body(s, [
    "1. Design and train an RL agent, based on m-PPO, that re-tunes a PID online and tracks setpoints better than classical PID on five unstable processes, from a first-order process to two nonlinear SIMO processes",
    "2. Deploy the trained RL-tuned PID on a low-cost STM32F407 microcontroller, running in real time with results identical to the simulation",
    "3. Compare the proposed edge-deployed RL-PID with the computer-based RL-PID and the classical PID in computation time, loop latency, setpoint tracking and disturbance rejection",
], size=22, space=14)
for p in s.placeholders:
    if p.placeholder_format.idx == 1:
        pPr = None
        for para in p.text_frame.paragraphs:
            para._p.get_or_add_pPr().insert(0, para._p.makeelement('{http://schemas.openxmlformats.org/drawingml/2006/main}buNone', {}))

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

s = new_slide("Methodology: The PID Controller",
    "Error is setpoint minus output. P reacts to the error now, I to the past error, D to how fast the output moves.")
body(s, [
    "Discrete PID with setpoint weight b (b < 1 gives a two-degree-of-freedom PID):",
    (1, "u = Kp·(b·r − y) + Ki·Σe·Δt − Kd·Δy/Δt,   Ki = Kp/(τi + 0.01),   Kd = Kp·τd"),
    "Positional form: gains can change at any sample",
    "Derivative on the measurement: no kick when the setpoint jumps",
    "Anti-windup: integral clamped to the actuator range",
    "Output limits: ±100 (CS1–CS3), ±10 N (CS4), ±0.05 N·m (CS5)",
    "Works on arrays of gains: a 68,921-point grid search takes seconds",
], size=20)

s = new_slide("Methodology: Control Loop and Observation",
    "The agent never drives the process directly; it only re-tunes the PID every two samples.")
end = figure(s, "loop_diagram.png", "Control loop with the RL agent re-tuning the PID every two samples", 0.9, 1.3, 7.0, 2.95, cap_h=0.8)
body(s, [
    "Every 2 samples the agent picks 3 sliders in [−1, 1] (4 on CS4, CS5: also b)",
    "Observation: setpoint r, output y(t), output y(t − 1)",
    "Inputs normalised by running mean and variance (VecNormalize), frozen after training",
], x=8.1, y=1.4, w=4.6, h=5.2, size=20)

s = new_slide("Methodology: Anchor Mapping and Reward",
    "The sliders move the gains around a good starting PID; the reward punishes error, overshoot and crashes.")
body(s, [
    "**Anchor mapping** around a starting PID (Kp₀, τi₀, τd₀) found by offline grid search:",
    (1, "Kp = Kp₀·2^a₁,  τi = τi₀·3^a₂,  τd = τd₀ + a₃·span,  b = (a₄ + 1)/2"),
    (1, "Sliders at 0 = the starting PID, so training only learns improvements"),
    "**Reward** per sample:",
    (1, "r = −min(10e² + 100·ov², 5000) + bonus"),
    (1, "bonus ≈ 2 − |e| while |e| ≤ 0.01, plus 1 per sample inside the 2 % band"),
    (1, "Run-away: −5000 for every remaining sample, so a crash is always the worst outcome"),
], size=20)

s = new_slide("Methodology: Actor–Critic Neural Network",
    "Actor = the controller, deployed on the chip. Critic = the judge, used only while training.")
figure(s, "actor_critic.png", "Actor–critic structure of the agent (2 hidden layers of 64 tanh units each)", 0.9, 1.3, 7.6, 4.1, cap_h=0.8)
body(s, [
    "**Actor:** 3 inputs → 64 → 64 → 3 (or 4) slider means; about 4,600 numbers",
    "**Critic:** same hidden layers, one output: the expected future reward V(s)",
    "Exploration noise only in training; deployed actor is deterministic",
], x=8.7, y=1.4, w=4.1, h=5.3, size=20)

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

s = new_slide("Contributions: Modifications to m-PPO",
    "Each change has a measured reason; the framework of m-PPO is kept.")
body(s, [
    "**Anchor mapping:** outputs move the gains around a good starting PID; no hand-chosen ranges",
    "**Stronger error term + overshoot term:** the agent can tell good tracking from bad",
    "**Settling-band bonus:** +1 per sample inside the 2 % band",
    "**Worst-case crash penalty:** −5000 per remaining sample; crashing is never worth it",
    "**Small starting exploration (std 0.2)** and **checkpoint chosen on validation tests**",
    f"**SIMO processes:** setpoint weight b as a 4th output; random process in every episode {c('tobin')}",
], size=20)

# =====================================================================
# Work done
# =====================================================================
s = new_slide("Work Done: Processes and Controllers",
    "Five unstable processes of increasing difficulty; three controllers compared on each.")
table(s, "The five open-loop unstable processes", [
    ["Case", "Process class", "Model", "Sample"],
    ["CS1", "First-order unstable process", "1/(s − 1)", "0.1 s"],
    ["CS2", "First-order unstable process with time delay", "e^(−0.4s)/(s − 1)", "0.1 s"],
    ["CS3", "First-order unstable lead–lag process", "(0.77248s − 0.1727)/(3.1s − 1)", "1 unit"],
    ["CS4", "Nonlinear 2nd-order unstable SIMO, translational", f"cart and link {c('barto')}", "0.02 s"],
    ["CS5", "Nonlinear 2nd-order unstable SIMO, rotary", f"arm and link {c('lee_chang')}", "0.01 s"],
], 0.9, 1.35, [0.9, 5.6, 3.8, 1.2], size=16, row_h=0.42)
body(s, [
    "**Classical PID:** best published rule (CS1–CS3) or offline-tuned PID with b = 1 (CS4, CS5)",
    "**Proposed edge-deployed RL-PID:** agent on the STM32, 0.584 ms latency",
    "**Computer-based RL-PID:** same agent on a normal computer over a 16 ms USB link",
], y=4.6, h=2.2, size=20)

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
    s = new_slide(f"Work Done: {ttl}", "Three controllers on this process; lower is better for every measure.")
    table(s, f"{cid.upper()}: step-test and disturbance results",
          [["Controller", "OS (%)", f"tₛ ({tu})", "ISE", "IAE", "Peak after dist.", "IAE after dist."]] + rows,
          0.9, 1.3, [4.2, 1.15, 1.35, 1.1, 1.1, 1.6, 1.6], size=16, row_h=0.4)
    figure(s, f"{cid}_bars.png", f"{cid.upper()}: the three controllers on each metric", 0.9, 3.55, 11.5, 2.9, cap_h=0.5)
    s = new_slide(f"Work Done: {ttl} – Responses")
    figure(s, f"{cid}_responses.png", f"{cid.upper()}: (a) setpoint step, (b) disturbance step", 1.4, 1.3, 10.5, 3.55, cap_h=0.5)
    body(s, notes, y=5.4, h=1.6, size=18, space=2)

# =====================================================================
# Results & discussion
# =====================================================================
s = new_slide("Results & Discussion: Tracking and Disturbance",
    "Better setpoint tracking everywhere; the classical PID is better at removing a constant disturbance on CS2–CS5.")
body(s, [
    "**Setpoint tracking:** the edge RL-PID beats the classical PID on all five processes",
    (1, "Overshoot: 26.2→15.7 %, 177→83 %, 134→25 %, 16.9→0 %, 29.7→9.3 %"),
    (1, "Settling 19–50 % faster; ISE −19 to −65 % (first-order), −1 to −12 % (SIMO, actuator-limited)"),
    "**Disturbance rejection:** RL-PID better only on CS1",
    (1, "On CS2–CS5 the classical PID returns to the setpoint faster"),
    (1, "Reason: agents trained only on setpoint changes, never on disturbances"),
], size=20)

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

s = new_slide("Results & Discussion: Computation Time",
    "The computer is 3–5 times faster per decision, but both are far inside the sample time.")
figure(s, "compute_bars.png", "Time per decision: STM32 and normal computer (median of 3,000 calls); CS5 STM32 estimated", 1.6, 1.3, 9.6, 4.4, cap_h=0.8)
textbox(s, 0.9, 6.45, 11.6, 0.6, "Edge decision uses at most 5.8 % of the shortest sample; its timing is steady (555–584 µs)", size=20)

s = new_slide("Results & Discussion: Loop Latency",
    "Measured against each sample time, the computer loop spends up to 163 % of a sample waiting.")
figure(s, "latency_bars.png", "Loop latency as a share of each sample time (log scale)", 0.9, 1.3, 7.4, 3.45, cap_h=0.5)
body(s, [
    "Edge: ≈ 0.58 ms, at most 6 % of a sample",
    "Computer: ≈ 2.3 ms (best case) to 16.3 ms (typical)",
    "Typical link: 81 % of a sample on CS4, 163 % on CS5",
    "One OS wake-up 31.5 ms late in 3,000; the chip lost no sample",
], x=8.5, y=1.4, w=4.3, h=5.3, size=20)

s = new_slide("Results & Discussion: Online Gain Adaptation",
    "The agent changes mostly the integral time: weak integral while rising, strong near the setpoint.")
figure(s, "cs1_gains.png", "CS1: (a) output, (b) control input, (c) agent's gains divided by its starting gains", 0.9, 1.3, 11.5, 3.4, cap_h=0.5)
body(s, [
    "τi about 2× its start while the output rises (less overshoot), about ⅓ near the setpoint (fast removal of error)",
    "A gain schedule inside one response, which a fixed PID cannot do",
], y=5.35, h=1.6, size=20)

s = new_slide("Results & Discussion: Discussion and Limitations")
body(s, [
    "A small RL agent re-tuning a PID online tracks better than classical PID on all five unstable processes",
    "Simple choices made it work: crash = worst outcome, search around a good PID, small exploration, validation checkpoint",
    "Where the controller runs matters more than processor speed: fast SIMO processes need the edge loop",
    "**Limitations:** trained only on setpoint changes (slower disturbance recovery); CS5 one seed and board timing estimated; plants simulated on the chip; USB delays assumed",
], size=20)

# =====================================================================
# Conclusion and future scope
# =====================================================================
s = new_slide("Conclusion")
body(s, [
    "RL-PID lowers overshoot on every process (e.g. 134 → 25 % lead–lag, 16.9 → 0 % translational SIMO) and settles 19–50 % faster",
    "Same recipe works on both nonlinear SIMO processes; robust in 200-process Monte Carlo tests",
    "Classical PID still rejects disturbances faster on four of five processes",
    "Four agents run together on the STM32F407 (109 KB flash) at 0.56–0.58 ms per decision, matching Python exactly",
    "Edge loop latency is 4–28× lower than a computer over USB; on fast processes the computer loop oscillates or loses control",
], size=20)

s = new_slide("Future Scope")
body(s, [
    "Connect the STM32 to a real unstable laboratory plant and measure the link instead of assuming it",
    "Add disturbances, downward steps and a range of delays to training",
    "Setpoint weight b as a fourth output on CS1–CS3",
    "More seeds and on-board timing for CS5; a second loop for arm or carriage position",
    "Fixed-point or pruned networks for cheaper microcontrollers; several loops from one chip",
])
# =====================================================================
# References (IEEE, numbered by first appearance in this deck)
# =====================================================================
def plain(ref):
    return ref.replace("*", "")
per = 7
chunks = [order[i:i + per] for i in range(0, len(order), per)]
for k, chunk in enumerate(chunks):
    s = new_slide("References" if k == 0 else "References (contd.)")
    drop_body(s)
    tb = s.shapes.add_textbox(Inches(0.75), Inches(1.35), Inches(11.9), Inches(5.55))
    tf = tb.text_frame; tf.word_wrap = True
    for i, key in enumerate(chunk):
        n = order.index(key) + 1
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(6)
        runs_into(p, f"[{n}]  {plain(REFS[key])}", 20)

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
