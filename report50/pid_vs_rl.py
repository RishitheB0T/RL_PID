# Classical PID vs RL-tuned PID on the five processes: step-test metrics and time responses.
import sys, os, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT); os.chdir(ROOT)
import numpy as np
from cases import load_case
from core.tools import load_agent, run_test, score, fixed, completed, load_fixed_gains

SEEDS = {"cs1": [f"improved_v6b_seed{i}" for i in range(5)], "cs2": [f"improved_v6b_seed{i}" for i in range(5)],
         "cs3": [f"improved_v6b_seed{i}" for i in range(5)], "cs4": [f"improved_v7b_seed{i}" for i in range(5)],
         "cs5": ["improved_v7b_seed0"]}
SHOW = {"cs1": "improved_v6b_seed2", "cs2": "improved_v6b_seed3", "cs3": "improved_v6b_seed3",
        "cs4": "improved_v7b_seed2", "cs5": "improved_v7b_seed0"}
OUT = {}
for cid, seeds in SEEDS.items():
    c = load_case(cid)
    res = {"dt": c.DT, "warm": c.WARMUP_STEPS, "step": c.TEST_SETPOINT - c.START_SETPOINT, "ctrl": {}}
    g = load_fixed_gains(cid)
    ctrls = [(n, fixed(*gains)) for n, gains in getattr(c, "CLASSICAL", [])]
    ctrls += [("Best fixed PID", fixed(*[g["best_fixed_pid"][k] for k in ("Kp", "tau_i", "tau_d", "b")])),
              ("Best fixed 2-DOF PID", fixed(*[g["best_fixed_2dof"][k] for k in ("Kp", "tau_i", "tau_d", "b")]))]
    for n, ctl in ctrls:
        env, _ = run_test(c, ctl)
        res["ctrl"][n] = dict(m=score(env).tolist(), ok=completed(env), y=env.y[:env.k + 1].tolist(), u=env.u[:env.k + 1].tolist())
    ms = []
    for s in seeds:
        env, gains = run_test(c, load_agent(c, s))
        ms.append(score(env))
        if s == SHOW[cid]:
            res["ctrl"]["RL agent (shown seed)"] = dict(m=score(env).tolist(), ok=completed(env), y=env.y[:env.k + 1].tolist(),
                                                        u=env.u[:env.k + 1].tolist(), gains=gains.tolist(), seed=s)
    res["rl_mean"] = np.mean(ms, axis=0).tolist(); res["rl_all"] = np.array(ms).tolist(); res["r"] = env.r.tolist()
    OUT[cid] = res
    print(cid, {k: np.round(v["m"], 3).tolist() for k, v in res["ctrl"].items()}, np.round(res["rl_mean"], 3))
json.dump(OUT, open(HERE + "/pid_vs_rl.json", "w"))
