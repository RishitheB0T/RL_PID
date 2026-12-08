import sys, json; sys.path.insert(0, "/home/user/work"); sys.path.insert(0, "/home/user/repo")
import numpy as np
from edge_pc import run, load_case, fixed, AGENTS
from core.tools import load_agent
E = json.load(open("/home/user/work/edge_pc.json")); K = json.load(open("/home/user/work/classical.json")); J = E["jitter_ms"]["median"]
OUT = {}
for cid, ag in AGENTS.items():
    c = load_case(cid); ctrl = load_agent(c, ag); comp = E[cid]["pc_compute_ms"]["median"]
    link = 2.0 if cid == "cs5" else 16.0
    R = {}
    for name, cl, lat in [("cl", fixed(*K[cid]["gains"]), 0.584), ("edge", ctrl, 0.584), ("pc", ctrl, link + comp + J)]:
        m, ok, env = run(c, cl, lambda k, L=lat: L / 1e3, "track")
        n = env.k + 1
        R[name] = dict(y=env.y[:n].tolist(), u=env.u[:n].tolist(), r=env.r[:n].tolist(), m=m.tolist())
    ref = {"cl": K[cid]["track"], "edge": E[cid]["edge"]["track"], "pc": E[cid]["pc_usb_fast" if cid == "cs5" else "pc_usb_ftdi"]["track"]}
    print(cid, {k: (np.round(R[k]["m"], 3).tolist(), np.round(ref[k], 3).tolist()) for k in R})
    OUT[cid] = R
json.dump(OUT, open("/home/user/work/servo.json", "w"))
