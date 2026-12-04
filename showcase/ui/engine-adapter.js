// showcase/ui/engine-adapter.js : loads the real engine (showcase/engine), process by process,
// and falls back to the mock (mock-engine.js) for any process whose engine or model is not there.
import * as mock from './mock-engine.js';

export async function loadSims(opts = { compare: true }) {
  let real = null;
  try { real = await import('../engine/index.js'); } catch (e) { console.warn('[showcase] real engine not found, using the mock', e); }
  const list = real ? real.PROCESSES : mock.PROCESSES;
  const sims = {}, mocked = {};
  await Promise.all(list.map(async (info) => {
    if (real) {
      try { sims[info.id] = await real.createSim(info.id, opts); return; }
      catch (e) {
        console.warn(`[showcase] ${info.id}: trained model not loaded (${e.message})`);
        // the pendulum can run on the real physics with its fixed PID until its model lands
        if (info.id === 'pendulum') {
          try {
            const sim = await real.createSim(info.id, { ...opts, model: null, controller: 'fixed', compare: false });
            sim.setFixedGains({ Kp: 8, tau_i: 0.1, tau_d: 0.08 });
            sims[info.id] = sim; mocked[info.id] = 'fixed PID only (model not trained yet)'; return;
          } catch (e2) { console.warn('[showcase] pendulum fallback failed', e2); }
        }
      }
    }
    sims[info.id] = await mock.createSim(info.id, opts);
    mocked[info.id] = 'mock controller';
  }));
  const order = list.map(p => p.id);
  return { sims, mocked, order, real: !!real, runStepTest: real?.runStepTest };
}
