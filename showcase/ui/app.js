// showcase/ui/app.js : the dashboard. Builds the controls, runs the loop, draws everything.
import { loadSims } from './engine-adapter.js';
import { StripChart, sparkline } from './chart.js';
import { Stage } from './visuals.js';
import { PHYSICS, describe, liveState, runAwayReason, connectHardware, PROCESSES } from '../engine/index.js';

// ?board : the same page, but the four agents and processes run on the STM32 board
// (stm32/multi/bridge/bridge.py); the page only shows them and sends the buttons as commands.
const BOARD = new URLSearchParams(location.search).has('board');

// axis titles and units of each process (what the plots show)
const UNITS = {
  cs1: { yTitle: 'y (normalised)', yHead: 'Output y vs setpoint r <span class="muted">(normalised units)</span>', uTitle: 'u', uHead: 'Control input u <span class="muted">(normalised, limit ±100)</span>', g: ['Kp', 'Ki (1/s)', 'Kd (s)'] },
  cs2: { yTitle: 'y (normalised)', yHead: 'Output y vs setpoint r <span class="muted">(normalised units)</span>', uTitle: 'u', uHead: 'Control input u <span class="muted">(normalised, limit ±100, reaches the process 0.4 s later)</span>', g: ['Kp', 'Ki (1/s)', 'Kd (s)'] },
  cs3: { yTitle: 'y (normalised)', yHead: 'Output y vs setpoint r <span class="muted">(normalised units, time in minutes)</span>', uTitle: 'u', uHead: 'Control input u <span class="muted">(normalised, limit ±100)</span>', g: ['Kp', 'Ki (1/min)', 'Kd (min)'] },
  pendulum: { yTitle: 'tilt φ (°)', yHead: 'Pole tilt φ vs lean setpoint <span class="muted">(degrees, + = leaning right)</span>', uTitle: 'u (N)', uHead: 'PID output u <span class="muted">(newtons; cart force F = −u, limit ±10 N)</span>', g: ['Kp (N/°)', 'Ki (N/(°·s))', 'Kd (N·s/°)'] },
};

const $ = (id) => document.getElementById(id);

// ---------- words shown for each process (plain language) ----------
const STORY = {
  cs1: { label: 'Magnetic levitation', blurb: 'An <b>unstable</b> process: if nothing acts, the output runs away exponentially. The picture is an illustration (ball height = output y); the motion itself is computed exactly from G(s). The agent keeps it at the target and re-picks the PID gains every <b>0.2 s</b>.' },
  cs2: { label: 'Levitation with delay', blurb: 'The same unstable process, but every command arrives <b>0.4 s late</b> (dead time). Too much gain and it oscillates, too little and it runs away, so a plain P-controller only works for roughly 1 &lt; Kp &lt; 3.3.' },
  cs3: { label: 'Runaway reactor', blurb: "The original paper's hardest case: a slow unstable process (time in minutes). Here the authors' agent overshot by <b>99.7 %</b> and took 58 min to settle; this agent's step test gives <b>25 %</b> and 7 min." },
  pendulum: { label: 'Inverted pendulum', blurb: 'A pole balanced upright on a cart: the classic unstable mechanical system. One PID on the tilt drives the cart force, and the agent re-tunes it every 0.04 s. The setpoint is a lean angle. The agent also sets the PID\'s setpoint weight <b>b</b>. Its opponent here is the best fixed <b>2-DOF</b> PID (fixed b = 0.95), the fairest fixed controller of the same form. Try <b>Heavy cart + long pole</b>.' },
};
// best fixed PID on the Python step test (results/cs*_evaluate.txt), for the "verified" line
const FIXED_TEST = {
  cs1: { overshoot: 19.9, settling: 2.5, ise: 0.122, iae: 0.310 },
  cs2: { overshoot: 122.6, settling: 9.6, ise: 1.933, iae: 2.678 },
  cs3: { overshoot: 56.7, settling: 9.0, ise: 1.844, iae: 3.179 },
  pendulum: { overshoot: 4.8, settling: 0.20, ise: 1.733, iae: 0.460 },   // best fixed 2-DOF PID
};
// one-click "what if" presets: exactly the robustness scenarios of the Python study
// (ROBUSTNESS in cases/cs*.py, results/cs*_robustness.txt), so every preset has a reference result
const PRESETS = {
  cs1: [{ label: 'Pole a = 1.2 (more unstable)', set: { a: 1.2 } }, { label: 'Gain K = 0.8', set: { K: 0.8 } }, { label: 'Gain K = 1.2', set: { K: 1.2 } }],
  cs2: [{ label: 'Dead time 0.5 s', set: { delay: 0.5 } }, { label: 'Gain K = 0.8', set: { K: 0.8 } }, { label: 'Gain K = 1.2, dead time 0.3 s', set: { K: 1.2, delay: 0.3 } }],
  cs3: [{ label: 'Pole +20 %', set: { pole: 1.2 } }, { label: 'Gain −20 %', set: { K: 0.8 } }, { label: 'Gain +20 %', set: { K: 1.2 } }],
  // pendulum: a robustness case, and a corner of the cart-mass x pole-length envelope (results/cs4_stress_test.txt)
  pendulum: [{ label: 'Cart mass +50 %', set: { mCart: 1.5 } }, { label: 'Pole length +20 %', set: { length: 0.6 } }, { label: 'Heavy cart + long pole', set: { mCart: 1.8, length: 0.7 } }],
};
const WINDOW = { cs1: 20, cs2: 30, cs3: 120, pendulum: 12 };
const SPEEDS = [0.25, 0.5, 1, 2, 4];

