"""board.py : the multi-agent firmware's RAM block, read and written through a link (links.py).

    board = Board(open_link("pyocd"), elf="stm32/multi/build/rlpid_multi.elf")
    board.command("switch", i=1)              # make CS2 the active process (instant)
    board.command("setpoint", f=(1.5,))
    samples, status = board.poll()            # new samples since the last poll + live status
"""
import ctypes, json, math, os, re, struct, time

import layout as L
from links import SRAM

HERE = os.path.dirname(os.path.abspath(__file__))
MULTI = os.path.dirname(HERE)
PROCESSES = json.load(open(os.path.join(MULTI, "processes.json"), encoding="utf-8"))
PROC_TABLE = {p["id"]: p for p in PROCESSES}


class BoardError(RuntimeError):
    pass


def find_address(link, elf=None):
    """Where hw_shared is: the link knows (host), the ELF's symbol table, the map file, or a RAM scan."""
    if getattr(link, "address", None):
        return link.address
    if elf and os.path.exists(elf):
        try:
            from elftools.elf.elffile import ELFFile      # comes with pyOCD
            with open(elf, "rb") as f:
                sym = ELFFile(f).get_section_by_name(".symtab").get_symbol_by_name("hw_shared")
            if sym:
                return sym[0]["st_value"]
        except ImportError:
            pass
        mp = os.path.splitext(elf)[0] + ".map"
        if os.path.exists(mp):
            m = re.search(r"0x([0-9a-f]+)\s+hw_shared\b", open(mp).read())
            if m:
                return int(m.group(1), 16)
    # scan RAM for the header: magic, layout, size
    want = struct.pack("<III", L.MAGIC, L.LAYOUT, ctypes.sizeof(L.Shared))
    for base in range(SRAM[0], SRAM[1], 0x2000):
        chunk = link.read(base, 0x2000 + 12)
        i = chunk.find(want)
        while i >= 0:
            if i % 4 == 0:
                return base + i
            i = chunk.find(want, i + 1)
    raise BoardError("the multi-agent firmware's RAM block was not found - is rlpid_multi flashed and running?")


def _f(v):
    return None if v != v else round(float(v), 6)


