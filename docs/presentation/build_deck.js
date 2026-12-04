// End-semester presentation, in the style of the mid-semester deck (v10).
// Every number comes from results/*.txt or docs/report (the end-semester report).
// Usage: node build_deck.js <path-to-pptxgenjs-module-dir>   -> EndSem_Presentation_RL_PID.pptx
const path = require("path");
const pptxgen = require(process.argv[2] ? path.join(process.argv[2], "pptxgenjs") : "pptxgenjs");
const ROOT = path.resolve(__dirname, "..", "..");
const FIG = (f) => path.join(ROOT, "docs", "report", "figures", f);
const RES = (f) => path.join(ROOT, "results", f);

const NAVY = "1F3864", BLUE = "4F81BD", ORANGE = "C55A11", PEACH = "FBE5D6", PANEL = "EEF3FA",
  ROW_A = "DCE6F2", ROW_B = "F2F6FB", INK = "1A1A1A", GREY = "595959", GREEN = "2E7D32", WHITE = "FFFFFF";
const FONT = "Times New Roman";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in, as the mid-semester deck
pres.title = "Edge-Deployed Reinforcement Learning Based Tuning of PID Control";
pres.author = "Team Viper";
pres.theme = { headFontFace: FONT, bodyFontFace: FONT };

pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: WHITE },
  objects: [
    { image: { path: FIG("nit_logo.png"), x: 12.25, y: 0.22, w: 0.8, h: 0.8 } },
    { placeholder: { options: { name: "title", type: "title", x: 0.55, y: 0.3, w: 11.4, h: 0.85, fontFace: FONT, fontSize: 30, color: INK, valign: "middle", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 12.45, y: 7.0, w: 0.6, h: 0.3, fontFace: FONT, fontSize: 11, color: "8C8C8C", align: "right" },
});
pres.defineSlideMaster({ title: "PLAIN", background: { color: WHITE }, objects: [] });

// ---------- helpers
const T = (s, title, notes) => { const sl = pres.addSlide({ masterName: "CONTENT" }); sl.addText(title, { placeholder: "title" }); if (notes) sl.addNotes(notes); return sl; };
function txt(sl, text, o) { sl.addText(text, Object.assign({ isTextBox: true, fontFace: FONT, fontSize: 16, color: INK, margin: 0, valign: "top" }, o)); }
function bullets(sl, items, o) {
  const runs = items.map((it, i) => {
    const t = typeof it === "string" ? [{ text: it }] : it;
    return t.map((r, j) => ({ text: r.text, options: Object.assign({ bullet: j === 0 ? { indent: 16 } : undefined, breakLine: j === t.length - 1 && i < items.length - 1, paraSpaceAfter: 8 }, r.options || {}) }));
  }).flat();
  sl.addText(runs, Object.assign({ isTextBox: true, fontFace: FONT, fontSize: 16, color: INK, margin: 0, valign: "top" }, o));
}
const B = (t) => ({ text: t, options: { bold: true } });
function circle(sl, x, y, d, n, fill) {
  sl.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill || NAVY }, line: { color: fill || NAVY } });
  sl.addText(String(n), { isTextBox: true, x, y, w: d, h: d, align: "center", valign: "middle", fontFace: FONT, fontSize: d > 0.5 ? 18 : 12, color: WHITE, bold: true, margin: 0 });
}
function panel(sl, x, y, w, h, fill) { sl.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: fill || PANEL }, line: { color: fill || PANEL } }); }
// numbered card: circle + bold title + body
function card(sl, x, y, w, h, n, title, body, o = {}) {
  panel(sl, x, y, w, h, o.fill);
  const d = 0.5;
  circle(sl, x + 0.2, y + 0.22, d, n, o.circle);
  txt(sl, title, { x: x + 0.85, y: y + 0.2, w: w - 1.0, h: 0.55, fontSize: 17, bold: true, color: o.titleColor || NAVY, valign: "middle" });
  txt(sl, body, { x: x + 0.85, y: y + 0.78, w: w - 1.0, h: h - 0.9, fontSize: 14, color: GREY });
}
function table(sl, rows, o) {
  const fs = o.fontSize || 14;
  const data = rows.map((r, ri) => r.map((c) => {
    const cell = typeof c === "object" && c !== null && c.text !== undefined ? c : { text: String(c) };
    const opts = Object.assign({ fontFace: FONT, fontSize: fs, color: ri === 0 ? WHITE : INK, bold: ri === 0,
      fill: { color: ri === 0 ? BLUE : (ri % 2 ? ROW_A : ROW_B) }, align: ri === 0 ? "center" : "left", valign: "middle",
      margin: o.margin || [3, 6, 3, 6] }, cell.options || {});
    return { text: cell.text, options: opts };
  }));
  sl.addTable(data, { x: o.x, y: o.y, w: o.w, colW: o.colW, rowH: o.rowH || 0.38, border: { type: "solid", pt: 1, color: WHITE }, autoPage: false });
}
const ours = (t) => ({ text: t, options: { bold: true, color: NAVY } });
function caption(sl, t, x, y, w) { txt(sl, t, { x, y, w, h: 0.35, fontSize: 13, align: "center", color: INK }); }
function img(sl, file, x, y, w, ar) { sl.addImage({ path: file, x, y, w, h: w / ar }); return w / ar; }
function arrow(sl, x1, y1, x2, y2, color) { sl.addShape(pres.shapes.LINE, { x: x1, y: y1, w: x2 - x1, h: y2 - y1, line: { color: color || GREY, width: 1.5, endArrowType: "triangle" } }); }
function stat(sl, x, y, w, big, small, color, size) {
  txt(sl, big, { x, y, w, h: 0.75, fontSize: size || 36, bold: true, color: color || NAVY });
  txt(sl, small, { x, y: y + 0.75, w, h: 0.6, fontSize: 13, color: GREY });
}
const chartBase = { catAxisLabelFontFace: FONT, valAxisLabelFontFace: FONT, dataLabelFontFace: FONT, titleFontFace: FONT, legendFontFace: FONT,
  catAxisLabelFontSize: 13, valAxisLabelFontSize: 11, dataLabelFontSize: 12, titleFontSize: 14, legendFontSize: 12,
  catAxisLabelColor: INK, valAxisLabelColor: GREY, titleColor: INK, dataLabelColor: INK,
  valGridLine: { color: "E3E3E3", size: 0.75 }, catGridLine: { style: "none" }, showTitle: true, showValue: true, dataLabelPosition: "outEnd" };

// =====================================================================================
// 1. Title
{
  const s = pres.addSlide({ masterName: "PLAIN" });
  txt(s, "Edge-Deployed Reinforcement Learning Based Tuning\nof PID Control", { x: 0.8, y: 0.45, w: 11.7, h: 1.25, fontSize: 32, align: "center", color: INK, valign: "middle" });
  txt(s, "End-Semester Evaluation · December 2026", { x: 0.8, y: 1.75, w: 11.7, h: 0.4, fontSize: 16, align: "center", color: ORANGE, italic: true });
  txt(s, "By (Team Viper)", { x: 0.8, y: 2.3, w: 11.7, h: 0.35, fontSize: 16, align: "center" });
  txt(s, "Rishikesh Kallapally (2315007)\nVivek Shankar (2315008)\nManvendra Kushwaha (2315011)\nIshita Shekhawat (2315012)",
    { x: 0.8, y: 2.65, w: 11.7, h: 1.25, fontSize: 17, bold: true, align: "center", paraSpaceAfter: 0 });
  txt(s, "Under the guidance of", { x: 0.8, y: 4.0, w: 11.7, h: 0.3, fontSize: 16, align: "center" });
  txt(s, "Dr. Shuprajhaa T.", { x: 0.8, y: 4.3, w: 11.7, h: 0.4, fontSize: 20, bold: true, align: "center" });
  s.addImage({ path: FIG("nit_logo.png"), x: 6.17, y: 4.8, w: 1.0, h: 1.0 });
  txt(s, "In Partial Fulfillment of the Fourth year UG Project Work", { x: 0.8, y: 5.95, w: 11.7, h: 0.3, fontSize: 15, align: "center" });
  txt(s, "Department of Electronics & Instrumentation Engineering\nNIT Silchar, Assam", { x: 0.8, y: 6.3, w: 11.7, h: 0.8, fontSize: 19, bold: true, align: "center" });
  s.addNotes("Good morning. We are Team Viper. Our project is edge-deployed reinforcement learning based tuning of PID control, under the guidance of Dr. Shuprajhaa T. At the mid-semester review we had a trained controller in simulation and C code checked on a PC. In this talk we show the complete work: the final training method, the results on three unstable processes and an inverted pendulum, and the controller running live on an STM32 microcontroller. The talk takes about 25 minutes, followed by a short live demonstration if time allows.");
}

