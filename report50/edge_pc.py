# Edge (controller on the STM32, next to the process) vs PC (controller on a PC that talks to the
# process over a USB link): what the extra loop delay does to setpoint tracking and disturbance rejection.
# Measured here: PC compute time of every agent, PC timer jitter. Taken from the board: STM32 decision time.
# Assumed (stated in the report): USB link round-trip times.
import sys, os, time, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT); os.chdir(ROOT)
import numpy as np, torch
torch.set_num_threads(1)
from cases import load_case
from core.tools import load_agent, run_test, score, fixed, completed
from core.env import RLPIDEnv

AGENTS = {"cs1": "improved_v6b_seed2", "cs2": "improved_v6b_seed3", "cs3": "improved_v6b_seed3",
          "cs4": "improved_v7b_seed2", "cs5": "improved_v7b_seed0"}
LOAD = {"cs1": 0.2, "cs2": 0.2, "cs3": 0.2 / 0.1727, "cs4": 1.0, "cs5": 0.005}
OUT = {}


class DelayedProcess:
    """Wraps a process: the command computed at sample k reaches the actuator `latency` seconds later.
    Over one sample the process gets the time-average of the commands active in that sample."""
    def __init__(self, proc, dt, latencies, load_at=None, load=0.0):
        self.p, self.dt, self.lat = proc, dt, latencies    # latencies: function k -> seconds
        self.load_at, self.load = load_at, load
        self.load_scale = 1.0

    def reset(self):
        self.k = 0; self.cmds = []          # (time the command arrives, value)
        return self.p.reset()

    def step(self, u):
        t0 = self.k * self.dt
        self.cmds.append((t0 + self.lat(self.k), float(u)))
        self.cmds.sort()
        # time-average of the command held by the actuator over [t0, t0+dt]
        t1 = t0 + self.dt
        cur = 0.0; avg = 0.0; tprev = t0
        active = [c for c in self.cmds if c[0] <= t0]
        if active: cur = active[-1][1]
        for ta, v in self.cmds:
            if t0 < ta < t1:
                avg += cur * (ta - tprev); tprev = ta; cur = v
        avg += cur * (t1 - tprev)
        avg /= self.dt
        keep = [c for c in self.cmds if c[0] > t0]
        last = [c for c in self.cmds if c[0] <= t1]
        self.cmds = ([last[-1]] if last else []) + [c for c in keep if c[0] > t1]
        d = self.load if (self.load_at is not None and self.k >= self.load_at) else 0.0
        self.k += 1
        return self.p.step(avg + d)

    def __getattr__(self, n):
        return getattr(self.p, n)


def run(case, ctrl, lat, mode):
    """mode 'track': the step test; 'dist': hold the setpoint, a load step arrives mid-way."""
    if mode == "track":
        env = RLPIDEnv(case, "paper", test=True)
        dp = DelayedProcess(case.Process(), case.DT, lat)
    else:
        sp = case.TEST_SETPOINT if case.ID in ("cs1", "cs2", "cs3") else 0.0
        hold = case.HOLD_STEPS * 2
        env = RLPIDEnv(case, "paper", test=True, levels=[sp], hold_steps=hold)
        dp = DelayedProcess(case.Process(), case.DT, lat, load_at=case.WARMUP_STEPS + hold // 2 - 1,
                            load=LOAD[case.ID] * (-1 if case.ID == "cs4" else 1))
    env.process = dp
    obs, _ = env.reset()
    while True:
        obs, _, te, tr, _ = env.step_gains(*ctrl(obs))
        if te or tr: break
    if mode == "track":
        return score(env), completed(env), env
    c = case; start = c.WARMUP_STEPS + (c.HOLD_STEPS * 2) // 2
    e = env.r[start: env.k + 1] - env.y[start: env.k + 1]
    return np.array([np.max(np.abs(e)), np.sum(np.abs(e)) * c.DT, np.sum(e ** 2) * c.DT]), completed(env), env


def pc_compute_times(case, ctrl, n=3000):
    env = RLPIDEnv(case, "paper", test=True); obs, _ = env.reset()
    for _ in range(100): ctrl(obs)
    ts = np.empty(n)
    for i in range(n):
        t = time.perf_counter(); ctrl(obs); ts[i] = time.perf_counter() - t
    return ts


def timer_jitter(period, n):
    """A PC loop that wants to run every `period` s: how late does each wake-up come?"""
    late = np.empty(n); nxt = time.perf_counter() + period
    for i in range(n):
        time.sleep(max(0.0, nxt - time.perf_counter()))
        late[i] = time.perf_counter() - nxt; nxt += period
    return late


if __name__ == "__main__":
    jit = timer_jitter(0.01, 3000)
    OUT["jitter_ms"] = dict(median=float(np.median(jit) * 1e3), p99=float(np.percentile(jit, 99) * 1e3),
                            max=float(jit.max() * 1e3), n=len(jit), period_ms=10)
    print("jitter", OUT["jitter_ms"])
    rng = np.random.default_rng(0)
    STM32_MS = 0.584                     # slowest measured network decision on the board (4 Dec 2026)
    LINK = {"usb_fast": 2.0, "usb_ftdi": 16.0}   # assumed round trips, ms (USB 1 ms frames; FTDI 16 ms timer)
    for cid, agent in AGENTS.items():
        case = load_case(cid); ctrl = load_agent(case, agent)
        ts = pc_compute_times(case, ctrl)
        comp = dict(median=float(np.median(ts) * 1e3), p99=float(np.percentile(ts, 99) * 1e3), max=float(ts.max() * 1e3))
        res = {"agent": agent, "dt_s": case.DT, "pc_compute_ms": comp}
        js = jit * 1e3
        lats = {
            "edge": lambda k: STM32_MS / 1e3,
            "pc_usb_fast": lambda k: (LINK["usb_fast"] + comp["median"] + js[k % len(js)]) / 1e3,
            "pc_usb_ftdi": lambda k: (LINK["usb_ftdi"] + comp["median"] + js[k % len(js)]) / 1e3,
        }
        for name, lat in lats.items():
            m, ok, env = run(case, ctrl, lat, "track")
            d, okd, envd = run(case, ctrl, lat, "dist")
            res[name] = dict(track=m.tolist(), track_ok=bool(ok), dist=d.tolist(), dist_ok=bool(okd),
                             y=env.y[:env.k + 1].tolist(), yd=envd.y[:envd.k + 1].tolist())
            if cid in ("cs1",) and name == "edge":
                res["r"] = env.r.tolist()
        # sweep of fixed extra latency (ms)
        sweep = {}
        for L in [0, 1, 2, 4, 6, 8, 10, 12, 16, 20, 25, 30, 40]:
            m, ok, _ = run(case, ctrl, lambda k, L=L: (STM32_MS if L == 0 else L) / 1e3, "track")
            d, okd, _ = run(case, ctrl, lambda k, L=L: (STM32_MS if L == 0 else L) / 1e3, "dist")
            sweep[L] = dict(track=m.tolist() if ok else None, dist=d.tolist() if okd else None)
        res["sweep"] = sweep
        # zero-latency check: must equal the normal Python step test
        m0, _, _ = run(case, ctrl, lambda k: 0.0, "track")
        env, _ = run_test(case, ctrl); res["check_zero_latency"] = [m0.tolist(), score(env).tolist()]
        OUT[cid] = res
        print(cid, comp, {k: (res[k]["track"], res[k]["dist"]) for k in lats})
    json.dump(OUT, open(HERE + "/edge_pc.json", "w"))