const S = { sims: {}, order: [], active: null, paused: false, speed: 1, compare: true, tour: null, deadTimer: {}, lastEvents: {} };

// ---------- start ----------
let show = null;                       // board mode: the connection to the bridge
const { sims, failed, order } = BOARD ? await connectBoard() : await loadSims({ compare: true });
S.sims = sims; S.order = order;
// every process starts with a step from rest, like the Python step test (the board did its own at start-up)
if (!BOARD) for (const id of order) { const sm = sims[id]; sm.step(); if (sm.info.kind !== 'pendulum') alignedSetpoint(sm, sm.info.testStep ?? 1); else sm.disturb('kick', sm.info.disturbances?.kick ?? 3); }
$('mockBadge').hidden = !Object.keys(failed).length;
$('mockBadge').textContent = 'model not loaded: ' + Object.keys(failed).join(', ');
$('mockBadge').title = Object.entries(failed).map(([k, v]) => `${k}: ${v}`).join('\n');

const stage = new Stage($('stage'));
const css = (n) => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const chartY = new StripChart($('chartY'), { lanes: [{ minSpan: 0.6, series: [
  { key: 'r', color: 'rgba(244,247,255,0.75)', width: 1.3, dash: [3, 4], step: true },
  { key: 'twinY', color: css('--fx'), width: 1.6, dash: [6, 4] },
  { key: 'y', color: css('--rl'), width: 2.4, fill: 'rgba(51,224,255,0.05)', dot: true },
] }] });
const chartU = new StripChart($('chartU'), { lanes: [{ minSpan: 2, series: [
  { key: 'twinU', color: css('--fx'), width: 1.2, dash: [5, 4] },
  { key: 'u', color: css('--u'), width: 1.8, fill: 'rgba(169,139,255,0.04)', dot: true, step: true },
] }] });
// gains: the agent's (solid, one colour per gain) and the fixed PID's (orange dashed, drawn on top so
// it stays visible where the two coincide)
const fxGain = (key) => ({ key, color: css('--fx'), width: 1.8, dash: [7, 5], step: true });
const chartG = new StripChart($('chartG'), { lanes: [
  { label: 'Kp', labelColor: css('--kp'), minSpan: 0.5, series: [{ key: 'Kp', color: css('--kp'), width: 2, step: true, dot: true }, fxGain('twinKp')] },
  { label: 'Ki', labelColor: css('--ki'), minSpan: 0.5, series: [{ key: 'Ki', color: css('--ki'), width: 2, step: true, dot: true }, fxGain('twinKi')] },
  { label: 'Kd', labelColor: css('--kd'), minSpan: 0.1, series: [{ key: 'Kd', color: css('--kd'), width: 2, step: true, dot: true }, fxGain('twinKd')] },
] });
// setpoint weight b (P = Kp·(b·r − y)): shown as a 4th lane only when the agent actually moves it
const LANE_B = { label: 'b (setpoint weight)', labelColor: css('--bw'), minSpan: 0.2, include: [0, 1], series: [{ key: 'b', color: css('--bw'), width: 1.8, step: true, dot: true }] };
const LANES_KPID = chartG.opts.lanes.slice();
function syncGainLanes(cols) {
  const b = cols.b; let moves = false;
  if (b) for (let i = 0; i < b.length; i++) if (Number.isFinite(b[i]) && Math.abs(b[i] - 1) > 1e-9) { moves = true; break; }
  const want = moves ? [...LANES_KPID, LANE_B] : LANES_KPID;
  if (chartG.opts.lanes.length !== want.length) { chartG.opts.lanes = want; chartG.ranges = want.map(() => null); }
}

buildTabs(); buildSpeed(); bindControls();
if (BOARD) setupBoard();
switchTo(BOARD ? show.activeId : order[0]);
if (location.hash === '#physics') openPhys(true);       // a direct link to the physics window
requestAnimationFrame(loop);

// ---------- board mode ----------
async function connectBoard() {
  const badge = $('boardBadge'); badge.hidden = false;
  const url = new URLSearchParams(location.search).get('ws') || 'ws://localhost:8765';
  document.title = 'RL-PID Live · STM32 board';
  for (;;) {
    badge.className = 'badge badge-board'; badge.textContent = 'connecting to the board…';
    try { show = await connectHardware({ url }); break; }
    catch (e) {
      badge.className = 'badge badge-board bad'; badge.textContent = 'no board: start the bridge';
      badge.title = `${e.message}\npython stm32/multi/bridge/bridge.py`;
      await new Promise((r) => setTimeout(r, 3000));
    }
  }
  show.on('close', () => { const b = $('boardBadge'); b.className = 'badge badge-board bad'; b.textContent = 'bridge closed · reconnecting'; setTimeout(() => location.reload(), 2500); });
  show.on('error', (e) => toast('Board says', e.message, 2500, true));
  const order = PROCESSES.map((p) => p.id).filter((id) => show.sims[id]);
  return { sims: show.sims, failed: show.failed, order };
}

