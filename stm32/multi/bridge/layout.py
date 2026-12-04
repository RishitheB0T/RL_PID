"""layout.py : the RAM block `hw_shared` of the multi-agent firmware (stm32/multi/hw_app.h), in Python.

Every field is 4 bytes, so ctypes lays it out exactly as the Cortex-M4 does. The board writes the
sizes into the block's header; Board.open() refuses a firmware whose sizes differ from these.
"""
import ctypes as C

MAGIC = 0x57484C52          # "RLHW"
LAYOUT = 2
RING_LEN = 256
MAX_PROCS = 4
MAX_PARAMS = 4

CMD = {"ping": 1, "switch": 2, "setpoint": 3, "kick": 4, "tap": 5, "impulse": 6, "load": 7, "noise": 8,
       "param": 9, "resetParams": 10, "controller": 11, "fixedGains": 12, "compare": 13, "reset": 14,
       "speed": 15, "pause": 16, "runAll": 17}
ERRORS = {0: "ok", -1: "unknown command", -2: "no such process", -3: "bad argument"}

REC_DECIDED, REC_RAN_AWAY, REC_TWIN, REC_TWIN_RAN_AWAY, REC_FIXED = 0x01, 0x02, 0x04, 0x08, 0x10
ST_RAN_AWAY, ST_COMPARE, ST_FIXED, ST_TWIN_RAN_AWAY = 0x01, 0x02, 0x04, 0x08


class Record(C.LittleEndianStructure):
    _fields_ = [("seq", C.c_uint32), ("k", C.c_uint32), ("proc", C.c_uint16), ("flags", C.c_uint16)] + \
               [(n, C.c_float) for n in ("r", "y", "y_seen", "u", "load", "Kp", "tau_i", "tau_d",
                                         "twin_y", "twin_u", "twin_Kp", "twin_tau_i", "twin_tau_d",
                                         "x", "theta", "twin_x", "twin_theta", "t", "b", "twin_b")]


METRIC_FIELDS = ("kind", "start", "elapsed", "step", "overshoot", "peak_deviation", "rise_time", "settling",
                 "settled", "iae", "ise", "total_iae", "total_ise", "effort")


class Metrics(C.LittleEndianStructure):
    _fields_ = [(n, C.c_float) for n in METRIC_FIELDS]


class Status(C.LittleEndianStructure):
    _fields_ = [("k", C.c_uint32), ("flags", C.c_uint32), ("t", C.c_float), ("setpoint", C.c_float),
                ("noise", C.c_float), ("load", C.c_float), ("params", C.c_float * MAX_PARAMS),
                ("fixed", C.c_float * 4), ("last_y", C.c_float), ("last_u", C.c_float),
                ("main", Metrics), ("twin", Metrics)]


class Info(C.LittleEndianStructure):
    _fields_ = [("id", C.c_char * 12), ("agent", C.c_char * 28), ("dt", C.c_float), ("default_speed", C.c_float),
                ("n_params", C.c_uint32), ("step_rl", C.c_float * 4), ("step_fixed", C.c_float * 4),
                ("step_rl_completed", C.c_uint32), ("step_fixed_completed", C.c_uint32),
                ("expected", C.c_float * 4), ("policy_cycles", C.c_uint32)]


class Shared(C.LittleEndianStructure):
    _fields_ = [(n, C.c_uint32) for n in ("magic", "layout", "size", "record_size", "ring_len", "n_procs",
                                          "sysclk_hz", "info_size", "status_size", "boot_done", "uptime_ms",
                                          "loops", "cpu_load_permille", "step_cycles_max", "cmd_seq", "cmd")] + \
              [("cmd_proc", C.c_int32), ("cmd_i", C.c_int32), ("cmd_f", C.c_float * 3), ("ack_seq", C.c_uint32),
               ("ack_result", C.c_int32), ("ack_k", C.c_uint32), ("active", C.c_uint32), ("paused", C.c_uint32),
               ("run_all", C.c_uint32), ("speed", C.c_float), ("status_seq", C.c_uint32),
               ("info", Info * MAX_PROCS), ("status", Status * MAX_PROCS), ("write_count", C.c_uint32),
               ("ring", Record * RING_LEN)]


def off(name):
    return getattr(Shared, name).offset


# the part read on every poll: from the heartbeat to the end of the status table + write_count
LIVE_START = off("uptime_ms")
LIVE_END = off("write_count") + 4
HEADER_SIZE = off("uptime_ms")


def nan_to_none(v):
    return None if v != v else v


def metrics_dict(m):
    d = {n: getattr(m, n) for n in METRIC_FIELDS}
    out = {"kind": ["start", "setpoint", "disturbance"][int(d["kind"]) if 0 <= d["kind"] < 3 else 0],
           "start": d["start"], "elapsed": d["elapsed"], "step": d["step"],
           "overshoot": nan_to_none(d["overshoot"]), "peakDeviation": d["peak_deviation"],
           "riseTime": nan_to_none(d["rise_time"]), "settling": d["settling"], "settled": d["settled"] > 0.5,
           "iae": d["iae"], "ise": d["ise"]}
    total = {"iae": d["total_iae"], "ise": d["total_ise"], "effort": d["effort"]}
    return out, total


def record_dict(r, proc_id):
    """A ring record as the engine's Sample (showcase/engine/API.md)."""
    twin = None
    if r.flags & REC_TWIN:
        twin = {"y": r.twin_y, "u": r.twin_u, "Kp": r.twin_Kp, "Ki": r.twin_Kp / (r.twin_tau_i + 0.01),
                "Kd": r.twin_Kp * r.twin_tau_d, "tau_i": r.twin_tau_i, "tau_d": r.twin_tau_d, "b": r.twin_b,
                "ranAway": bool(r.flags & REC_TWIN_RAN_AWAY)}
        if proc_id == "pendulum":
            twin["state"] = {"x": r.twin_x, "theta": r.twin_theta, "thetaDeg": r.twin_theta * 57.29577951308232}
    s = {"proc": proc_id, "k": r.k, "t": r.t, "r": r.r, "y": r.y, "ySeen": r.y_seen, "u": r.u, "load": r.load,
         "Kp": r.Kp, "Ki": r.Kp / (r.tau_i + 0.01), "Kd": r.Kp * r.tau_d, "tau_i": r.tau_i, "tau_d": r.tau_d, "b": r.b,
         "decided": bool(r.flags & REC_DECIDED), "controller": "fixed" if r.flags & REC_FIXED else "rl",
         "ranAway": bool(r.flags & REC_RAN_AWAY), "twin": twin}
    if proc_id == "pendulum":
        s["state"] = {"x": r.x, "theta": r.theta, "thetaDeg": r.theta * 57.29577951308232}
    return s