// 2. Table of contents
{
  const s = T(null, "Table of Contents", "This is the outline. The first four sections recap the problem and the plan briefly, because they were covered at mid-semester. Most of the time goes to Work Done, which now runs from training all the way to the live board, and then limitations, future scope and the conclusion.");
  const items = ["Introduction", "Literature Survey/Background Study", "Motivation and Objective", "Methodology", "Work Done",
    "Limitations and Future Scope", "Conclusion", "Time Frame of the Project", "References"];
  items.forEach((t, i) => {
    const col = i < 5 ? 0 : 1, row = i < 5 ? i : i - 5;
    const x = 1.2 + col * 5.3, y = 1.6 + row * 0.95;
    circle(s, x, y, 0.55, i + 1);
    txt(s, t, { x: x + 0.8, y, w: 4.3, h: 0.55, fontSize: 19, valign: "middle" });
  });
}

// 3. Introduction
{
  const s = T(null, "Introduction", "A PID controller holds a process at its setpoint using three knobs. Choosing those knobs is the hard part, and for an unstable process a bad choice makes the output run away, like a stick falling off your hand. Reinforcement learning is a program that learns by trial and error from a reward. Our idea is to let an RL agent re-tune the PID knobs every fraction of a second while the process runs, and to run that agent on a small, cheap microcontroller placed next to the process, which is what edge deployment means.");
  bullets(s, [
    [B("PID controller: "), { text: "a simple rule that adjusts a machine's input to hold its output at a target, using three knobs Kp, τi and τd [1]" }],
    [B("The hard part "), { text: "is choosing the knob values. For an unstable process (one that runs away if left alone, like balancing a stick) wrong values mean a crash" }],
    [B("Reinforcement learning (RL): "), { text: "a program that learns by trial and error, guided by a score called the reward" }],
    [B("Our idea: "), { text: "an RL agent adjusts the PID knobs while the process runs, on a small microcontroller beside the process [2]" }],
  ], { x: 0.6, y: 1.45, w: 6.6, h: 5.3, fontSize: 18 });
  [["Edge device", "STM32F407 microcontroller beside the process"], ["RL agent", "A 4,611-number network that learns from a reward"], ["PID gains", "Kp, τi and τd re-chosen every two samples"]]
    .forEach(([a, b], i) => card(s, 7.7, 1.5 + i * 1.75, 5.0, 1.5, i + 1, a, b));
}

// 4. Literature survey
{
  const s = T(null, "Literature Survey/Background Study", "RL-based PID tuning has been applied to mobile robots, process control and stability-preserving tuning. The reference method of our project is reference 3, by Shuprajhaa, Sujit and Srinivasan, 2022, which uses a modified PPO agent for open-loop unstable processes. We reproduced that paper first and then improved on it. The gap we address: their agent still overshoots heavily, it is compared mainly with a classical PID rather than the best published rules or the best possible fixed PID, and robustness, dead time, a nonlinear process and an embedded implementation are not covered.");
  caption(s, "Table 1. Literature survey of RL-based PID tuning", 0.6, 1.35, 12.1);
  table(s, [["Ref.", "Method", "Application", "Key point"],
    ["[3] 2022", "Modified PPO", "Unstable processes", "Reference method of this work: reward shaping, early stopping"],
    ["[4] 2017", "Incremental Q-learning", "Mobile robot", "Real-time tuning of multiple PIDs on a real robot"],
    ["[5] 2020", "Deep RL (actor-critic)", "Mobile robots (MIMO)", "Self-adaptive PIDs, tested in simulation and real time"],
    ["[6] 2022", "Reinforcement learning", "Process control", "Autonomous tuning of PID gains"],
    ["[7] 2022", "Deep RL, PID as policy", "Physical process", "PID as the RL policy; implementable on a standard PLC"],
    ["[8] 2022", "Deterministic policy gradient", "PID tuning (simulation)", "Keeps the loop stable while learning"]],
    { x: 0.6, y: 1.75, w: 12.1, colW: [1.2, 3.0, 2.7, 5.2], rowH: 0.5, fontSize: 15 });
  panel(s, 0.6, 5.55, 12.1, 1.1, PEACH);
  txt(s, [B("Gap we address: "), { text: "the base paper's agent overshoots 57.8 % (easy process) and 99.7 % (hard process), is not compared with the best published rules or the best fixed PID, and robustness, dead time, a nonlinear process and a microcontroller implementation are not covered." }],
    { x: 0.85, y: 5.67, w: 11.6, h: 0.9, fontSize: 15, valign: "middle" });
}

// 5. Motivation and objective
{
  const s = T(null, "Motivation and Objective", "The motivation is unchanged from mid-semester. The objectives grew as the project progressed: reproduce the base paper, beat it and strong baselines on all four measures, extend to dead time and a nonlinear pendulum, test robustness, and run the result on a real microcontroller with identical numbers, plus a live demonstration. Every one of these objectives was met; the remaining weaknesses are listed later under limitations.");
  panel(s, 0.6, 1.45, 4.9, 5.3);
  txt(s, "Motivation", { x: 0.85, y: 1.6, w: 4.4, h: 0.45, fontSize: 20, bold: true, color: NAVY });
  bullets(s, ["Fixed PID knobs are chosen once and cannot adapt when the process changes",
    "Unstable processes are risky: one bad choice and the output runs away",
    "A learned controller must be small enough for a low-cost chip"], { x: 0.85, y: 2.2, w: 4.4, h: 4.3, fontSize: 16 });
  panel(s, 5.8, 1.45, 6.9, 5.3);
  txt(s, "Objective", { x: 6.05, y: 1.6, w: 6.4, h: 0.45, fontSize: 20, bold: true, color: NAVY });
  const obj = [["Reproduce the base paper's RL-tuned PID on G(s) = 1/(s − 1)"], ["Beat its agent and the best classical tuning on overshoot, settling time, ISE and IAE"],
    ["One method for an easy, a medium (dead time) and a hard unstable process, plus an inverted pendulum"],
    ["Stress-test it: noise, process changes, 200 random processes"], ["Run the trained controller on an STM32F407 with results identical to Python"],
    ["Show it live: a web page that drives the real board"]];
  obj.forEach(([t], i) => {
    s.addText("✓", { isTextBox: true, x: 6.05, y: 2.2 + i * 0.72, w: 0.3, h: 0.4, fontFace: FONT, fontSize: 16, color: GREEN, bold: true, margin: 0 });
    txt(s, t, { x: 6.4, y: 2.2 + i * 0.72, w: 6.1, h: 0.65, fontSize: 16 });
  });
}