function setupBoard() {
  document.querySelectorAll('.board-only').forEach((el) => { el.hidden = false; });
  $('ctrlSeg').querySelectorAll('button').forEach((b) => { b.onclick = () => sims[S.active].setController(b.dataset.c).catch(boardErr); });
  $('loadSlider').oninput = (e) => { $('loadOut').textContent = (+e.target.value).toFixed(2); fill(e.target); };
  $('loadSlider').onchange = (e) => sims[S.active].setLoad(+e.target.value).catch(boardErr);
  $('tourBtn').hidden = true;            // the tour is for the browser showcase
}
function boardErr(e) { toast('Not done', e.message, 2500, true); }

// the extra disturbances the board offers (tap, push / input pulse), and the load slider
function buildBoardControls(sim) {
  const info = sim.info, box = $('boardDist'); box.innerHTML = '';
  const names = { tap: 'Tap (°/s)', impulse: info.kind === 'pendulum' ? 'Push (N, 0.1 s)' : 'Input pulse' };
  for (const [type, amount] of Object.entries(info.disturbances || {})) {
    if (type === 'load' || type === 'kick') continue;
    for (const sign of [1, -1]) {
      const b = document.createElement('button'); b.className = 'chip';
      b.textContent = `${names[type] || type} ${sign > 0 ? '+' : '−'}${amount}`;
      b.onclick = () => { sim.disturb(type, sign * amount).catch(boardErr); stage.burst('kick'); };
      box.appendChild(b);
    }
  }
  box.hidden = !box.children.length;
  const L = (info.disturbances?.load ?? 0.5) * 2, ls = $('loadSlider');
  ls.min = -L; ls.max = L; ls.step = L / 50; ls.value = sim.load ?? 0;
  $('loadOut').textContent = (+ls.value).toFixed(2) + (info.kind === 'pendulum' ? ' N' : ''); fill(ls);
}

function renderBoard(sim) {
  const st = show.status, b = $('boardBadge');
  if (st && show.connected) {
    b.className = 'badge badge-board ok';
    b.textContent = `STM32 · ${show.link} · CPU ${(+st.cpuLoad).toFixed(0)} % · lost ${st.lost}`;
    b.title = `Board connected through ${show.link}.\nCPU busy ${(+st.cpuLoad).toFixed(1)} %, slowest sample ${st.stepUsMax ?? '–'} µs, samples not shown ${st.lost}.`;
  }
  $('ctrlSeg').querySelectorAll('button').forEach((x) => x.classList.toggle('on', x.dataset.c === sim.controller));
  const main = sim.controller === 'fixed' ? 'best fixed PID (in charge)' : 'RL agent', twin = sim.controller === 'fixed' ? 'RL agent (same conditions)' : 'best fixed PID (same conditions)';
  document.querySelectorAll('.chart-legend .lg.rl').forEach((x) => { x.textContent = main; });
  document.querySelectorAll('.chart-legend .lg.fx').forEach((x) => { x.textContent = twin; });
  setPausedUI(show.paused);
  const why = sim.ranAway ? runAwayReason(S.active, sim, sim.series(Math.ceil(2 / sim.info.dt))) : '';
  $('alertBox').hidden = !why;
  if (why) $('alertBox').innerHTML = `<b>Ran away.</b> ${why} <span class="muted">(press ↻ or R)</span>`;
}

// ---------- process tabs ----------
function buildTabs() {
  const nav = $('procTabs'); nav.innerHTML = '';
  order.forEach((id, i) => {
    const info = sims[id].info;
    const b = document.createElement('button');
    b.className = 'proc-tab'; b.dataset.id = id;
    b.innerHTML = `<div class="pt-top"><span class="pt-short">${id === 'pendulum' ? 'PEND' : id.toUpperCase()}</span><span class="pt-key">${i + 1}</span></div>
      <div class="pt-name">${STORY[id]?.label || info.name}</div><canvas></canvas><span class="pt-status"></span>`;
    b.onclick = () => { stopTour(); switchTo(id); };
    nav.appendChild(b);
  });
}

