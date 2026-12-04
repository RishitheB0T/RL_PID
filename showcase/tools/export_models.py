# showcase/tools/export_models.py : trained agents -> JSON for the browser showcase
# ---------------------------------------------------------------
# Usage (from the project folder):
#     .\run showcase\tools\export_models.py            (CS1-3, the same agents as the STM32)
#     .\run showcase\tools\export_models.py cs2 improved_v6b_seed3
#
# Writes, per case study:
#   showcase/models/<case>.json      network weights, input scaling, gain mapping, PID settings
#   showcase/models/ref/<case>.json  Python reference traces the JS engine is checked against
#                                    (node showcase/engine/verify.mjs)
# The format is described in showcase/models/README.md.
# ---------------------------------------------------------------
import json, os, pickle, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from stable_baselines3 import PPO
from cases import load_case
from core.pid import PID
from core.tools import load_agent, run_test, score, completed, runs_folder, version_of, fixed, load_fixed_gains
from core.versions import VERSIONS, gain_ranges, ANCHOR_KP_FACTOR, ANCHOR_TI_FACTOR

OUT = os.path.join(ROOT, "showcase", "models")
DEFAULT_AGENTS = {"cs1": "improved_v6b_seed2", "cs2": "improved_v6b_seed3", "cs3": "improved_v6b_seed3"}


def f32(a):
    """float32 values as plain Python floats (they read back exactly as float32)."""
    return np.asarray(a, dtype=np.float32).astype(float).tolist()


def model_json(case, agent_name):
    folder = os.path.join(runs_folder(case.ID), agent_name)
    version = version_of(agent_name)
    model = PPO.load(os.path.join(folder, "model"), device="cpu")
    with open(os.path.join(folder, "vecnormalize.pkl"), "rb") as f:
        norm = pickle.load(f)
    net = model.policy.mlp_extractor.policy_net
    linears = [m for m in net if hasattr(m, "weight")] + [model.policy.action_net]
    layers = [{"W": f32(l.weight.detach().numpy()), "b": f32(l.bias.detach().numpy()),
               "act": "tanh" if i < len(linears) - 1 else "linear"} for i, l in enumerate(linears)]

    ranges = gain_ranges(version, case)
    if VERSIONS[version].ranges == "anchor":
        (pid0, span) = ranges
        gain_map = {"type": "anchor", "anchor": list(map(float, pid0)), "td_span": float(span),
                    "kp_factor": ANCHOR_KP_FACTOR, "ti_factor": ANCHOR_TI_FACTOR}
    else:
        gain_map = {"type": "linear", "low": list(map(float, ranges[0])), "high": list(map(float, ranges[1]))}

    env, _ = run_test(case, load_agent(case, agent_name), version)
    m = score(env)
    best = (load_fixed_gains(case.ID) or {}).get("best_fixed_pid")
    return {
        "format": "rlpid-model/1",
        "case_id": case.ID,
        "case_name": case.NAME,
        "agent": agent_name,
        "version": version,
        "obs": {"names": ["setpoint", "y_seen", "y_seen_prev"],
                "mean": np.asarray(norm.obs_rms.mean, float).tolist(),
                "var": np.asarray(norm.obs_rms.var, float).tolist(),
                "eps": float(norm.epsilon), "clip": float(norm.clip_obs)},
        "layers": layers,
        "action_clip": [-1.0, 1.0],
        "gain_map": gain_map,
        "pid": {"dt": float(case.DT), "u_limit": float(case.U_LIMIT), "y_limit": float(case.Y_LIMIT),
                "action_repeat": int(case.ACTION_REPEAT), "ki": "Kp/(tau_i+0.01)", "kd": "Kp*tau_d"},
        "fixed_pid": None if best is None else {k: float(best[k]) for k in ("Kp", "tau_i", "tau_d")},
        "expected": {"overshoot": float(m[0]), "settling": float(m[1]), "ise": float(m[2]),
                     "iae": float(m[3]), "completed": bool(completed(env))},
    }


# ===== reference traces =====
def env_trace(env, gains):
    """The step test as the Python environment ran it (indices from the last warm-up sample)."""
    s = env.case.WARMUP_STEPS - 1
    n = env.k + 1 - s
    return {"r": env.r[s:s + n].tolist(), "y": env.y[s:s + n].tolist(),
            "u": np.nan_to_num(env.u[s:s + n]).tolist(), "gains": gains.tolist()}