// 6. Methodology
{
  const s = T(null, "Methodology", "The method has two phases. Phase one is design in simulation: modelling the processes, designing the agent's inputs, outputs and reward, training with PPO, and evaluating. Phase two is edge deployment and real-time validation. At mid-semester boxes five and six were still planned. Now edge deployment is complete and the controller runs in real time on the board. What remains for the eighth semester is connecting a physical laboratory process instead of the simulated one on the chip.");
  bullets(s, ["Two phases: design in simulation, then edge deployment and real-time validation"], { x: 0.6, y: 1.4, w: 12, h: 0.4, fontSize: 17 });
  txt(s, "Phase I (simulation)", { x: 0.6, y: 1.95, w: 4, h: 0.35, fontSize: 15, bold: true, color: NAVY });
  const boxes = [["Process modelling", "Four unstable processes and the PID loop in simulation"], ["RL agent design", "Inputs, gain outputs and reward"], ["Training", "PPO with random setpoints, 1,000,000 steps, 5 seeds"],
    ["Evaluation", "Step tests, noise, process changes, 200 random processes"], ["Edge deployment", "Network and PID in C on the STM32F407; identical to Python"], ["Real-time validation", "Real-time loop on the chip, live from the browser"]];
  boxes.forEach(([a, b], i) => {
    const r = Math.floor(i / 3), c = i % 3, x = 0.6 + c * 4.2, y = 2.4 + r * 2.05;
    card(s, x, y, 3.7, 1.7, i + 1, a, b, i >= 4 ? { fill: PEACH, circle: ORANGE, titleColor: ORANGE } : {});
    if (c < 2) arrow(s, x + 3.75, y + 0.85, x + 4.15, y + 0.85);
    txt(s, "✓ done", { x: x + 2.75, y: y + 1.35, w: 0.85, h: 0.3, fontSize: 12, color: GREEN, bold: true, align: "right" });
  });
  txt(s, "Phase II (hardware)", { x: 9.0, y: 6.2, w: 3.7, h: 0.35, fontSize: 15, bold: true, color: ORANGE, align: "right" });
  txt(s, "A physical laboratory process in place of the simulated one is planned for the 8th semester", { x: 0.6, y: 6.6, w: 12.1, h: 0.35, fontSize: 13, color: GREY, italic: true });
}

// 7. Progress since mid-semester
{
  const s = T(null, "Work Done: Progress Since the Mid-Semester Review", "Here is what is new since mid-semester. At mid-semester the final method existed and the C code had been checked against Python on a PC. Since then we added a fourth, nonlinear case study, the inverted pendulum, which took four training rounds. We ran the C code on the real STM32 board, solved a hardware problem with the serial port by reading results over the debug cable, put all four agents on one chip, and built a web page that drives the real board live. Everything is checked by automatic tests.");
  panel(s, 0.6, 1.45, 3.4, 5.3);
  txt(s, "At mid-semester", { x: 0.85, y: 1.6, w: 3.0, h: 0.4, fontSize: 18, bold: true, color: NAVY });
  bullets(s, ["Final method improved_v6b on three processes", "Robustness and random-process tests", "C code checked against Python on a PC", "Next step: run it on the board"],
    { x: 0.85, y: 2.15, w: 3.0, h: 4.4, fontSize: 15, color: GREY });
  arrow(s, 4.1, 4.1, 4.5, 4.1, NAVY);
  const cards = [["Inverted pendulum", "Fourth, nonlinear case study; 4 training rounds; agent also picks the setpoint weight b"],
    ["On the real board", "C controller on the STM32F407: same step test as Python, 0.49 ms per decision"],
    ["Debug-cable link", "Board's serial port not wired; results and live data read over ST-LINK (SWD)"],
    ["Four agents, one chip", "All four agents and processes on the board, switchable instantly"],
    ["Live web page", "Browser drives the real board: setpoints, kicks, RL against fixed PID"],
    ["Checked end to end", "Python = C = browser = chip, sample by sample; 35 automatic tests"]];
  cards.forEach(([a, b], i) => { const r = Math.floor(i / 2), c = i % 2; card(s, 4.6 + c * 4.1, 1.45 + r * 1.8, 3.95, 1.6, i + 1, a, b); });
}

// 8. How the controller works and learns
{
  const s = T(null, "Work Done: How the Controller Works and Learns", "On the left is the control loop. The PID computes the control input from the error. Every two samples the agent looks at the setpoint and the last two outputs and picks three sliders that become Kp, tau i and tau d. On the right is training: the simulated process with its PID gives states and rewards, these are normalised and passed to the PPO agent, whose actor picks the gains and whose critic estimates future reward. After every 2,048 steps the network is updated. The network is small: 4,611 numbers, three inputs, two hidden layers of 64, three outputs.");
  const h1 = img(s, FIG("control_loop.png"), 0.6, 1.5, 6.0, 2097 / 1091);
  caption(s, "Figure 1. Control loop with the RL agent", 0.6, 1.55 + h1, 6.0);
  const h2 = img(s, FIG("training_loop.png"), 6.95, 1.85, 5.8, 2200 / 847);
  caption(s, "Figure 2. Training loop of the agent", 6.95, 1.9 + h2, 5.8);
  bullets(s, [[B("PID: "), { text: "u = Kp(b·r − y) + Ki Σe·Δt − Kd·Δy/Δt, with Ki = Kp/(τi + 0.01), Kd = Kp·τd" }],
    [B("Agent: "), { text: "sees the setpoint and the last two outputs; picks Kp, τi, τd every 2 samples" }],
    [B("Learning: "), { text: "PPO [10] from Stable-Baselines3 [11]; network 3 → 64 → 64 → 3, only 4,611 numbers" }]],
    { x: 0.6, y: 5.35, w: 12.1, h: 1.5, fontSize: 16 });
}

// 9. Four test processes
{
  const s = T(null, "Work Done: Four Test Processes", "We used four processes of increasing difficulty. CS1 and CS3 are the base paper's own case studies, so we can compare directly with the authors' agent. CS2 is CS1 plus 0.4 seconds of dead time; with dead time a proportional controller is only stable for Kp between 1 and 3.3, compared with up to about 20 for CS1. CS4, new since mid-semester, is the inverted pendulum on a cart, using the standard cart-pole benchmark numbers. It is nonlinear, simulated with one Runge-Kutta step per sample, and a small tilt grows by a factor e every quarter second.");
  caption(s, "Table 2. The four processes, from easy to nonlinear", 0.6, 1.35, 12.1);
  table(s, [["Case", "Process", "Sample time", "What makes it hard"],
    ["CS1 (easy)", "G(s) = 1/(s − 1)", "0.1 s", "One unstable pole; the base paper's case study 1"],
    ["CS2 (medium)", "G(s) = e^(−0.4s)/(s − 1)", "0.1 s", "Same pole plus 0.4 s dead time: only 1 < Kp < 3.3 is stable"],
    ["CS3 (hard)", "G(s) = (0.77248s − 0.1727)/(3.1s − 1)", "1 unit", "Small gain, coarse sampling; the base paper's hardest case"],
    ["CS4 (new)", "Inverted pendulum on a cart", "0.02 s", "Nonlinear; tilt grows ×e every 0.25 s; force limited to ±10 N"]],
    { x: 0.6, y: 1.75, w: 12.1, colW: [1.7, 4.2, 1.5, 4.7], rowH: 0.55, fontSize: 15 });
  const cards = [["Exact discrete models", "CS1–CS3: y[k+1] = A·y[k] + B·u[k−d], zero integration error, same as the authors' code"],
    ["Pendulum physics", "Cart-pole benchmark (M = 1 kg, m = 0.1 kg, l = 0.5 m); one RK4 step per sample"],
    ["One test for all", "Step from 0 to 1 (pendulum: 0 to 5°), scored on overshoot, settling, ISE, IAE"]];
  cards.forEach(([a, b], i) => card(s, 0.6 + i * 4.12, 4.85, 3.85, 1.85, i + 1, a, b));
}

