# stm32/multi/verify_multi.py : check the multi-agent C code against Python and the browser engine
# ---------------------------------------------------------------
# Usage (from the project folder; needs gcc, and node for check 2):
#     python stm32/multi/verify_multi.py
#
# 1. C vs Python: the step tests (RL agent and best fixed PID) and the scripted scenario of
#    showcase/models/ref/<case>.json, with the tolerances of showcase/engine/verify.mjs.
# 2. C vs the browser engine (showcase/engine, run with node): long interactive sessions on all four
#    processes - setpoint changes, kicks, taps, impulses, load, noise, parameter changes, controller
#    swaps, the comparison twin switched on and off, resets - sample by sample, plus live metrics.
# The C code is the one the firmware runs (hw_core.c + hw_models.c), compiled with the PC's gcc.
# ---------------------------------------------------------------
import json, math, os, random, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BUILD = os.path.join(HERE, "build")
EXE = os.path.join(BUILD, "hw_cli.exe" if os.name == "nt" else "hw_cli")
failures = 0
PY_PARAM = {"cart_mass": "mCart", "pole_mass": "mPole", "pole_half_length": "length", "friction": "friction"}


def build():
    os.makedirs(BUILD, exist_ok=True)
    subprocess.run(["gcc", "-O2", "-std=c99", "-Wall", "-Wno-unused-result", "-I", HERE, os.path.join(HERE, "host", "hw_cli.c"),
                    os.path.join(HERE, "hw_core.c"), os.path.join(HERE, "hw_models.c"), "-o", EXE, "-lm"], check=True)


def run(prog, script):
    out = subprocess.run(prog, input=script, capture_output=True, text=True, check=True).stdout
    return [[float(v) if v not in ("NaN", "nan", "-nan") else math.nan for v in l.split()[1:]]
            for l in out.splitlines() if l.strip()]


def c_run(script):
    return run([EXE], script)


def js_run(script):
    return run(["node", os.path.join(HERE, "host", "engine_cli.mjs")], script)


def check(label, a, b, tol):
    global failures
    n = min(len(a), len(b))
    worst = 0.0
    for x, y in zip(a[:n], b[:n]):
        if math.isnan(x) and math.isnan(y):
            continue
        worst = max(worst, abs(x - y) if not (math.isnan(x) or math.isnan(y)) else math.inf)
    ok = worst <= tol and len(a) >= len(b)
    failures += not ok
    print(f"  {'ok  ' if ok else 'FAIL'} {label:40s} max diff {worst:.2e} over {n} samples"
          + ("" if len(a) >= len(b) else f" (C stopped early: {len(a)} < {len(b)})"))


def python_checks():
    print("1. C (as on the STM32) vs Python reference traces")
    for pid, case in (("cs1", "cs1"), ("cs2", "cs2"), ("cs3", "cs3"), ("pendulum", "cs4")):
        path = os.path.join(ROOT, "showcase", "models", "ref", f"{case}.json")
        if not os.path.exists(path):
            print(f"  {pid}: no reference trace yet, skipped")
            continue
        ref = json.load(open(path))
        print(f" {pid} ({ref['agent']})")
        for ctrl, key in ((0, "step_rl"), (1, "step_fixed")):
            rows = c_run(f"sim {pid} {ctrl} 0 1 step 1 setpoint {ref[key]['r'][-1]} step 200 metrics")
            s = [r for r in rows if len(r) == 17]
            m = rows[-1]
            check(f"step test {'rl' if ctrl == 0 else 'fixed'}: output y", [r[2] for r in s], ref[key]["y"], 1e-5)
            check(f"step test {'rl' if ctrl == 0 else 'fixed'}: control u", [r[4] for r in s][:-1], ref[key]["u"][:-1], 1e-4)
            check(f"step test {'rl' if ctrl == 0 else 'fixed'}: metrics", [m[4], m[7], m[10], m[9]],
                  ref[key]["metrics"][:4], 1e-3)
            if ctrl == 0 and len(ref[key]["gains"][0]) > 3:   # an agent that also sets the setpoint weight b
                check("step test rl: setpoint weight b", [r[15] for r in s if r[9]], [g[3] for g in ref[key]["gains"]], 1e-5)
        sc = ref["scenario"]
        script = [f"sim {pid} 0 1 1"]
        for k in range(sc["n"]):
            for kind, value in sc["events"].get(str(k), []):
                if kind == "param":     # the pendulum's Python names -> the engine's names
                    script += [f"param {PY_PARAM.get(key, key)} {v}" for key, v in value.items()]
                elif kind == "setpoint":  # Python changes the setpoint exactly at that sample
                    script.append(f"setpointnow {value}")
                else:
                    script.append(f"{kind} {value}")     # kick, tap, load
            script.append("step 1")
        s = c_run("\n".join(script))
        check("scenario: output y", [r[2] for r in s], sc["rl"]["y"], 1e-5)
        check("scenario: control u", [r[4] for r in s], sc["rl"]["u"], 1e-4)
        check("scenario: Kp", [r[6] for r in s], sc["rl"]["Kp"], 1e-4)