class Board:
    def __init__(self, link, elf=None, address=None):
        self.link = link
        self.addr = address or find_address(link, elf)
        self.lost = 0
        hdr = L.Shared.from_buffer_copy(link.read(self.addr, L.off("status")).ljust(ctypes.sizeof(L.Shared), b"\0"))
        checks = [("magic", L.MAGIC), ("layout", L.LAYOUT), ("size", ctypes.sizeof(L.Shared)),
                  ("record_size", ctypes.sizeof(L.Record)), ("ring_len", L.RING_LEN),
                  ("info_size", ctypes.sizeof(L.Info)), ("status_size", ctypes.sizeof(L.Status))]
        for name, want in checks:
            if getattr(hdr, name) != want:
                raise BoardError(f"firmware layout differs ({name} = {getattr(hdr, name)}, bridge expects {want}): "
                                 "rebuild and reflash stm32/multi, or update the bridge")
        for _ in range(200):                                   # the start-up step tests take a moment
            if self._u32("boot_done"):
                break
            time.sleep(0.05)
        hdr = L.Shared.from_buffer_copy(link.read(self.addr, L.off("status")).ljust(ctypes.sizeof(L.Shared), b"\0"))
        self.sysclk = hdr.sysclk_hz
        self.n = hdr.n_procs
        self.procs = []
        for i in range(self.n):
            inf = hdr.info[i]
            pid = inf.id.decode()
            table = PROC_TABLE.get(pid, {})
            us = lambda c: round(c * 1e6 / self.sysclk, 1) if self.sysclk and c else None
            step = lambda v, done: {"overshoot": _f(v[0]), "settling": _f(v[1]), "ise": _f(v[2]), "iae": _f(v[3]),
                                    "completed": bool(done)}
            self.procs.append({
                "id": pid, "index": i, "agent": inf.agent.decode() or None, "dt": _f(inf.dt),
                "defaultSpeed": _f(inf.default_speed),
                "paramKeys": [q["key"] for q in table.get("params", [])][:inf.n_params],
                "stepTest": {"rl": step(inf.step_rl, inf.step_rl_completed),
                             "fixed": step(inf.step_fixed, inf.step_fixed_completed)},
                "expected": None if inf.expected[0] != inf.expected[0] else
                {"overshoot": _f(inf.expected[0]), "settling": _f(inf.expected[1]), "ise": _f(inf.expected[2]),
                 "iae": _f(inf.expected[3])},
                "policyCycles": inf.policy_cycles or None, "policyUs": us(inf.policy_cycles)})
        self.by_id = {p["id"]: p for p in self.procs}
        self.next_seq = max(0, self._u32("write_count") - (L.RING_LEN - 16))   # start with what the ring holds

    # ----- low level
    def _u32(self, field):
        return struct.unpack("<I", self.link.read(self.addr + L.off(field), 4))[0]

    def proc_index(self, proc):
        if proc is None or proc == -1:
            return -1
        if isinstance(proc, int):
            return proc
        if proc not in self.by_id:
            raise BoardError(f"no process {proc!r} on the board (it has {', '.join(self.by_id)})")
        return self.by_id[proc]["index"]

    # ----- PC -> board
    def command(self, name, proc=None, i=0, f=(), timeout=2.0):
        """Run one command on the board (layout.CMD); returns the sample index it took effect at."""
        if name not in L.CMD:
            raise BoardError(f"unknown command {name}")
        ack = self._u32("ack_seq")
        fs = list(f) + [math.nan] * (3 - len(f))
        args = struct.pack("<Iii3f", L.CMD[name], self.proc_index(proc), int(i), *fs)
        self.link.write(self.addr + L.off("cmd"), args)              # the arguments first ...
        self.link.write(self.addr + L.off("cmd_seq"), struct.pack("<I", (ack + 1) & 0xFFFFFFFF))  # ... then go
        t0 = time.monotonic()
        while True:
            raw = self.link.read(self.addr + L.off("ack_seq"), 12)
            seq, res, k = struct.unpack("<IiI", raw)
            if seq == (ack + 1) & 0xFFFFFFFF:
                if res != 0:
                    raise BoardError(f"{name}: {L.ERRORS.get(res, res)}")
                return k
            if time.monotonic() - t0 > timeout:
                raise BoardError(f"{name}: the board did not answer (is the firmware running?)")
            time.sleep(0.001 if self.link.fast else 0.05)

    # ----- board -> PC
    def poll(self):
        """New samples since the last poll (oldest first) and the live status."""
        for _ in range(5):                                    # status under the sequence lock
            raw = self.link.read(self.addr + L.LIVE_START, L.LIVE_END - L.LIVE_START)
            sh = L.Shared.from_buffer_copy(bytes(L.LIVE_START) + raw + bytes(ctypes.sizeof(L.Shared) - L.LIVE_END))
            if sh.status_seq % 2 == 0 and self._u32("status_seq") == sh.status_seq:
                break
        wc = sh.write_count
        if wc < self.next_seq:                                # the board was reset
            self.next_seq = max(0, wc - (L.RING_LEN - 16))
        if wc - self.next_seq > L.RING_LEN - 16:              # we fell behind: skip what was overwritten
            skip = wc - (L.RING_LEN - 16) - self.next_seq
            self.lost += skip
            self.next_seq += skip
        samples = []
        seq = self.next_seq
        while seq < wc:
            i0 = seq % L.RING_LEN
            n = min(wc - seq, L.RING_LEN - i0)
            raw = self.link.read(self.addr + L.off("ring") + i0 * ctypes.sizeof(L.Record), n * ctypes.sizeof(L.Record))
            for j in range(n):
                r = L.Record.from_buffer_copy(raw, j * ctypes.sizeof(L.Record))
                if r.seq == seq + j and r.proc < self.n:
                    samples.append(L.record_dict(r, self.procs[r.proc]["id"]))
                else:
                    self.lost += 1
            seq += n
        self.next_seq = wc
        return samples, self._status(sh)

    def _status(self, sh):
        procs = {}
        for i, p in enumerate(self.procs):
            st = sh.status[i]
            seg, tot = L.metrics_dict(st.main)
            twin = None
            if st.flags & L.ST_COMPARE:
                tseg, ttot = L.metrics_dict(st.twin)
                twin = {"segment": tseg, "total": ttot, "controller": "rl" if st.flags & L.ST_FIXED else "fixed",
                        "ranAway": bool(st.flags & L.ST_TWIN_RAN_AWAY)}
            procs[p["id"]] = {
                "k": st.k, "t": st.t, "setpoint": st.setpoint, "noise": st.noise, "load": st.load,
                "params": {key: st.params[j] for j, key in enumerate(p["paramKeys"])},
                "fixedGains": {"Kp": st.fixed[0], "tau_i": st.fixed[1], "tau_d": st.fixed[2], "b": st.fixed[3]},
                "controller": "fixed" if st.flags & L.ST_FIXED else "rl", "compare": bool(st.flags & L.ST_COMPARE),
                "ranAway": bool(st.flags & L.ST_RAN_AWAY),
                "metrics": {"segment": seg, "total": tot, "twin": twin}}
        return {"active": self.procs[sh.active]["id"] if sh.active < self.n else None, "speed": sh.speed,
                "paused": bool(sh.paused), "runAll": bool(sh.run_all), "uptimeMs": sh.uptime_ms,
                "cpuLoad": sh.cpu_load_permille / 10.0,
                "stepUsMax": round(sh.step_cycles_max * 1e6 / self.sysclk, 1) if self.sysclk else None,
                "lost": self.lost, "procs": procs}