// 10. Baselines and targets
{
  const s = T(null, "Work Done: Fair Opponents and Targets Fixed Before Training", "Beating a weak controller proves little, so we compared with the strongest fair opponents we could find, and wrote the pass or fail targets down before training. Target A: beat every published tuning rule for unstable processes, Kaya 2017, on all four measures, taking the best value of the four rules per measure. Target B: beat the authors' trained agent on all four. Target C: beat the best possible fixed PID, found by simulating 68,921 gain combinations on the test itself, on ISE and IAE. We also limited ourselves to three training rounds so we could not slowly tune the method to the test.");
  const cards = [["A. Published rules", "Every Kaya (2017) PI/PID rule for unstable processes [12], best value per measure"],
    ["B. Authors' agent", "The 2022 paper's trained agent, scored from the authors' own result files"],
    ["C. Best fixed PID", "Grid search over 68,921 gain sets on the very test it is scored on"]];
  cards.forEach(([a, b], i) => card(s, 0.6 + i * 4.12, 1.45, 3.85, 1.75, i + 1, a, b));
  caption(s, "Table 3. Targets fixed before training (overshoot / settling / ISE / IAE; lower is better)", 0.6, 3.45, 12.1);
  table(s, [["Process", "A. Best rule value per measure", "B. Authors' agent", "C. Best fixed PID (ISE / IAE)"],
    ["CS1", "25.9 % / 1.40 s / 0.131 / 0.288", "57.8 % / 1.70 s / 0.142 / 0.266", "0.122 / 0.310"],
    ["CS2", "171.4 % / 10.40 s / 2.531 / 2.935", "–", "1.933 / 2.678"],
    ["CS3", "134.4 % / 10.0 / 3.210 / 3.609", "99.7 % / 58.0 / 11.266 / 17.785", "1.844 / 3.179"]],
    { x: 0.6, y: 3.85, w: 12.1, colW: [1.4, 4.0, 3.8, 2.9], rowH: 0.48, fontSize: 15 });
  bullets(s, ["At most three training rounds, decided in advance, so the method is not slowly tuned to the test"], { x: 0.6, y: 6.05, w: 12.1, h: 0.5, fontSize: 16 });
}

// 11. Improving step by step
{
  const s = T(null, "Work Done: Improving the Agent Step by Step", "Each change came from a measured problem. Reproducing the paper gave 55.4 percent overshoot, close to the authors' 57.8. A larger error penalty made one seed learn to crash on purpose, because crashing was cheaper than tracking; charging the worst penalty for every remaining step closed that loophole. A fixed-gain check showed where good PIDs exist, and narrowing tau i gave improved v4n2, which beat the authors on all four measures. On CS2 every one of those versions failed, because their gain ranges contain no stable PID for a dead-time process. Version 6 anchored the gains on the best fixed PID; round one failed because exploration was too large, and v6b with smaller exploration met every target.");
  caption(s, "Table 4. Problems met during training and how each was solved (CS1, average of 3 seeds unless stated)", 0.6, 1.35, 12.1);
  table(s, [["Version", "What we saw", "What we did", "Result"],
    ["paper", "Reproduce the 2022 paper", "Authors' reward, ranges and 500,000 steps", "55.4 % / 2.23 s / 0.143 / 0.291"],
    ["improved", "Overshoot cost the agent almost nothing", "Error penalty 1,000 times larger", "One seed learned to crash on purpose"],
    ["improved_v2", "Crashing was cheaper than tracking", "Crash costs the worst penalty for every remaining step", "No seed crashes; slow (3.43 s)"],
    ["improved_v4n2", "Agents pinned τi at its upper limit", "Overshoot penalty; τi range from a fixed-gain check", ours("32.0 % / 1.37 s / 0.127 / 0.256: beats the authors")],
    ["improved_v5", "CS1 ranges hold no stable PID for CS2", "Gain ranges chosen per process", "First working CS2 agent"],
    ["improved_v6", "Hand-chosen ranges; late-training decline", "Anchor on best fixed PID; validation checkpoint", "Round 1: 0 of 7 runs pass"],
    ["improved_v6b", "Exploration drove agents away from the anchor", "Exploration noise 1 → 0.2", ours("Every target met on CS1, CS2, CS3")]],
    { x: 0.6, y: 1.75, w: 12.1, colW: [1.75, 3.55, 3.75, 3.05], rowH: 0.56, fontSize: 14 });
  bullets(s, ["Every version is one line in core/versions.py, so each can be re-trained exactly"], { x: 0.6, y: 6.4, w: 12.1, h: 0.4, fontSize: 15 });
}

// 12. Final method
{
  const s = T(null, "Work Done: The Final Method (improved_v6b)", "The final method has three ideas. First, the sliders are centred on the best fixed PID: with all sliders at zero, the agent is exactly that PID, and Kp can move between half and double, tau i between a third and three times. So the untrained agent is already a good controller. Second, exploration starts small, standard deviation 0.2 instead of 1. Third, the agent is scored every 50,000 steps on three validation step tests that are not the final test, and the best checkpoint is kept. The plot shows why: round two improves by 20 to 30 percent and then gets worse late in training.");
  const cards = [["Start from a good PID", "Kp = Kp0·2^a1, τi = τi0·3^a2: with sliders at 0 the agent is the best fixed PID"],
    ["Explore gently", "Initial exploration noise 0.2 instead of 1, so trials stay near good gains"],
    ["Choose on validation", "Every 50,000 steps, score on three separate step tests; keep the best checkpoint"]];
  cards.forEach(([a, b], i) => card(s, 0.6 + i * 4.12, 1.45, 3.85, 1.85, i + 1, a, b));
  const h = img(s, RES("training_curves.png"), 1.0, 3.5, 11.3, 2250 / 660);
  caption(s, "Figure 3. Validation score during training (1 = the starting PID, lower is better); grey: round 1, blue: round 2", 0.6, 3.55 + h, 12.1);
}

// 13. Step response
{
  const s = T(null, "Work Done: Response of the Final Controller", "This is the step test on the three processes. Blue are the five trained agents, orange the best published tuning rule, green dashed the best fixed PID, and red the authors' agent where their result files exist. On all three processes the agents swing less and settle sooner. The biggest difference is on the hard process CS3, on the right, where the authors' agent oscillates for a long time.");
  const h = img(s, RES("three_processes.png"), 0.6, 1.5, 12.1, 2400 / 720);
  caption(s, "Figure 4. Step test 0 → 1. Blue: five improved_v6b agents; orange: best published rule; green dashed: best fixed PID; red: authors' agent", 0.6, 1.55 + h, 12.1);
  bullets(s, ["The agents settle faster and swing less than the classical rule on all three processes",
    "On the hard process the authors' agent overshoots 99.7 % and takes 58 samples to settle; ours: 33.1 % and 6.2 samples"], { x: 0.6, y: 5.6, w: 12.1, h: 1.2, fontSize: 17 });
}

// 14. Results table
{
  const s = T(null, "Work Done: Comparison with All Opponents", "Here are the numbers, averaged over five agents. On CS1 we beat the best rule, the authors' agent and the best fixed PID on all four measures. On CS2 we reduce overshoot from 122.6 to 92.5 percent compared with the best fixed PID and cut ISE by about a third. On CS3 the ISE is 1.174 against 11.266 for the authors' agent, about ten times lower. On CS2 and CS3 every one of the five seeds passes every target; on CS1 three of five do, and the other two only miss the settling target by a tenth or two of a second.");
  caption(s, "Table 5. Step-test results, average of 5 agents (lower is better); CS3 times are in samples", 0.6, 1.35, 12.1);
  const R = (p, c, a, b, d, e, o) => [p, o ? ours(c) : c, o ? ours(a) : a, o ? ours(b) : b, o ? ours(d) : d, o ? ours(e) : e];
  table(s, [["Process", "Controller", "Overshoot", "Settling", "ISE", "IAE"],
    R("CS1", "Best published rule", "25.9 %", "1.40 s", "0.131", "0.288"), R("", "Authors' agent", "57.8 %", "1.70 s", "0.142", "0.266"),
    R("", "Best fixed PID", "19.9 %", "2.50 s", "0.122", "0.310"), R("", "Proposed RL-PID", "19.4 %", "1.20 s", "0.112", "0.204", 1),
    R("CS2", "Best published rule", "171.4 %", "10.40 s", "2.531", "2.935"), R("", "Best fixed PID", "122.6 %", "9.60 s", "1.933", "2.678"),
    R("", "Proposed RL-PID", "92.5 %", "6.88 s", "1.332", "2.070", 1),
    R("CS3", "Best published rule", "134.4 %", "10.0", "3.210", "3.609"), R("", "Authors' agent", "99.7 %", "58.0", "11.266", "17.785"),
    R("", "Best fixed PID", "56.7 %", "9.0", "1.844", "3.179"), R("", "Proposed RL-PID", "33.1 %", "6.2", "1.174", "1.727", 1)],
    { x: 0.6, y: 1.7, w: 8.2, colW: [1.1, 2.6, 1.2, 1.1, 1.1, 1.1], rowH: 0.34, fontSize: 13, margin: [1, 6, 1, 6] });
  panel(s, 9.15, 1.75, 3.55, 4.2);
  txt(s, "Seeds passing every target", { x: 9.35, y: 1.9, w: 3.2, h: 0.4, fontSize: 16, bold: true, color: NAVY });
  [["CS1", "3 of 5"], ["CS2", "5 of 5"], ["CS3", "5 of 5"]].forEach(([p, v], i) => {
    txt(s, p, { x: 9.35, y: 2.5 + i * 0.9, w: 1.0, h: 0.6, fontSize: 18, valign: "middle" });
    txt(s, v, { x: 10.4, y: 2.5 + i * 0.9, w: 2.1, h: 0.6, fontSize: 30, bold: true, color: NAVY, valign: "middle" });
  });
  txt(s, "The 5-seed average meets every target on all three", { x: 9.35, y: 5.25, w: 3.2, h: 0.6, fontSize: 13, color: GREY });
  bullets(s, ["Better than every opponent on all four measures on all three processes", "CS1 seeds 0 and 1 miss only the 1.40 s settling target (1.50 s and 1.60 s)"], { x: 0.6, y: 6.3, w: 12.1, h: 0.8, fontSize: 15 });
}

