# showcase/tools/export_pendulum.py : the trained inverted-pendulum agent (CS4) -> JSON for the browser showcase
# ---------------------------------------------------------------
# Usage (from the project folder):
#     .\run showcase\tools\export_pendulum.py                       (the default agent below)
#     .\run showcase\tools\export_pendulum.py improved_v6b_seed1
#
# Writes
#   showcase/models/cs4.json      the same "rlpid-model/1" format as CS1-3 (showcase/models/README.md),
#                                 plus a "plant" block and a "controller" block for the cart-pole
#   showcase/models/ref/cs4.json  Python reference traces, every sample with the full cart-pole state,
#                                 so the JS engine can be checked against Python to about 1e-6
# CS1-3 are exported by showcase/tools/export_models.py.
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
CASE_ID = "cs4"
DEFAULT_AGENT = "improved_v7b_seed2"     # round 4, the seed with the best validation score (never the final test)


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
    (pid0, span) = gain_ranges(version, case)
    assert VERSIONS[version].ranges == "anchor"
    env, _ = run_test(case, load_agent(case, agent_name), version)
    m = score(env)
    # the comparison controller: the best fixed controller of the same form as the agent
    # (with a setpoint weight b if the agent chooses b, see CS4_TRAINING_LOG.md)
    best = load_fixed_gains(case.ID)["best_fixed_2dof" if VERSIONS[version].weight_b else "best_fixed_pid"]
    return {
        "format": "rlpid-model/1",
        "case_id": case.ID,
        "case_name": case.NAME,
        "agent": agent_name,
        "version": version,
        "obs": {"names": ["setpoint", "y_seen", "y_seen_prev"],
                "units": "degrees of tilt",
                "mean": np.asarray(norm.obs_rms.mean, float).tolist(),
                "var": np.asarray(norm.obs_rms.var, float).tolist(),
                "eps": float(norm.epsilon), "clip": float(norm.clip_obs)},
        "layers": layers,
        "action_clip": [-1.0, 1.0],
        "gain_map": dict({"type": "anchor", "anchor": list(map(float, pid0)), "td_span": float(span),
                          "kp_factor": ANCHOR_KP_FACTOR, "ti_factor": ANCHOR_TI_FACTOR},
                         # improved_v7: a 4th output, the setpoint weight b = (clip(a3) + 1) / 2, used as
                         # P = Kp * (b * r - y); without it b = 1
                         **({"b": {"type": "linear", "low": 0.0, "high": 1.0}} if VERSIONS[version].weight_b else {})),
        "pid": {"dt": float(case.DT), "u_limit": float(case.U_LIMIT), "y_limit": float(case.Y_LIMIT),
                "action_repeat": int(case.ACTION_REPEAT), "ki": "Kp/(tau_i+0.01)", "kd": "Kp*tau_d"},
        "fixed_pid": {k: float(best[k]) for k in ("Kp", "tau_i", "tau_d", "b")},
        "expected": {"overshoot": float(m[0]), "settling": float(m[1]), "ise": float(m[2]),
                     "iae": float(m[3]), "completed": bool(completed(env))},
        "test": {"warmup_steps": case.WARMUP_STEPS, "hold_steps": case.HOLD_STEPS,
                 "start_setpoint": case.START_SETPOINT, "test_setpoint": case.TEST_SETPOINT,
                 "train_range": list(case.TRAIN_RANGE)},
        "plant": {
            "type": "cartpole",
            "source": "Barto, Sutton & Anderson 1983; same numbers and equations as gymnasium CartPole-v1",
            "params": {"gravity": case.GRAVITY, "cart_mass": case.CART_MASS, "pole_mass": case.POLE_MASS,
                       "pole_half_length": case.POLE_HALF_LENGTH},
            "state": ["x (m, + right)", "v (m/s)", "phi (rad, + = pole leans right)", "w (rad/s)"],
            "initial_state": [0.0, 0.0, 0.0, 0.0],
            "equations": ["total = cart_mass + pole_mass",
                          "temp = (F + pole_mass*l*w^2*sin(phi)) / total",
                          "alpha = (g*sin(phi) - cos(phi)*temp) / (l*(4/3 - pole_mass*cos(phi)^2/total))",
                          "acc = temp - pole_mass*l*alpha*cos(phi)/total",
                          "d/dt (x, v, phi, w) = (v, acc, w, alpha)"],
            "integration": "one classic RK4 step per sample of dt, force F held constant over the sample",
            "output": "y = phi * 180/pi (tilt in degrees)",
            "force": "F = -u + load   (u = PID output in N; load = disturbance force on the cart in N, + right)",
            "fail": "|y| > y_limit (45 degrees): the pole has fallen",
            "disturbances": {"kick": "phi += value*pi/180 (the tilt jumps by value degrees)",
                             "tap": "w += value*pi/180 (the tilt rate jumps by value deg/s)",
                             "load": "constant extra force on the cart, value in N"},
            "note": "the cart position never affects the tilt (no friction), so the cart can drift away",
        },
        "controller": {"structure": "one PID on the tilt angle only (no cart-position loop)",
                       "error": "r - y, r = wanted tilt in degrees (0 = upright)",
                       "derivative": "on the measurement: -Kd*(y - y_prev)/dt, 0 on the very first sample",
                       "integral": "integral += Ki*e*dt, then clipped to +-u_limit",
                       "output": "u = Kp*(b*r - y) + integral - Kd*(y - y_prev)/dt, clipped to +-u_limit "
                                 "(b = setpoint weight, 1 unless the agent outputs it)",
                       "gain_units": "Kp in N/degree, tau_i and tau_d in s"},
    }