def scenario_trace(case, controller, n, events):
    """A scripted run with setpoint changes, kicks, load and parameter changes, simulated with
    the same plant equations as the JS engine (y[k+1] = A y[k] + B (u[k-d] + load[k]))."""
    def plant(params):
        p = case.Process(**params)
        return p.A, p.B, getattr(p, "d", 0)
    params = {}
    A, B, d = plant(params)
    pid = PID(case.DT, case.U_LIMIT)
    y, y_prev, r, load, pipe = 0.0, 0.0, 0.0, 0.0, [0.0] * d
    out = {"r": [], "y": [], "u": [], "Kp": [], "Ki": [], "Kd": []}
    for k in range(n):
        for ev in events.get(k, []):            # events act before sample k is computed
            kind, value = ev
            if kind == "setpoint":
                r = value
            elif kind == "kick":
                y += value
            elif kind == "load":
                load = value
            elif kind == "param":
                params = dict(params, **value)
                A, B, nd = plant(params)
                while len(pipe) < nd:            # longer delay: the oldest input is held longer
                    pipe.insert(0, pipe[0] if pipe else 0.0)
                while len(pipe) > nd:            # shorter delay: the oldest inputs are dropped
                    pipe.pop(0)
        if k % case.ACTION_REPEAT == 0:
            Kp, tau_i, tau_d, b = controller(np.array([r, y, y_prev], dtype=np.float32))
            Ki, Kd = Kp / (tau_i + 0.01), Kp * tau_d
        u = float(pid.control(r, y, Kp, Ki, Kd))
        for key, v in zip(out, (r, y, u, Kp, Ki, Kd)):
            out[key].append(float(v))
        pipe.append(u)
        ud = pipe.pop(0)
        y_prev, y = y, A * y + B * (ud + load)
        if abs(y) > case.Y_LIMIT:
            break
    return out


def scenario_events(case):
    """Setpoint up, kick, load on/off, a parameter change and a setpoint down."""
    H = 60 if case.DT < 1 else 40
    p = {"cs1": {"a": 1.2, "K": 0.9}, "cs2": {"K": 1.1, "delay": 0.5}, "cs3": {"pole": 1.1, "K": 0.9}}[case.ID]
    ev = {1: [("setpoint", 1.0)], H: [("kick", 0.3)], 2 * H: [("load", 0.5 if case.ID != "cs3" else 2.0)],
          3 * H: [("load", 0.0), ("param", p)], 4 * H: [("setpoint", 1.5)], 5 * H: [("setpoint", 0.5)]}
    return ev, 6 * H


def export(case_id, agent_name):
    case = load_case(case_id)
    os.makedirs(os.path.join(OUT, "ref"), exist_ok=True)
    mj = model_json(case, agent_name)
    with open(os.path.join(OUT, f"{case_id}.json"), "w") as f:
        json.dump(mj, f, separators=(",", ":"))

    agent = load_agent(case, agent_name)
    version = version_of(agent_name)
    fx = mj["fixed_pid"]
    ref = {"case_id": case_id, "agent": agent_name, "note": "index 0 = the last warm-up sample"}
    env, gains = run_test(case, agent, version)
    ref["step_rl"] = env_trace(env, gains)
    ref["step_rl"]["metrics"] = score(env).tolist()
    if fx:
        env, gains = run_test(case, fixed(fx["Kp"], fx["tau_i"], fx["tau_d"]), version)
        ref["step_fixed"] = env_trace(env, gains)
        ref["step_fixed"]["metrics"] = score(env).tolist()
    events, n = scenario_events(case)
    ref["scenario"] = {"events": {str(k): v for k, v in events.items()}, "n": n,
                       "rl": scenario_trace(case, agent, n, events)}
    with open(os.path.join(OUT, "ref", f"{case_id}.json"), "w") as f:
        json.dump(ref, f, separators=(",", ":"))
    e = mj["expected"]
    print(f"{case_id} {agent_name}: overshoot {e['overshoot']:.1f} %, settling {e['settling']:.2f}, "
          f"ISE {e['ise']:.3f}, IAE {e['iae']:.3f}")


if __name__ == "__main__":
    if len(sys.argv) > 2:
        export(sys.argv[1], sys.argv[2])
    else:
        for cid in (sys.argv[1:] or DEFAULT_AGENTS):
            export(cid, DEFAULT_AGENTS[cid])