// 15. vs the 2022 paper
{
  const s = T(null, "Work Done: Improvement over the 2022 Paper", "This chart divides the paper agent's value by ours, so 1 means the same. On the easy process we are 3 times lower on overshoot and about 1.3 to 1.4 times lower on the other measures. On the hard process the settling time, ISE and IAE are 9 to 10 times lower. The authors' agent is scored from the authors' own result files with exactly the same scoring code we use for every other controller.");
  const labels = ["Overshoot", "Settling time", "ISE", "IAE"];
  const r = (p, o) => p.map((v, i) => +(v / o[i]).toFixed(1));
  s.addChart(pres.charts.BAR, [
    { name: "Easy process (CS1)", labels, values: r([57.8, 1.70, 0.142, 0.266], [19.4, 1.20, 0.112, 0.204]) },
    { name: "Hard process (CS3)", labels, values: r([99.7, 58.0, 11.266, 17.785], [33.1, 6.2, 1.174, 1.727]) }],
    Object.assign({}, chartBase, { x: 0.6, y: 1.45, w: 8.0, h: 5.2, barDir: "col", barGapWidthPct: 60, chartColors: ["8FAADC", NAVY],
      title: "How many times lower than the 2022 paper's agent (paper ÷ ours)", showLegend: true, legendPos: "t", valAxisMinVal: 0, valAxisMaxVal: 12, dataLabelFormatCode: "0.0\"×\"" }));
  panel(s, 9.0, 1.45, 3.7, 5.2);
  txt(s, "Hard process (CS3)", { x: 9.25, y: 1.6, w: 3.2, h: 0.4, fontSize: 16, bold: true, color: NAVY });
  stat(s, 9.25, 2.15, 3.2, "11.266 → 1.174", "ISE, authors' agent → ours", null, 28);
  stat(s, 9.25, 3.6, 3.2, "99.7 % → 33.1 %", "overshoot", null, 28);
  stat(s, 9.25, 5.05, 3.2, "58 → 6.2", "settling time, samples", null, 28);
}

// 16. What the agent learned
{
  const s = T(null, "Work Done: What the Agent Learned", "Why can the agent beat the best fixed PID, even though that PID was tuned on this very test? Because it changes its gains during the response. The bottom row shows the gains divided by the fixed PID's gains. The agent mostly changes the integral time: on CS1 it uses a weak integral, about twice the fixed value, while the output rises, then a strong one, about a third, as it reaches the setpoint. Kp stays within 0.75 to 1.1 times the fixed value. That is a gain schedule inside a single response, which a fixed PID cannot do.");
  const h = img(s, RES("gain_schedule.png"), 0.6, 1.4, 7.6, 2250 / 1350);
  caption(s, "Figure 5. Output, control input and gains during the step test", 0.6, 1.45 + h, 7.6);
  bullets(s, [[B("It mostly changes τi; "), { text: "Kp stays within 0.75–1.1 times the fixed value" }],
    [B("CS1: "), { text: "τi about 2× fixed (gentle) while the output rises, then about ⅓ (strong) near the setpoint" }],
    [B("CS2: "), { text: "τi high at first, then about 1.4× fixed" }],
    [B("CS3: "), { text: "τi swings between ⅓ and 3× around the jump; Kp about 15 % lower" }],
    "A gain schedule inside one response: a fixed PID cannot do this"], { x: 8.55, y: 1.5, w: 4.2, h: 5.4, fontSize: 16 });
}

// 17. Robustness
{
  const s = T(null, "Work Done: Robustness Tests", "We tested the trained agents, with no retraining, on 200 random versions of each process: every parameter changed by up to 20 percent, plus sensor noise. The agent has the lowest median ISE on all three, and also the lowest 90th percentile, and it never ran away. On the operating envelope, a 9 by 9 grid of process changes up to 40 percent, it is about as robust as the best fixed PID, and wherever both work, its error is lower in 161 of 171 cells. It also moves the actuator less than the fixed PID on all three processes.");
  const L = ["CS1", "CS2", "CS3"];
  s.addChart(pres.charts.BAR, [
    { name: "Best published rule", labels: L, values: [0.132, 8.649, 4.000] },
    { name: "Best fixed PID", labels: L, values: [0.128, 3.098, 2.091] },
    { name: "Proposed RL-PID", labels: L, values: [0.118, 1.626, 1.287] }],
    Object.assign({}, chartBase, { x: 0.6, y: 1.45, w: 7.4, h: 5.0, barDir: "col", barGapWidthPct: 50, chartColors: ["BFBFBF", "8FAADC", NAVY],
      title: "Median ISE over 200 random processes (±20 %, sensor noise 0.01)", showLegend: true, legendPos: "t", valAxisMinVal: 0, dataLabelFormatCode: "0.000", dataLabelFontSize: 11 }));
  txt(s, "Lower is better; RL-PID never ran away in any of the 600 runs", { x: 0.6, y: 6.5, w: 7.4, h: 0.35, fontSize: 13, color: GREY, align: "center" });
  const c = [["161 of 171", "envelope cells (9 × 9 grid, ±40 %) where both work: RL has the lower ISE than the best fixed PID"],
    ["0 runaways", "in 600 random processes; lowest median and 90th-percentile ISE on all three"],
    ["Less effort", "the control input moves less than the best fixed PID on all three processes"]];
  c.forEach(([a, b], i) => { panel(s, 8.4, 1.45 + i * 1.75, 4.3, 1.55); stat(s, 8.6, 1.55 + i * 1.75, 3.9, a, b); });
}