function switchTo(id) {
  S.active = id;
  if (BOARD && show.activeId !== id) show.switchTo(id);
  const sim = sims[id], info = sim.info, idx = order.indexOf(id);
  if (BOARD) buildBoardControls(sim);
  document.querySelectorAll('.proc-tab').forEach(t => t.classList.toggle('active', t.dataset.id === id));
  $('procEyebrow').textContent = `Process ${idx + 1} of ${order.length} · ${STORY[id]?.label || ''}`;
  const nm = info.name.replace(/^(Easy|Medium|Hard):\s*/, ''); $('procName').textContent = nm[0].toUpperCase() + nm.slice(1);
  $('procTf').textContent = info.tf;
  $('procBlurb').innerHTML = STORY[id]?.blurb || '';
  stage.setProcess(info);
  // labels: plot titles, axis titles with units, and the physics panel
  const U = UNITS[id], ph = PHYSICS[id];
  if (U) {
    $('yTitle').innerHTML = U.yHead; $('uTitle').innerHTML = U.uHead;
    chartY.opts.lanes[0].yTitle = U.yTitle; chartU.opts.lanes[0].yTitle = U.uTitle;
    chartG.opts.lanes.forEach((l, i) => { l.label = U.g[i]; });
  }
  $('physEyebrow').textContent = `Process physics · process ${idx + 1} of ${order.length}`;
  $('physTitle').textContent = nm[0].toUpperCase() + nm.slice(1);
  if (ph) {
    $('physIO').innerHTML = `<span><b>Controlled:</b> ${ph.controlled.sym} = ${ph.controlled.name}${ph.controlled.unit ? ` (${ph.controlled.unit})` : ''}, ${ph.controlled.note}</span>
      <span><b>Manipulated:</b> ${ph.input.sym} = ${ph.input.name}${ph.input.unit ? ` (${ph.input.unit})` : ''}, ${ph.input.note}</span>
      <span><b>Sample time:</b> ${info.dt} ${info.timeUnit}; the agent re-chooses the gains every ${+(info.actionRepeat * info.dt).toFixed(2)} ${info.timeUnit}</span>`;
  }
  S.physKey = '';
  const win = WINDOW[id] || 20;
  for (const c of [chartY, chartU, chartG]) c.setWindow(win, info.timeUnit);
  // setpoint slider + quick chips
  const [lo, hi] = info.setpointRange, sl = $('spSlider');
  sl.min = lo; sl.max = hi; sl.step = (hi - lo) / 40; sl.value = sim.setpoint ?? sim.last?.r ?? 0;
  const chips = $('spChips'); chips.innerHTML = '';
  const vals = [lo, lo + (hi - lo) * 0.25, (lo + hi) / 2, lo + (hi - lo) * 0.75, hi];
  for (const v of vals) { const c = document.createElement('button'); c.className = 'chip'; c.textContent = fmtNum(v); c.onclick = () => setSetpoint(v); chips.appendChild(c); }
  // plant parameters
  const box = $('plantParams'); box.innerHTML = '';
  for (const p of info.params) {
    const wrap = document.createElement('div'); wrap.className = 'param';
    const v = sim.params?.[p.key] ?? p.default;
    wrap.innerHTML = `<label class="ctl-label">${p.label} <output>${fmtNum(v)}${p.unit && p.unit !== '×' ? ' ' + p.unit : p.unit === '×' ? '×' : ''}</output></label>
      <input type="range" min="${p.min}" max="${p.max}" step="${p.step}" value="${v}">`;
    const inp = wrap.querySelector('input'), out = wrap.querySelector('output');
    const upd = () => { const x = +inp.value; out.textContent = fmtNum(x) + (p.unit === '×' ? '×' : p.unit ? ' ' + p.unit : ''); wrap.classList.toggle('changed', Math.abs(x - p.default) > 1e-9); fill(inp); };
    // on the board a command is sent when the slider is let go, not for every pixel of the drag
    inp.oninput = () => { if (!BOARD) sim.setParam(p.key, +inp.value); upd(); };
    if (BOARD) inp.onchange = () => sim.setParam(p.key, +inp.value).catch(boardErr);
    upd(); box.appendChild(wrap);
  }
  const pr = document.createElement('div'); pr.className = 'chip-row presets';
  for (const p of PRESETS[id] || []) {
    const c = document.createElement('button'); c.className = 'chip'; c.textContent = p.label;
    c.onclick = () => {
      // a clean start: every other parameter back to its default, no noise, no load, the RL agent in
      // charge; then change the plant and replay the standard step test from rest on it, so the
      // scoreboard is directly comparable with the Python robustness results
      $('noiseSlider').value = 0; $('noiseOut').textContent = '0.000'; fill($('noiseSlider'));
      if (BOARD) {
        $('loadSlider').value = 0; fill($('loadSlider'));
        sim.resetParams()
          .then(() => Promise.all([sim.setNoise(0), sim.setLoad(0), sim.setController('rl'),
            ...Object.entries(p.set).map(([k, v]) => sim.setParam(k, v))]))
          .then(() => reset())
          .then(() => setTimeout(() => switchTo(id), 250))
          .catch(boardErr);
        toast(p.label, 'step test replayed on the changed process');
        return;
      }
      sim.resetParams(); sim.setNoise(0); sim.setLoad(0); sim.setController('rl');
      for (const [k, v] of Object.entries(p.set)) sim.setParam(k, v);
      const start = sim.info.kind === 'pendulum' ? 0 : sim.info.setpointRange[0];
      sim.setSetpoint(start, { immediate: true }); reset(); sim.setSetpoint(start + (sim.info.testStep ?? 1));
      switchTo(id); toast(p.label, 'step test replayed on the changed process');
    };
    pr.appendChild(c);
  }
  box.appendChild(pr);
  $('noiseSlider').max = info.kind === 'pendulum' ? 0.02 : 0.05;
  $('noiseSlider').step = info.kind === 'pendulum' ? 0.001 : 0.0025;
  $('noiseSlider').value = sim.noise ?? 0;
  $('noiseOut').textContent = (+$('noiseSlider').value).toFixed(3);
  if (BOARD) S.compare = sim.compare; else sim.setCompare(S.compare);
  $('compareToggle').checked = S.compare;
  updateSetpointUI(); fill($('noiseSlider'));
  renderVerified();
  S.lastEvents[id] = sim.events?.length ?? 0;
}