def state_trace(case, env):
    """Re-run the test's control inputs through a fresh process to record the full state at every sample."""
    p = case.Process()
    p.reset()
    s = case.WARMUP_STEPS - 1
    states = [list(p.state)]
    for k in range(s, env.k):
        p.step(env.u[k])
        states.append([float(v) for v in p.state])
    return states


def env_trace(case, env, gains):
    """The step test as the Python environment ran it (index 0 = the last warm-up sample).
    y[i] is the tilt at sample i, u[i] the PID output applied from sample i to i+1, gains[j] the gains
    of move j (used for samples 2j and 2j+1), state[i] = (x, v, phi, w) at sample i."""
    s = case.WARMUP_STEPS - 1
    n = env.k + 1 - s
    return {"r": env.r[s:s + n].tolist(), "y": env.y[s:s + n].tolist(),
            "u": np.nan_to_num(env.u[s:s + n]).tolist(), "gains": gains.tolist(),
            "state": state_trace(case, env)}


def scenario_events():
    """Balance upright, tap, kick, wind (load) on/off, a load on the cart (1.8 kg) and a longer pole, lean and come back."""
    return {1: [("setpoint", 0.0)], 25: [("tap", 60.0)], 100: [("kick", 4.0)],
            175: [("load", 2.0)], 250: [("load", 0.0)],
            300: [("param", {"cart_mass": 1.8, "pole_half_length": 0.7})],
            375: [("setpoint", 5.0)], 450: [("setpoint", -3.0)], 525: [("setpoint", 0.0)]}, 600


def scenario_trace(case, controller, events, n):
    """A scripted run. Events act before sample k is computed; gains are chosen when k % action_repeat == 0
    from the observation [r, y, y_prev]; then u = PID(r, y), then one plant step."""
    p = case.Process()
    y = p.reset()
    y_prev = y
    r = 0.0
    pid = PID(case.DT, case.U_LIMIT)
    out = {"r": [], "y": [], "u": [], "Kp": [], "Ki": [], "Kd": [], "b": [], "state": [], "obs": []}
    for k in range(n):
        for kind, value in events.get(k, []):
            if kind == "setpoint":
                r = value
            elif kind == "kick":
                y = p.bump(value)
            elif kind == "tap":
                y = p.tap(value)
            elif kind == "load":
                p.load = value
            elif kind == "param":
                for name, v in value.items():
                    setattr(p, {"cart_mass": "M", "pole_mass": "m", "pole_half_length": "l", "gravity": "g"}[name], v)
        obs = [r, y, y_prev]
        if k % case.ACTION_REPEAT == 0:
            Kp, tau_i, tau_d, b = controller(np.array(obs, dtype=np.float32))
            Ki, Kd = Kp / (tau_i + 0.01), Kp * tau_d
        u = float(pid.control(r, y, Kp, Ki, Kd, b))
        for key, v in zip(("r", "y", "u", "Kp", "Ki", "Kd", "b"), (r, y, u, Kp, Ki, Kd, b)):
            out[key].append(float(v))
        out["state"].append([float(v) for v in p.state])
        out["obs"].append([float(v) for v in obs])
        y_prev, y = y, float(p.step(u))
        if abs(y) > case.Y_LIMIT:
            break
    return out


def export(agent_name):
    case = load_case(CASE_ID)
    os.makedirs(os.path.join(OUT, "ref"), exist_ok=True)
    mj = model_json(case, agent_name)
    with open(os.path.join(OUT, f"{CASE_ID}.json"), "w") as f:
        json.dump(mj, f, separators=(",", ":"))

    agent = load_agent(case, agent_name)
    version = version_of(agent_name)
    fx = mj["fixed_pid"]
    ref = {"case_id": CASE_ID, "agent": agent_name, "note": "index 0 = the last warm-up sample"}
    env, gains = run_test(case, agent, version)
    ref["step_rl"] = env_trace(case, env, gains)
    ref["step_rl"]["metrics"] = score(env).tolist()
    env, gains = run_test(case, fixed(fx["Kp"], fx["tau_i"], fx["tau_d"], fx["b"]), version)
    ref["step_fixed"] = env_trace(case, env, gains)
    ref["step_fixed"]["metrics"] = score(env).tolist()
    events, n = scenario_events()
    ref["scenario"] = {"events": {str(k): v for k, v in events.items()}, "n": n,
                       "note": "events act before sample k; obs = what the agent saw at sample k",
                       "rl": scenario_trace(case, agent, events, n),
                       "fixed": scenario_trace(case, fixed(fx["Kp"], fx["tau_i"], fx["tau_d"], fx["b"]), events, n)}
    with open(os.path.join(OUT, "ref", f"{CASE_ID}.json"), "w") as f:
        json.dump(ref, f, separators=(",", ":"))
    e = mj["expected"]
    print(f"{CASE_ID} {agent_name}: overshoot {e['overshoot']:.1f} %, settling {e['settling']:.2f} s, "
          f"ISE {e['ise']:.3f}, IAE {e['iae']:.3f}")
    for who in ("rl", "fixed"):
        tr = ref["scenario"][who]
        print(f"  scenario ({who}): {len(tr['y'])} of {n} samples, max |tilt| {max(map(abs, tr['y'])):.2f} deg")


if __name__ == "__main__":
    export(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_AGENT)