// 18. Pendulum set-up
{
  const s = T(null, "Work Done: Case Study 4, the Inverted Pendulum", "The inverted pendulum is new since mid-semester. It is the classic textbook unstable system: a pole hinged on a cart, and the PID pushes the cart. One PID on the tilt angle, the same PID code as before. The test asks the pole to lean 5 degrees and hold it. It took four rounds. Round one, the unchanged recipe, tied with the best fixed PID, because that PID already uses the full 10 newton motor. Round two trained on many randomly changed pendulums. Round three let the agent also choose the setpoint weight b. Round four started it from the best fixed two-degree-of-freedom PID, which is also the fairest opponent.");
  bullets(s, [[B("Model: "), { text: "standard cart-pole benchmark [13]; nonlinear, one RK4 step per 0.02 s" }],
    [B("Unstable: "), { text: "linearised pole at 3.97 rad/s, a tilt grows ×e every 0.25 s" }],
    [B("Control: "), { text: "one PID on the tilt angle, force limited to ±10 N" }],
    [B("Test: "), { text: "lean 5° and hold it for 4 s" }]], { x: 0.6, y: 1.45, w: 5.4, h: 2.9, fontSize: 16 });
  const h = img(s, FIG("pendulum_v7b.png"), 6.4, 1.45, 6.3, 1600 / 960);
  caption(s, "Figure 6. The showcase: pendulum agent (cyan) against the best fixed 2-DOF PID (orange)", 6.4, 1.5 + h, 6.3);
  const rounds = [["Same recipe", "Ties the best fixed PID: the 10 N motor is the limit"], ["Random pendulums", "Trained on varied pole and cart: 20 % lower worst-case ISE"],
    ["+ setpoint weight b", "Agent also picks b: overshoot 16 % → 12 %"], ["2-DOF anchor", "Starts from the best fixed 2-DOF PID: final agent"]];
  rounds.forEach(([a, b], i) => {
    const y = 4.45 + i * 0.62;
    circle(s, 0.6, y + 0.05, 0.42, i + 1, i === 3 ? ORANGE : NAVY);
    txt(s, [B(a + ": "), { text: b }], { x: 1.15, y, w: 4.9, h: 0.55, fontSize: 14, valign: "middle" });
  });
}

// 19. Pendulum results
{
  const s = T(null, "Work Done: Pendulum Results", "On the standard pendulum, the final agent, improved v7b, has 3.1 percent overshoot against 15.9 for the ordinary fixed PID, and settles in 0.25 seconds instead of 0.44. Against the best fixed two-degree-of-freedom PID, the fairest opponent, it is close: lower overshoot, the 2-DOF PID settles a little faster and has a slightly lower ISE. Over 200 random pendulums, on the right, the agent halves the typical overshoot of the 2-DOF PID, 7.4 against 14.7 percent, and none of the pendulums fell. We stopped after four rounds because ISE is capped by the 10 newton motor limit.");
  caption(s, "Table 6. Standard pendulum, 0 → 5°, mean of 5 agents", 0.6, 1.35, 6.6);
  table(s, [["Controller", "Overshoot", "Settling", "ISE", "IAE"],
    ["Best fixed PID", "15.9 %", "0.44 s", "1.816", "0.600"],
    ["Best fixed 2-DOF PID", "4.8 %", "0.20 s", "1.733", "0.460"],
    ["Round 1 (improved_v6b)", "16.1 %", "0.47 s", "1.816", "0.604"],
    ["Round 2 (improved_v6r)", "16.1 %", "0.58 s", "1.833", "0.628"],
    ["Round 3 (improved_v7)", "12.1 %", "0.52 s", "1.830", "0.604"],
    [ours("Round 4 (improved_v7b)"), ours("3.1 %"), ours("0.25 s"), ours("1.757"), ours("0.548")]],
    { x: 0.6, y: 1.75, w: 6.6, colW: [2.6, 1.05, 1.0, 0.95, 1.0], rowH: 0.45, fontSize: 14 });
  bullets(s, ["Clearly better than the ordinary fixed PID everywhere: lower ISE in 49 of 49 grid pendulums",
    "Against the fixed 2-DOF PID: ISE is a tie; the agent halves the typical overshoot",
    "No pendulum fell, for any controller"], { x: 0.6, y: 5.15, w: 6.6, h: 1.8, fontSize: 15 });
  s.addChart(pres.charts.BAR, [{ name: "Median overshoot", labels: ["Fixed PID", "Fixed 2-DOF PID", "Round 2", "Round 3", "Round 4 (final)"], values: [25.0, 14.7, 17.8, 14.7, 7.4] }],
    Object.assign({}, chartBase, { x: 7.55, y: 1.45, w: 5.15, h: 5.2, barDir: "col", barGapWidthPct: 45, chartColors: ["BFBFBF", "8FAADC", "BFBFBF", "BFBFBF", NAVY],
      title: "Median overshoot (%) over 200 random pendulums", showLegend: false, valAxisMinVal: 0, dataLabelFormatCode: "0.0", catAxisLabelFontSize: 11 }));
  // pptxgenjs: one-series bars take a colour per point only with invertedColors off; colour by point:
}

// 20. Edge deployment pipeline
{
  const s = T(null, "Work Done: From Python to the Microcontroller", "To deploy, a script exports the trained network, its input scaling and the gain mapping into a C header. The controller itself is plain C with no hardware code, so the same file can be compiled and tested on a PC. Each sample it scales the inputs, runs the network every two samples, maps the sliders to gains and computes the PID output. The network runs in single precision on the chip's floating-point unit. The C code gives exactly the Python step-test numbers; the largest output difference is about 3 times ten to the minus seven.");
  const steps = [["Trained agent", "Python, PyTorch"], ["Export", "Weights + scaling to a C header"], ["C controller", "Network + PID, no OS"], ["STM32F407", "Cortex-M4F, 168 MHz"]];
  steps.forEach(([a, b], i) => {
    const x = 0.6 + i * 3.1; panel(s, x, 1.45, 2.65, 1.2, i === 3 ? PEACH : PANEL);
    txt(s, a, { x, y: 1.55, w: 2.65, h: 0.45, fontSize: 18, bold: true, color: i === 3 ? ORANGE : NAVY, align: "center" });
    txt(s, b, { x, y: 2.05, w: 2.65, h: 0.45, fontSize: 14, color: GREY, align: "center" });
    if (i < 3) arrow(s, x + 2.7, 2.05, x + 3.05, 2.05);
  });
  caption(s, "Table 7. The C code gives the same step-test results as the Python agent (overshoot / settling / ISE / IAE)", 0.6, 2.95, 12.1);
  table(s, [["Agent", "Python (double)", "C (float)", "Largest output difference"],
    ["CS1 improved_v6b seed 2", "15.1 % / 0.90 s / 0.106 / 0.164", "15.1 % / 0.90 s / 0.106 / 0.164", "8.5 × 10⁻⁸"],
    ["CS2 improved_v6b seed 3", "83.2 % / 5.70 s / 1.214 / 1.960", "83.2 % / 5.70 s / 1.214 / 1.960", "2.8 × 10⁻⁷"],
    ["CS3 improved_v6b seed 3", "25.1 % / 7.00 / 1.122 / 1.721", "25.1 % / 7.00 / 1.122 / 1.721", "1.4 × 10⁻⁷"]],
    { x: 0.6, y: 3.35, w: 12.1, colW: [2.9, 3.4, 3.4, 2.4], rowH: 0.45, fontSize: 15 });
  bullets(s, [[B("Each sample on the chip: "), { text: "scale inputs → network 3 → 64 → 64 → 3 (every 2 samples) → map to Kp, τi, τd → PID → process" }],
    [B("Single agent: "), { text: "about 45 KB of the 1 MB flash and 3.7 KB of the 192 KB RAM; no compiler warnings" }],
    [B("Agents used: "), { text: "each process's seed with the best validation score, not the best test score" }]], { x: 0.6, y: 5.35, w: 12.1, h: 1.6, fontSize: 16 });
}

// 21. On the real board
{
  const s = T(null, "Work Done: Running on the Real Board", "When we first connected the real board, the firmware flashed and Windows showed the ST-LINK serial port, but not one byte arrived. On this Discovery board the ST-LINK's virtual COM port is not wired to the STM32's USART pins. Instead of buying an adapter, we kept the results in a block of RAM and read it over the debug cable, SWD, while the program runs. On the chip the step test is identical to Python, and one network decision takes 82,818 CPU cycles, 0.49 milliseconds, which is half a percent of the 100 millisecond sample.");
  const flow = [["Problem", "The board's ST-LINK serial port is not wired to the STM32's UART pins: no byte arrived"], ["Workaround", "Firmware keeps results in RAM; read_results.py reads them over the debug cable (SWD) while it runs"], ["Result", "On-chip step test = Python: 15.1 % / 0.90 s / 0.106 / 0.164 (CS1)"]];
  flow.forEach(([a, b], i) => card(s, 0.6, 1.45 + i * 1.6, 5.6, 1.4, i + 1, a, b, i === 0 ? { fill: PEACH, circle: ORANGE, titleColor: ORANGE } : {}));
  const st = [["0.49 ms", "one network decision (82,818 cycles at 168 MHz)"], ["0.5 %", "of the 100 ms sample time used"]];
  st.forEach(([a, b], i) => stat(s, 6.7 + i * 3.1, 1.45, 2.9, a, b));
  const h = img(s, RES("stm32_live_loop.png"), 7.3, 3.0, 4.6, 1200 / 750);
  caption(s, "Figure 7. Live loop read from the chip's RAM (CS1 agent)", 6.6, 3.05 + h, 6.1);
}