// ---------- controls ----------
function buildSpeed() {
  const seg = $('speedSeg');
  for (const v of SPEEDS) {
    const b = document.createElement('button'); b.textContent = v + '×'; b.dataset.v = v;
    b.onclick = () => setSpeed(v); seg.appendChild(b);
  }
  // on the board, opening the page must not change anything: show the board's speed, send nothing
  if (BOARD) { S.speed = show.speed; document.querySelectorAll('#speedSeg button').forEach(b => b.classList.toggle('on', +b.dataset.v === S.speed)); }
  else setSpeed(1);
}
function setSpeed(v) { S.speed = v; if (BOARD) show.speed = v; document.querySelectorAll('#speedSeg button').forEach(b => b.classList.toggle('on', +b.dataset.v === v)); }
function setPaused(p) { if (BOARD) show.paused = p; setPausedUI(p); }
function setPausedUI(p) { S.paused = p; $('playBtn').classList.toggle('paused', p); }
function setSetpoint(v) {
  const sim = sims[S.active], [lo, hi] = sim.info.setpointRange;
  v = Math.min(hi, Math.max(lo, +(+v).toFixed(4)));
  alignedSetpoint(sim, v); $('spSlider').value = v; updateSetpointUI();
}
// The engine applies a new setpoint at the agent's trained point of its 0.2 s decision cycle
// (at most one sample later), so live scores match the Python step test.
function alignedSetpoint(sim, v) { sim.setSetpoint(v); }
function updateSetpointUI() { const sim = sims[S.active]; $('spOut').textContent = fmtNum(sim.pendingSetpoint ?? sim.setpoint ?? +$('spSlider').value); fill($('spSlider')); }
function kick(sign = 1) {
  const sim = sims[S.active], amt = sim.info.disturbances?.kick ?? 0.3;
  const r = sim.disturb('kick', sign * amt); if (BOARD) r.catch(boardErr);
  stage.burst('kick');
  toast(sign > 0 ? 'Kick +' : 'Kick −', 'disturbance on the output', 700);
}
function reset() {
  const sim = sims[S.active];
  chartY.resetRanges(); chartU.resetRanges(); chartG.resetRanges();
  if (BOARD) {                   // the board replays the step test itself (one sample at 0, then the step)
    $('alertBox').hidden = true;
    if (show.paused) setPaused(false);     // a restart should always be seen running
    return sim.reset({ setpoint: sim.info.testStep }).catch(boardErr);
  }
  sim.reset(); sim.step();
  S.lastEvents[S.active] = sim.events?.length ?? 0;
}
function fill(inp) { const p = (inp.value - inp.min) / (inp.max - inp.min) * 100; inp.style.setProperty('--p', p + '%'); }

function bindControls() {
  $('playBtn').onclick = () => setPaused(!S.paused);
  $('resetBtn').onclick = reset;
  if (BOARD) {   // send when the slider is let go; while dragging only the number moves
    $('spSlider').oninput = (e) => { $('spOut').textContent = fmtNum(e.target.value); fill(e.target); };
    $('spSlider').onchange = (e) => setSetpoint(e.target.value);
  } else $('spSlider').oninput = (e) => setSetpoint(e.target.value);
  $('kickUp').onclick = () => kick(1);
  $('kickDown').onclick = () => kick(-1);
  $('noiseSlider').oninput = (e) => { if (!BOARD) sims[S.active].setNoise(+e.target.value); $('noiseOut').textContent = (+e.target.value).toFixed(3); fill(e.target); };
  if (BOARD) $('noiseSlider').onchange = (e) => sims[S.active].setNoise(+e.target.value).catch(boardErr);
  $('plantReset').onclick = () => {
    const s = sims[S.active];
    if (BOARD) { s.resetParams().then(() => setTimeout(() => switchTo(S.active), 250)).catch(boardErr); return; }
    s.resetParams ? s.resetParams() : s.info.params.forEach(p => s.setParam(p.key, p.default)); switchTo(S.active);
  };
  $('compareToggle').onchange = (e) => { S.compare = e.target.checked; for (const id of order) { const r = sims[id].setCompare(S.compare); if (BOARD) r.catch(boardErr); } };
  $('howBtn').onclick = () => openHow(true);
  $('howClose').onclick = () => openHow(false);
  $('howModal').onclick = (e) => { if (e.target.id === 'howModal') openHow(false); };
  $('physBtn').onclick = () => openPhys(true);
  $('physClose').onclick = () => openPhys(false);
  $('physModal').onclick = (e) => { if (e.target.id === 'physModal') openPhys(false); };
  $('tourBtn').onclick = () => S.tour ? stopTour() : startTour();
  addEventListener('keydown', (e) => {
    if (e.target.tagName === 'INPUT' && e.target.type !== 'range') return;
    const k = e.key;
    if (k >= '1' && k <= '9' && order[+k - 1]) { stopTour(); switchTo(order[+k - 1]); }
    else if (k === ' ') { e.preventDefault(); setPaused(!S.paused); }
    else if (k === 'd' || k === 'D') kick(e.shiftKey ? -1 : 1);
    else if (k === 'r' || k === 'R') reset();
    else if (k === 't' || k === 'T') S.tour ? stopTour() : startTour();
    else if (k === 'h' || k === 'H') openHow($('howModal').hidden);
    else if (k === 'p' || k === 'P') openPhys($('physModal').hidden);
    else if (k === 'Escape') { openHow(false); openPhys(false); }
    else if (k === 'ArrowUp' || k === 'ArrowDown') {
      if (e.target.type === 'range') return;
      e.preventDefault(); const info = sims[S.active].info, st = (info.setpointRange[1] - info.setpointRange[0]) / 8;
      setSetpoint((sims[S.active].setpoint ?? 0) + (k === 'ArrowUp' ? st : -st));
    }
  });
}
function openHow(on) { $('howModal').hidden = !on; if (on) openPhys(false); }
function openPhys(on) { $('physModal').hidden = !on; if (on) { $('howModal').hidden = true; S.physKey = ''; renderPhysics(sims[S.active]); } }

