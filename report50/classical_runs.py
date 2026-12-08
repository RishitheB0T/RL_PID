# Classical PID on the same tracking and load tests as edge_pc.py (controller next to the process: 0.584 ms).
import sys, json
sys.path.insert(0, "/home/user/work")
from edge_pc import run, load_case, fixed, run_test, score, completed
from core.tools import load_fixed_gains
OUT = {}
for cid in ["cs1", "cs2", "cs3", "cs4", "cs5"]:
    case = load_case(cid)
    if cid in ("cs1", "cs2", "cs3"):
        rules = []
        for n, g in case.CLASSICAL:
            env, _ = run_test(case, fixed(*g))
            if completed(env): rules.append((score(env)[2], n, list(g)))
        _, name, gains = min(rules)
    else:
        g = load_fixed_gains(cid)["best_fixed_pid"]; name = "fixed PID b=1"; gains = [g["Kp"], g["tau_i"], g["tau_d"]]
    ctrl = fixed(*gains)
    lat = lambda k: 0.584e-3
    m, ok, env = run(case, ctrl, lat, "track")
    d, okd, envd = run(case, ctrl, lat, "dist")
    OUT[cid] = dict(name=name, gains=gains, track=m.tolist(), track_ok=bool(ok), dist=d.tolist(), dist_ok=bool(okd),
                    y=env.y[:env.k + 1].tolist(), yd=envd.y[:envd.k + 1].tolist(), r=env.r.tolist(), rd=envd.r.tolist())
    print(cid, name, [round(x, 3) for x in m], [round(x, 4) for x in d], ok, okd)
json.dump(OUT, open("/home/user/work/classical.json", "w"))