// 22. Four agents on one chip
{
  const s = T(null, "Work Done: Four Agents on One Chip, Live from the Browser", "The debug-cable idea led to the final design. All four agents and all four processes live on the chip, each with its own small record, so switching between them is instant. The chip runs the real-time loop at each process's own sample time. A shared block of RAM acts as a mailbox: the PC writes a command, the chip answers. A small Python bridge reads this block about 30 times a second over SWD and streams it to the browser over a WebSocket. On the real board, all four start-up step tests equal Python, one decision takes 555 to 584 microseconds, the CPU is busy about a quarter of the time, and no samples were lost.");
  const parts = [["Browser page", "Buttons and live plots"], ["bridge.py (PC)", "Reads/writes one RAM block, ~30 times/s"], ["ST-LINK cable", "SWD debug link, no extra hardware"], ["STM32F407", "4 agents, 4 processes, PID, metrics, timing"]];
  const links = ["WebSocket", "SWD", "USB"];
  parts.forEach(([a, b], i) => {
    const x = 0.6 + i * 3.15; panel(s, x, 1.45, 2.6, 1.35, i === 3 ? PEACH : PANEL);
    txt(s, a, { x, y: 1.55, w: 2.6, h: 0.45, fontSize: 17, bold: true, color: i === 3 ? ORANGE : NAVY, align: "center" });
    txt(s, b, { x: x + 0.1, y: 2.0, w: 2.4, h: 0.7, fontSize: 13, color: GREY, align: "center" });
    if (i < 3) { s.addShape(pres.shapes.LINE, { x: x + 2.65, y: 2.12, w: 0.45, h: 0, line: { color: GREY, width: 1.5, beginArrowType: "triangle", endArrowType: "triangle" } });
      txt(s, links[i], { x: x + 2.45, y: 2.25, w: 0.85, h: 0.3, fontSize: 10, color: GREY, align: "center" }); }
  });
  caption(s, "Table 8. Measured on the real STM32F407G-DISC1", 0.6, 3.1, 6.3);
  table(s, [["Measurement", "Value"],
    ["Start-up step tests (overshoot)", "CS1 15.1 %, CS2 83.2 %, CS3 25.1 %: = Python"],
    ["One network decision", "555–584 µs (93,000–98,000 cycles)"],
    ["CPU busy at real time", "about 22–26 %"],
    ["Lost samples", "none"],
    ["Firmware size", "109 KB flash of 1 MB, 32 KB RAM"]],
    { x: 0.6, y: 3.5, w: 6.3, colW: [2.6, 3.7], rowH: 0.48, fontSize: 14 });
  bullets(s, ["Switching agent or process is instant: each process keeps its own record on the chip",
    "Firmware C code = Python (1.4 × 10⁻⁶) and = browser engine (1.2 × 10⁻⁷) in 12 random sessions",
    "Final pendulum agent on the chip: 0.0 % overshoot, 0.32 s, as in Python; its fixed 2-DOF twin: 4.8 %"],
    { x: 7.3, y: 3.5, w: 5.4, h: 3.3, fontSize: 16 });
}

// 23. Showcase
{
  const s = T(null, "Work Done: Live Showcase on the Real Board", "This is the live page driving the real board. On the left the pendulum agent, in cyan, and its fixed two-degree-of-freedom twin, in orange, run in lock-step: identical setpoints, kicks, parameter changes and even the same noise samples, so any difference comes from the controller. The same page also runs fully in the browser without the board, with numbers that match Python to about one part in a million. Building it taught us one thing about the agents: they expect a setpoint change at one point of their two-sample cycle, which we now apply and list as a limitation. We can show this live after the talk.");
  const h = img(s, FIG("board_v7b.png"), 0.6, 1.4, 7.6, 1920 / 1080);
  caption(s, "Figure 8. The live page driving the real board: pendulum agent against its fixed 2-DOF twin", 0.6, 1.45 + h, 7.6);
  bullets(s, [[B("Fair race: "), { text: "RL agent against the best fixed PID, same setpoints, kicks and noise, in lock-step" }],
    [B("Two data sources: "), { text: "simulated in the browser, or live from the STM32; the page is the same" }],
    [B("Same maths: "), { text: "browser = Python to about 10⁻⁶, sample by sample" }],
    [B("Finding: "), { text: "agents expect a setpoint change at one point of their two-sample cycle; a step one sample early gives CS1 28.7 % overshoot instead of 15.1 %" }]],
    { x: 8.55, y: 1.45, w: 4.2, h: 5.5, fontSize: 15 });
}

// 24. Verification and fairness
{
  const s = T(null, "Work Done: Verification and Fairness", "Every result rests on independent checks. Our simulation equals the authors' to 1.3 times ten to the minus fifteen when we replay their recorded gains. The tuning rules reproduce the paper's worked examples. The C code, the browser and the chip all equal Python. Thirty-five automatic tests keep this true after every change. We also followed strict fairness rules: averages over all seeds, never the best seed; checkpoints chosen on validation tests; targets fixed before training; and the fixed baselines are tuned on the test itself, which favours them, not us.");
  panel(s, 0.6, 1.45, 6.0, 5.35);
  txt(s, "Independent checks", { x: 0.85, y: 1.6, w: 5.5, h: 0.4, fontSize: 19, bold: true, color: NAVY });
  bullets(s, ["Replaying the authors' gains: our simulation = theirs (1.3 × 10⁻¹⁵)", "Kaya rules reproduce the paper's worked examples (within 0.4 %)",
    "C = Python, browser = Python, chip = Python", "Same firmware file runs in the Renode STM32 simulator", "35 automatic unit tests after every change"],
    { x: 0.85, y: 2.15, w: 5.5, h: 4.5, fontSize: 16 });
  panel(s, 6.9, 1.45, 5.8, 5.35);
  txt(s, "Fairness rules", { x: 7.15, y: 1.6, w: 5.3, h: 0.4, fontSize: 19, bold: true, color: NAVY });
  bullets(s, ["Averages over all trained seeds, never the best seed", "Checkpoints chosen on validation tests; final test used once",
    "Targets fixed before training; at most three rounds", "Fixed baselines tuned on the test itself (favours them)", "Authors' agent scored from their own result files"],
    { x: 7.15, y: 2.15, w: 5.3, h: 4.5, fontSize: 16 });
}

// 25. Limitations and future scope
{
  const s = T(null, "Limitations and Future Scope", "We want to be clear about where the agents are weaker. On a step down, the best fixed PID is better on all three processes, because all validation tests were upward steps. Disturbances were never in training, and on CS3 the agents recover more slowly. With a longer dead time on CS2 the agent is weaker. A fixed PID with a tuned setpoint weight is a very strong opponent. And the board controls simulated processes, not a physical plant. Each weakness points to a next step on the right, and the most important one is a real laboratory process in the eighth semester.");
  panel(s, 0.6, 1.45, 6.0, 5.35, PEACH);
  txt(s, "Limitations", { x: 0.85, y: 1.6, w: 5.5, h: 0.4, fontSize: 19, bold: true, color: ORANGE });
  bullets(s, ["Steps down: the best fixed PID is better (validation steps were all upward)", "Load disturbances: not in training; slower recovery on CS3",
    "CS2 with 0.5 s dead time or K = 1.2: weaker than improved_v5", "The fixed 2-DOF PID has lower error on nominal CS1–CS3", "CS1: 2 of 5 seeds miss the settling target",
    "The board controls simulated processes, not a physical plant"], { x: 0.85, y: 2.15, w: 5.5, h: 4.5, fontSize: 15 });
  panel(s, 6.9, 1.45, 5.8, 5.35);
  txt(s, "Future scope", { x: 7.15, y: 1.6, w: 5.3, h: 0.4, fontSize: 19, bold: true, color: NAVY });
  bullets(s, ["Connect a real laboratory process through the board's DAC and ADC", "Train with disturbances and downward steps",
    "Give the agent the setpoint weight b on CS1–CS3, as for the pendulum", "Randomise the decision timing and the dead time in training",
    "A cart-position loop for the pendulum", "Smaller or fixed-point networks for cheaper chips"], { x: 7.15, y: 2.15, w: 5.3, h: 4.5, fontSize: 15 });
}