let toastTimer = 0;
function toast(text, sub = '', ms = 1200, bad = false) {
  const t = $('toast'); t.innerHTML = text + (sub ? `<span class="sub">${sub}</span>` : '');
  t.classList.toggle('bad', bad); t.classList.add('show'); clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove('show'), ms);
}

// ---------- auto tour: a scripted demo that cycles through everything ----------
function startTour() {
  if (BOARD) return;
  $('tourBtn').classList.add('on'); setPaused(false);
  const steps = [];
  for (const id of order) {
    const info = sims[id].info, [lo, hi] = info.setpointRange, mid = (lo + hi) / 2, step = info.testStep ?? (hi - lo) / 4;
    const a = id === 'pendulum' ? mid : lo, b = id === 'pendulum' ? Math.min(hi, mid + (hi - lo) / 4) : Math.min(hi, lo + step);
    const w = (WINDOW[id] || 20) / (info.defaultSpeed || 1);       // wall seconds that fill the plot
    steps.push(
      { at: 0, run: () => { switchTo(id); setSetpoint(a); } },
      { at: 0.08 * w, run: () => { setSetpoint(b); toast('Setpoint step', `${fmtNum(a)} → ${fmtNum(b)}`); } },
      { at: 0.38 * w, run: () => kick(1) },
      { at: 0.62 * w, run: () => { setSetpoint(id === 'pendulum' ? a : Math.min(hi, b + step / 2)); toast('New setpoint', fmtNum(sims[id].setpoint)); } },
      { at: 0.95 * w, run: () => {} },
    );
  }
  // turn relative times into a timeline
  let t = 0; const tl = []; let base = 0;
  for (let i = 0; i < steps.length; i++) {
    if (steps[i].at === 0 && i) base = t;
    t = base + steps[i].at; tl.push({ t, run: steps[i].run });
  }
  S.tour = { tl, i: 0, clock: 0, end: t + 0.5 };
}
function stopTour() { if (!S.tour) return; S.tour = null; $('tourBtn').classList.remove('on'); }
function tickTour(dt) {
  const T = S.tour; if (!T) return;
  T.clock += dt;
  while (T.i < T.tl.length && T.clock >= T.tl[T.i].t) { T.tl[T.i].run(); T.i++; }
  if (T.clock >= T.end) { T.i = 0; T.clock = 0; }
}

// ---------- main loop ----------
let lastT = performance.now(), sinceSample = 0, uiTick = 0;
function loop(now) {
  const dt = Math.min(0.1, (now - lastT) / 1000); lastT = now;
  if (BOARD) {                     // the board keeps the clock: take the samples that arrived
    const out = show.tick();
    sinceSample = out.length ? 0 : sinceSample + dt;
  } else if (!S.paused) {
    tickTour(dt);
    for (const id of [S.active]) {   // the others stay frozen, so switching back shows them as you left them
      const sim = sims[id], sp = (sim.info.defaultSpeed || 1) * S.speed;
      const out = sim.advance(dt, sp);
      if (id === S.active) sinceSample = out.length ? 0 : sinceSample + dt;
      // after a run-away: say so, then restart that process after a moment
      if (sim.ranAway && !S.deadTimer[id]) {
        S.deadTimer[id] = 2.2;
        if (id === S.active) toast('Lost control', 'the output ran away · restarting', 2000, true);
      }
      if (S.deadTimer[id]) { S.deadTimer[id] -= dt; if (S.deadTimer[id] <= 0) { delete S.deadTimer[id]; sim.reset(); sim.step(); } }
    }
  }
  const sim = sims[S.active], info = sim.info;
  // new disturbance events from elsewhere (e.g. the tour) -> burst on the stage
  const evs = sim.events || []; const seen = S.lastEvents[S.active] ?? evs.length;
  S.lastEvents[S.active] = evs.length;

  const win = WINDOW[S.active] || 20, n = Math.ceil(win / info.dt) + 4;
  const cols = sim.series(n);
  const s = sim.last;
  const tNow = s ? s.t : 0;
  // CS2: the commands still travelling through the dead time
  let pipe;
  if (sim.params?.delay !== undefined && cols.u.length) {
    const d = Math.round(sim.params.delay / info.dt); pipe = Array.from(cols.u.slice(Math.max(0, cols.u.length - d)));
  }
  stage.draw({ s, cols, compare: S.compare, params: sim.params, speed: (info.defaultSpeed || 1) * S.speed, pipe,
    subStep: Math.min(1, sinceSample / (info.dt / ((info.defaultSpeed || 1) * S.speed))) }, dt);
  const evVisible = evs.filter(e => e.t >= tNow - win);
  syncGainLanes(cols);
  chartY.draw(cols, tNow, evVisible); chartU.draw(cols, tNow, evVisible); chartG.draw(cols, tNow, []);

  if ((uiTick += dt) > 0.1) { uiTick = 0; renderText(sim); renderTabs(); }
  requestAnimationFrame(loop);
}

