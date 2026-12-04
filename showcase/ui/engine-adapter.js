// showcase/ui/engine-adapter.js : loads the engine (showcase/engine) and one simulation per process.
// There is no stand-in controller: if a model cannot be loaded, the page says so instead of
// showing something that is not the trained agent.
import { PROCESSES, createSim } from '../engine/index.js';

export async function loadSims(opts = { compare: true }) {
  const sims = {}, failed = {};
  await Promise.all(PROCESSES.map(async (info) => {
    try { sims[info.id] = await createSim(info.id, opts); }
    catch (e) { failed[info.id] = e.message; console.error(`[showcase] ${info.id}:`, e); }
  }));
  const order = PROCESSES.map(p => p.id).filter(id => sims[id]);
  return { sims, failed, order };
}