// 26. Conclusion
{
  const s = T(null, "Conclusion", "To conclude. We reproduced the 2022 RL-tuned PID and improved it through measured design decisions. One final method meets every target fixed before training on three unstable processes, with about ten times lower ISE than the base paper on its hardest case. It is robust, with the lowest error over 200 random processes. The same approach controls a nonlinear inverted pendulum. And all four agents run together on a 168 megahertz microcontroller with results identical to Python, in about half a millisecond per decision, demonstrated live from the browser. Thank you; we are happy to take questions or show the demonstration.");
  bullets(s, ["One RL-PID method beats the published rules, the 2022 paper's agent and the best fixed PID on an easy, a medium and a hard unstable process",
    "About 10× lower ISE than the base paper on its hardest process (1.174 against 11.266)",
    "Robust: lowest error over 200 random processes on all three, and it never ran away",
    "The approach carries over to a nonlinear inverted pendulum",
    "Four agents run together on an STM32F407 with results identical to Python, live from a browser"], { x: 0.6, y: 1.45, w: 7.4, h: 5.4, fontSize: 18 });
  const st = [["10×", "lower ISE than the 2022 paper (hard process)"], ["5 of 5", "seeds pass every target on CS2 and CS3"], ["0.56 ms", "per decision on a 168 MHz chip"], ["= Python", "on the real board, all four agents"]];
  st.forEach(([a, b], i) => { panel(s, 8.4, 1.45 + i * 1.35, 4.3, 1.2); stat(s, 8.6, 1.5 + i * 1.35, 3.9, a, b); });
}

// 27. Time frame
{
  const s = T(null, "Time Frame of the Project", "The project spans the seventh and eighth semesters. Modelling, training and evaluation are complete, and edge deployment on the microcontroller was completed in early December, ahead of the mid-semester plan. Real-time validation on a laboratory process and the final analysis are planned for the eighth semester.");
  const h = img(s, FIG("timeframe.png"), 0.9, 1.5, 11.5, 2420 / 880);
  caption(s, "Figure 9. Time frame of the project", 0.6, 1.6 + h, 12.1);
}

// 28-29. References
const REFS = [
  "[1] K. J. Åström and T. Hägglund, PID Controllers: Theory, Design, and Tuning, 2nd ed. Research Triangle Park, NC, USA: ISA, 1995.",
  "[2] R. David et al., \"TensorFlow Lite Micro: Embedded machine learning for TinyML systems,\" in Proc. Mach. Learn. Syst. (MLSys), vol. 3, 2021.",
  "[3] T. Shuprajhaa, S. K. Sujit, and K. Srinivasan, \"Reinforcement learning based adaptive PID controller design for control of linear/nonlinear unstable processes,\" Appl. Soft Comput., vol. 128, Art. no. 109450, 2022.",
  "[4] I. Carlucho, M. De Paula, S. A. Villar, and G. G. Acosta, \"Incremental Q-learning strategy for adaptive PID control of mobile robots,\" Expert Syst. Appl., vol. 80, pp. 183–199, 2017.",
  "[5] I. Carlucho, M. De Paula, and G. G. Acosta, \"An adaptive deep reinforcement learning approach for MIMO PID control of mobile robots,\" ISA Trans., vol. 102, pp. 280–294, 2020.",
  "[6] O. Dogru et al., \"Reinforcement learning approach to autonomous PID tuning,\" Comput. Chem. Eng., vol. 161, Art. no. 107760, 2022.",
  "[7] N. P. Lawrence, M. G. Forbes, P. D. Loewen, D. G. McClement, J. U. Backström, and R. B. Gopaluni, \"Deep reinforcement learning with shallow controllers: An experimental application to PID tuning,\" Control Eng. Pract., vol. 121, Art. no. 105046, 2022.",
  "[8] A. Lakhani, M. A. Chowdhury, and Q. Lu, \"Stability-preserving automatic tuning of PID control with reinforcement learning,\" Complex Eng. Syst., vol. 2, no. 1, Art. no. 3, 2022.",
  "[9] R. S. Sutton and A. G. Barto, Reinforcement Learning: An Introduction, 2nd ed. Cambridge, MA, USA: MIT Press, 2018.",
  "[10] J. Schulman, F. Wolski, P. Dhariwal, A. Radford, and O. Klimov, \"Proximal policy optimization algorithms,\" 2017, arXiv:1707.06347.",
  "[11] A. Raffin, A. Hill, A. Gleave, A. Kanervisto, M. Ernestus, and N. Dormann, \"Stable-Baselines3: Reliable reinforcement learning implementations,\" J. Mach. Learn. Res., vol. 22, no. 268, pp. 1–8, 2021.",
  "[12] İ. Kaya, \"Simple and optimal PI/PID tuning formulae for unstable time delay processes,\" in Proc. Int. Conf. Electr. Electron. Eng. (ELECO), 2017.",
  "[13] A. G. Barto, R. S. Sutton, and C. W. Anderson, \"Neuronlike adaptive elements that can solve difficult learning control problems,\" IEEE Trans. Syst., Man, Cybern., vol. SMC-13, no. 5, pp. 834–846, 1983.",
  "[14] M. Towers et al., \"Gymnasium: A standard interface for reinforcement learning environments,\" 2024, arXiv:2407.17032.",
  "[15] STMicroelectronics, \"UM1472: Discovery kit with STM32F407VG MCU,\" user manual.",
  "[16] STMicroelectronics, \"RM0090: STM32F405/415, STM32F407/417, STM32F427/437 and STM32F429/439 advanced Arm-based 32-bit MCUs,\" reference manual."];
[[0, 8, "References"], [8, 16, "References (contd.)"]].forEach(([a, b, t]) => {
  const s = T(null, t, "The references used in the project and the report.");
  s.addText(REFS.slice(a, b).map((r, i, arr) => ({ text: r, options: { breakLine: i < arr.length - 1, paraSpaceAfter: 9 } })),
    { isTextBox: true, x: 0.6, y: 1.45, w: 12.1, h: 5.4, fontFace: FONT, fontSize: 14, color: INK, margin: 0, valign: "top" });
});

// 30. Thank you
{
  const s = pres.addSlide({ masterName: "PLAIN" });
  txt(s, "Thank You", { x: 0.6, y: 2.4, w: 12.1, h: 1.0, fontSize: 48, bold: true, color: NAVY, align: "center", valign: "middle" });
  txt(s, "Questions and live demonstration", { x: 0.6, y: 3.45, w: 12.1, h: 0.5, fontSize: 20, color: ORANGE, italic: true, align: "center" });
  txt(s, "Team Viper  ·  Department of Electronics & Instrumentation Engineering  ·  NIT Silchar", { x: 0.6, y: 4.15, w: 12.1, h: 0.45, fontSize: 17, color: GREY, align: "center" });
  s.addImage({ path: FIG("nit_logo.png"), x: 6.17, y: 4.9, w: 1.0, h: 1.0 });
  s.addNotes("Thank you. We can now take questions, or show the live demonstration: first the browser showcase, then the same four agents running on the STM32 board. The demo steps are in showcase/DEMO_SCRIPT.md.");
}

pres.writeFile({ fileName: path.join(__dirname, "EndSem_Presentation_RL_PID.pptx") }).then((f) => console.log("wrote", f));