def session(pid, rnd):
    """A random interactive session, as a person would click through it on the page."""
    proc = next(p for p in json.load(open(os.path.join(HERE, "processes.json"))) if p["id"] == pid)
    has_model = os.path.exists(os.path.join(ROOT, "showcase", "models", f"{proc.get('caseId', pid)}.json"))
    lo, hi = proc["setpointRange"]
    d = proc["disturbances"]
    s = [f"sim {pid} 0 1 7"]
    if not has_model:      # the engine has no fixed PID for a model-less pendulum; use the C fallback
        s.append("fixed 8 0.1 0.08")
    s += ["step 5", f"setpoint {proc['testStep']}", "step 120", "metrics"]
    for _ in range(14):
        e = rnd.choice(["setpoint", "kick", "impulse", "load", "noise", "param", "controller", "compare",
                        "tap", "reset", "resetparams"])
        if e == "setpoint": s.append(f"setpoint {rnd.uniform(lo, hi):.3f}")
        elif e == "kick": s.append(f"kick {d['kick'] * rnd.choice([-1, 1]):.3f}")
        elif e == "impulse": s.append(f"impulse {d['impulse'] * rnd.uniform(-1, 1):.3f} 0")
        elif e == "load": s.append(f"load {d['load'] * rnd.uniform(-1, 1):.3f}")
        elif e == "noise": s.append(f"noise {rnd.choice([0, 0.01, 0.02])}")
        elif e == "param":
            q = rnd.choice(proc["params"])
            s.append(f"param {q['key']} {q['min'] + rnd.randint(0, int(round((q['max'] - q['min']) / q['step']))) * q['step']:.4f}")
        elif e == "controller": s.append(f"controller {rnd.randint(0, 1)}")
        elif e == "compare": s.append(f"compare {rnd.randint(0, 1)}")
        elif e == "tap" and pid == "pendulum": s.append(f"tap {d['tap'] * rnd.choice([-1, 1])}")
        elif e == "reset": s.append("reset")
        elif e == "resetparams": s.append("resetparams")
        s += [f"step {rnd.randint(20, 120)}", "metrics"]
    return "\n".join(s)


def engine_checks():
    print("2. C (as on the STM32) vs the browser engine (showcase/engine)")
    if not shutil.which("node"):
        print("  node not installed: skipped")
        return
    rnd = random.Random(2026)
    for pid in ("cs1", "cs2", "cs3", "pendulum"):
        for i in range(3):
            script = session(pid, rnd)
            c, j = c_run(script), js_run(script)
            cs = [r for r in c if len(r) == 17]          # "s" lines: one per sample
            js = [r for r in j if len(r) == 17]
            cm = [r for r in c if len(r) == 14]          # "m" lines: live metrics
            jm = [r for r in j if len(r) == 14]
            tag = f"{pid} session {i + 1}:"
            check(f"{tag} output y", [r[2] for r in cs], [r[2] for r in js], 1e-5)
            check(f"{tag} control u", [r[4] for r in cs], [r[4] for r in js], 1e-4)
            check(f"{tag} twin output", [r[10] for r in cs], [r[10] for r in js], 1e-5)
            check(f"{tag} setpoint weight b", [v for r in cs for v in r[15:17]], [v for r in js for v in r[15:17]], 1e-6)
            # relative to the size of each metric: the effort (sum of |du|) grows to ~60 on the pendulum
            check(f"{tag} live metrics (relative)", [v / max(1.0, abs(w)) for r, q in zip(cm, jm) for v, w in zip(r, q)],
                  [w / max(1.0, abs(w)) for q in jm for w in q], 1e-4)


if __name__ == "__main__":
    build()
    python_checks()
    engine_checks()
    print("\n" + (f"{failures} check(s) FAILED" if failures else "all checks passed"))
    sys.exit(1 if failures else 0)