// ---------- text panels (10 times a second is plenty) ----------
function renderText(sim) {
  const s = sim.last; if (!s) return;
  const tw = S.compare && s.twin ? s.twin : null;
  const yl = sim.info.kind === 'pendulum' && s.state ? `θ ${(s.state.theta * 57.2958).toFixed(1)}°` : `y ${s.y.toFixed(3)}`;
  $('hud').innerHTML = `
    <span class="h rl"><b>${sim.controller === 'fixed' ? 'PID' : 'RL'}</b>${yl}</span>
    ${tw ? `<span class="h fx"><b>${sim.controller === 'fixed' ? 'RL' : 'fixed'}</b>${sim.info.kind === 'pendulum' && tw.state ? `θ ${(tw.state.theta * 57.2958).toFixed(1)}°` : `y ${tw.ranAway ? 'ran away' : tw.y.toFixed(3)}`}</span>` : ''}
    <span class="h"><b>Kp</b><span style="color:var(--kp)">${fmtG(s.Kp)}</span></span>
    <span class="h"><b>Ki</b><span style="color:var(--ki)">${fmtG(s.Ki)}</span></span>
    <span class="h"><b>Kd</b><span style="color:var(--kd)">${fmtG(s.Kd)}</span></span>
    ${Number.isFinite(s.b) && Math.abs(s.b - 1) > 1e-9 ? `<span class="h"><b>b</b><span style="color:var(--bw)">${s.b.toFixed(2)}</span></span>` : ''}
    <span class="h"><b>t</b>${s.t.toFixed(sim.info.dt >= 1 ? 0 : 1)} ${sim.info.timeUnit}</span>`;
  $('yVal').innerHTML = `<span class="rl">${s.y.toFixed(3)}</span>${tw ? ` · <span class="fx">${tw.ranAway ? '—' : tw.y.toFixed(3)}</span>` : ''} · r ${fmtNum(s.r)}`;
  $('uVal').innerHTML = `<span class="rl" style="color:var(--u)">${s.u.toFixed(2)}</span>${tw ? ` · <span class="fx">${tw.u.toFixed(2)}</span>` : ''}`;
  // the gains of both controllers, side by side (main = solid lines, twin = orange dashed)
  const mainName = sim.controller === 'fixed' ? 'fixed' : 'RL', twinName = sim.controller === 'fixed' ? 'RL' : 'fixed';
  const gU = UNITS[S.active]?.g || ['Kp', 'Ki', 'Kd'];
  $('gVal').innerHTML = [['Kp', 'kp'], ['Ki', 'ki'], ['Kd', 'kd']].map(([k, c], i) =>
    `<span class="gv"><span class="gk">${gU[i]}</span> <b style="color:var(--${c})">${fmtG(s[k])}</b> <span class="muted">${mainName}</span>`
    + (tw ? ` · <b style="color:var(--fx)">${fmtG(tw[k])}</b> <span class="muted">${twinName}</span>` : '') + '</span>').join('');
  $('gLegMain').textContent = sim.controller === 'fixed' ? 'best fixed PID (in charge)' : 'RL agent: re-chosen every 2 samples';
  $('gLegTwin').textContent = sim.controller === 'fixed' ? 'RL agent (same conditions)' : 'best fixed PID: constant';
  $('gLegTwin').hidden = !tw;
  if (!$('physModal').hidden) renderPhysics(sim);
  if (BOARD) renderBoard(sim);
  renderMetrics(sim);
  if (document.activeElement !== $('spSlider')) { $('spSlider').value = sim.setpoint ?? s.r; updateSetpointUI(); }
}

function renderPhysics(sim) {
  const id = S.active, ph = PHYSICS[id]; if (!ph) return;
  const key = JSON.stringify(sim.params);
  if (key !== S.physKey) {          // equations and constants with the current parameter values
    S.physKey = key;
    const d = describe(id, sim.params);
    $('physEq').textContent = [ph.continuous, ...d.lines].join('\n');
    $('physFacts').innerHTML = d.facts.map(([k, v, u]) => `<tr><td>${k}</td><td>${v}</td><td>${u}</td></tr>`).join('');
  }
  const win = WINDOW[id] || 20, cols = sim.series(Math.ceil(win / sim.info.dt));
  $('physState').innerHTML = liveState(id, sim, cols).map(([k, v, u]) => {
    const warn = k.startsWith('Force needed') && Math.abs(parseFloat(v)) > 0.8 * sim.info.uLimit;
    return `<tr${warn ? ' class="warn"' : ''}><td>${k}</td><td>${v}</td><td>${u}</td></tr>`;
  }).join('');
}

