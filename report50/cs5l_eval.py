# Computer-based RL-PID on CS5 with an agent TRAINED with the 16 ms link delay (runs/cs5l/improved_v7b_seed0).
# Evaluated exactly like edge_pc.py: nominal CS5 process, latency = 16 ms link + measured compute + measured jitter.
import sys, json, numpy as np
sys.argv = sys.argv[:1]
import edge_pc as E                         # importing does not run its main block
from cases import load_case
from core.tools import load_agent
from core.env import RLPIDEnv
from core.pid import PID

c5, c5l = load_case("cs5"), load_case("cs5l")
ctrl = load_agent(c5l, "improved_v7b_seed0")
out = {}
# 1. the cs5l process equals edge_pc's DelayedProcess with a constant 16.34 ms latency (anchor PID, both ways)
a = c5l.ANCHOR_2DOF
fixed = lambda obs: a
m1, ok1, _ = E.run(c5, fixed, lambda k: c5l.LATENCY, "track")
env = RLPIDEnv(c5l, "paper", test=True); obs, _ = env.reset()
while True:
    obs, _, te, tr, _ = env.step_gains(*a)
    if te or tr: break
out["check_same_model"] = [m1.tolist(), E.score(env).tolist()]
# 2. measured compute time of the new agent and fresh OS jitter
ts = E.pc_compute_times(c5, ctrl)
comp = dict(median=float(np.median(ts) * 1e3), p99=float(np.percentile(ts, 99) * 1e3), max=float(ts.max() * 1e3))
jit = E.timer_jitter(0.01, 3000) * 1e3
out["pc_compute_ms"] = comp; out["jitter_ms"] = dict(median=float(np.median(jit)), max=float(jit.max()))
lat = lambda k: (16.0 + comp["median"] + jit[k % len(jit)]) / 1e3
m, ok, env = E.run(c5, ctrl, lat, "track")
d, okd, envd = E.run(c5, ctrl, lat, "dist")
out["pc_usb_ftdi"] = dict(track=m.tolist(), track_ok=bool(ok), dist=d.tolist(), dist_ok=bool(okd),
                          y=env.y[:env.k + 1].tolist(), yd=envd.y[:envd.k + 1].tolist())
# 3. robustness: the three changed validation processes and 200 random processes, with the same latency
rng = np.random.default_rng(1); res = []
for i in range(200):
    p = {k: float(rng.uniform(*v)) for k, v in c5.TRAIN_PARAMS.items()}
    orig = c5.Process
    c5.Process = lambda p=p, orig=orig: orig(**p)
    mm, okk, _ = E.run(c5, ctrl, lat, "track")
    c5.Process = orig
    res.append((okk, mm.tolist()))
out["random200"] = dict(ok=sum(r[0] for r in res), ise_median=float(np.median([r[1][2] for r in res if r[0]])),
                        os_median=float(np.median([r[1][0] for r in res if r[0]])))
json.dump(out, open("/home/user/work/cs5l_eval.json", "w"))
print({k: v for k, v in out.items() if k not in ("pc_usb_ftdi",)})
print("track", out["pc_usb_ftdi"]["track"], ok, "dist", out["pc_usb_ftdi"]["dist"], okd)