function renderMetrics(sim) {
  const m = sim.metrics; if (!m) return;
  const a = m.segment, b = S.compare && m.twin ? m.twin.segment : null, unit = sim.info.timeUnit;
  const isSp = a.kind === 'setpoint' && a.overshoot !== null;
  const rows = [
    isSp ? { name: 'Overshoot', u: '%', a: a.overshoot, b: b?.overshoot, d: 1 } : { name: 'Peak deviation', u: '', a: a.peakDeviation, b: b?.peakDeviation, d: 3 },
    { name: 'Settling time', u: unit, a: a.settled ? a.settling : null, b: b ? (b.settled ? b.settling : null) : undefined, d: 1, pending: 'settling…' },
    { name: 'ISE', u: '', a: a.ise, b: b?.ise, d: 3, hint: 'error² summed' },
    { name: 'IAE', u: '', a: a.iae, b: b?.iae, d: 3, hint: '|error| summed' },
  ];
  const twinDead = m.twin?.ranAway || sim.last?.twin?.ranAway;
  $('metrics').innerHTML = rows.map(r => {
    const has = (v) => v !== null && v !== undefined && Number.isFinite(v);
    const aw = has(r.a) && (!has(r.b) || r.a <= r.b) && r.b !== undefined, bw = has(r.b) && (!has(r.a) || r.b < r.a);
    const tot = (has(r.a) ? r.a : 0) + (has(r.b) ? r.b : 0) || 1;
    return `<div class="metric"><div class="mname"><span>${r.name}</span><span>${r.u}</span></div>
      <div class="mrow rl ${aw ? 'win' : ''}"><span class="who">${sim.controller === 'fixed' ? 'fixed' : 'RL'}</span><span class="v">${has(r.a) ? r.a.toFixed(r.d) : (r.pending || '—')}</span></div>
      ${r.b !== undefined ? `<div class="mrow fx ${bw ? 'win' : ''}"><span class="who">${sim.controller === 'fixed' ? 'RL' : 'fixed'}</span><span class="v">${twinDead ? 'ran away' : has(r.b) ? r.b.toFixed(r.d) : (r.pending || '—')}</span></div>` : ''}
      ${r.b !== undefined && has(r.a) && has(r.b) ? `<div class="bar"><i style="width:${r.a / tot * 100}%;background:var(--rl)"></i><i style="width:${r.b / tot * 100}%;background:var(--fx)"></i></div>` : ''}
    </div>`;
  }).join('');
}

function renderVerified() {
  const id = S.active, p = sims[id].info.published, fx = FIXED_TEST[id];
  if (BOARD && sims[id].board?.stepTest) {      // the step test the chip ran at start-up, next to Python's
    const b = sims[id].board, u = sims[id].info.timeUnit, r = (v, d) => (v === null || v === undefined ? '–' : (+v).toFixed(d));
    $('verified').innerHTML = `<span class="tag">Step test run on the chip at start-up:</span>
      <span>overshoot <b style="color:var(--rl)">${r(b.stepTest.rl?.overshoot, 1)}%</b> vs <b style="color:var(--fx)">${r(b.stepTest.fixed?.overshoot, 1)}%</b></span>
      <span>settling <b style="color:var(--rl)">${r(b.stepTest.rl?.settling, 2)} ${u}</b></span>
      <span>Python: <b>${r(b.expected?.overshoot, 1)}%</b></span>
      ${b.policyUs ? `<span>one decision ${b.policyUs} µs</span>` : ''}`;
    return;
  }
  if (!p) { $('verified').innerHTML = `<span class="tag">step test</span><span>Python step-test numbers appear here once this agent is trained.</span>`; return; }
  const u = sims[id].info.timeUnit, r = (v, d) => (+v).toFixed(d);
  const vs = (k, d, unit = '') => `<b style="color:var(--rl)">${r(p[k], d)}${unit}</b>${fx ? ` vs <b style="color:var(--fx)">${r(fx[k], d)}${unit}</b>` : ''}`;
  $('verified').innerHTML = `<span class="tag">Python step test${fx ? `, RL vs best fixed ${sims[id].info.fixedPid?.b !== undefined && sims[id].info.fixedPid.b !== 1 ? '2-DOF ' : ''}PID` : ''}:</span>
    <span>overshoot ${vs('overshoot', 1, '%')}</span><span>settling ${vs('settling', id === 'pendulum' ? 2 : 1, ' ' + u)}</span><span>ISE ${vs('ise', 3)}</span>`;
}

function renderTabs() {
  for (const id of order) {
    const tab = document.querySelector(`.proc-tab[data-id="${id}"]`); if (!tab) continue;
    const sim = sims[id], c = sim.series(Math.ceil((WINDOW[id] || 20) / sim.info.dt));
    sparkline(tab.querySelector('canvas'), c.y, c.r, id === S.active ? '#33e0ff' : '#8a8983', !sim.ranAway);
    tab.querySelector('.pt-status').classList.toggle('bad', sim.ranAway);
  }
}

// ---------- formatting ----------
function fmtNum(v) { v = +v; return Math.abs(v) >= 10 ? v.toFixed(1) : Math.abs(v - Math.round(v)) < 1e-9 ? v.toFixed(1) : v.toFixed(2); }
function fmtG(v) { if (!Number.isFinite(v)) return '—'; const a = Math.abs(v); return a >= 100 ? v.toFixed(0) : a >= 10 ? v.toFixed(1) : v.toFixed(2); }
