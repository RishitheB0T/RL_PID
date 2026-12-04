"""bridge.py : the live link between the STM32 (all four agents) and the browser showcase.

    python stm32/multi/bridge/bridge.py                 (board on the ST-LINK; tries pyocd, openocd, cubeprog)
    python stm32/multi/bridge/bridge.py --link host     (no board: the same C code on this PC, needs gcc)
    python stm32/multi/bridge/bridge.py --link renode   (no board: the real firmware on a simulated board)
then open http://localhost:8000/live/  (the page the bridge serves from the showcase folder).

  browser  <--- WebSocket ws://localhost:8765 (JSON) --->  bridge  <--- SWD (debug cable) --->  STM32
The bridge reads new samples and the live status from the board's RAM about 30 times a second and
sends them to every open page; a page's commands (switch process, setpoint, disturbances, ...)
go into the board's mailbox. Message format: stm32/multi/README.md, "WebSocket protocol".
Needs: pip install websockets pyocd
"""
import argparse, asyncio, collections, functools, http.server, json, math, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from links import open_link, LinkError
from board import Board, BoardError

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
DEFAULT_ELF = os.path.join(ROOT, "stm32", "multi", "build", "rlpid_multi.elf")
HISTORY = 3000                      # samples per process kept for pages that connect later


def clean(o):
    """JSON without NaN (not valid JSON): NaN -> null."""
    if isinstance(o, float):
        return None if math.isnan(o) or math.isinf(o) else o
    if isinstance(o, dict):
        return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    return o


class Bridge:
    def __init__(self, board, link_name, interval):
        self.board = board
        self.link_name = link_name
        self.interval = interval
        self.pool = ThreadPoolExecutor(max_workers=1)   # one thread owns the debug link
        self.clients = set()
        self.history = {p["id"]: collections.deque(maxlen=HISTORY) for p in board.procs}
        self.status = None
        self.events = {p["id"]: collections.deque(maxlen=500) for p in board.procs}

    async def call(self, fn, *a, **kw):
        return await asyncio.get_running_loop().run_in_executor(self.pool, functools.partial(fn, *a, **kw))

    def hello(self):
        return {"type": "hello", "link": self.link_name, "board": {"sysclkHz": self.board.sysclk,
                "address": hex(self.board.addr)}, "processes": self.board.procs, "status": self.status,
                "history": {k: list(v) for k, v in self.history.items()},
                "events": {k: list(v) for k, v in self.events.items()}}

    async def send_all(self, msg):
        if not self.clients:
            return
        text = json.dumps(clean(msg), separators=(",", ":"))
        await asyncio.gather(*(c.send(text) for c in list(self.clients)), return_exceptions=True)

    async def poll_loop(self):
        failures = 0
        while True:
            t0 = time.monotonic()
            try:
                samples, status = await self.call(self.board.poll)
                failures = 0
            except Exception as e:                     # cable pulled, board reset, ...
                failures += 1
                await self.send_all({"type": "error", "message": f"reading the board failed: {e}"})
                await asyncio.sleep(min(2.0, 0.2 * failures))
                continue
            for s in samples:
                self.history[s["proc"]].append(s)
            self.status = status
            await self.send_all({"type": "tick", "samples": samples, "status": status})
            await asyncio.sleep(max(0.0, self.interval - (time.monotonic() - t0)))

    async def run_command(self, msg):
        """A page's command -> the board's mailbox. Returns the ack message."""
        cmd = msg.get("cmd")
        proc = msg.get("proc")
        v = msg.get("value")
        b = self.board
        if cmd == "switch":
            k = await self.call(b.command, "switch", i=b.proc_index(proc))
            proc = None
        elif cmd in ("setpoint", "kick", "tap", "load", "noise"):
            k = await self.call(b.command, cmd, proc, f=(float(v),))
        elif cmd == "impulse":
            k = await self.call(b.command, "impulse", proc, f=(float(v), float(msg.get("seconds") or 0)))
        elif cmd == "param":
            pid = proc or self.status["active"]
            keys = b.by_id[pid]["paramKeys"]
            if msg.get("key") not in keys:
                raise BoardError(f"{pid} has no parameter {msg.get('key')!r} ({', '.join(keys)})")
            k = await self.call(b.command, "param", proc, i=keys.index(msg["key"]), f=(float(v),))
        elif cmd == "resetParams":
            k = await self.call(b.command, "resetParams", proc)
        elif cmd == "controller":
            if v not in ("rl", "fixed"):
                raise BoardError("controller must be 'rl' or 'fixed'")
            k = await self.call(b.command, "controller", proc, i=0 if v == "rl" else 1)
        elif cmd == "fixedGains":
            k = await self.call(b.command, "fixedGains", proc, f=(float(msg["Kp"]), float(msg["tau_i"]), float(msg["tau_d"])))
        elif cmd in ("compare", "pause", "runAll"):
            k = await self.call(b.command, cmd, proc, i=1 if v else 0)
        elif cmd == "reset":
            sp = msg.get("setpoint")
            k = await self.call(b.command, "reset", proc, i=0 if sp is None else 1, f=(0.0 if sp is None else float(sp),))
            pid = proc or self.status["active"]
            self.history[pid].clear()
            self.events[pid].clear()
        elif cmd == "speed":
            k = await self.call(b.command, "speed", f=(float(v),))
        elif cmd == "ping":
            k = await self.call(b.command, "ping")
        else:
            raise BoardError(f"unknown command {cmd!r}")
        pid = proc or (self.status or {}).get("active")
        if cmd in ("setpoint", "kick", "tap", "impulse", "load", "noise", "param", "controller") and pid:
            ev = {"proc": pid, "k": k, "kind": cmd, "value": v if cmd != "param" else {"key": msg["key"], "value": v}}
            self.events[pid].append(ev)
            await self.send_all({"type": "event", **ev})
        return {"type": "ack", "id": msg.get("id"), "ok": True, "k": k}

    async def handler(self, ws):
        self.clients.add(ws)
        try:
            await ws.send(json.dumps(clean(self.hello()), separators=(",", ":")))
            async for text in ws:
                try:
                    msg = json.loads(text)
                    reply = await self.run_command(msg)
                except Exception as e:
                    reply = {"type": "ack", "id": (msg if isinstance(msg, dict) else {}).get("id"), "ok": False,
                             "error": str(e)}
                await ws.send(json.dumps(clean(reply)))
        except Exception:
            pass
        finally:
            self.clients.discard(ws)


def serve_static(port):
    """The showcase folder over http://localhost:<port>/ (the page and the engine are ES modules)."""
    root = os.path.join(ROOT, "showcase")
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=root)
    handler.log_message = lambda *a: None
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


async def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--link", default="auto", choices=["auto", "pyocd", "openocd", "cubeprog", "host", "renode"])
    ap.add_argument("--elf", default=DEFAULT_ELF, help="the flashed firmware (to find the RAM block)")
    ap.add_argument("--address", type=lambda s: int(s, 0), help="address of hw_shared, if known")
    ap.add_argument("--ws-port", type=int, default=8765)
    ap.add_argument("--http-port", type=int, default=8000, help="0 = do not serve the page")
    ap.add_argument("--rate", type=float, default=30, help="board reads per second")
    a = ap.parse_args()
    try:
        import websockets
        from websockets.asyncio.server import serve
    except ImportError:
        sys.exit("pip install websockets")

    print(f"connecting to the board ({a.link}) ...")
    try:
        link = open_link(a.link, a.elf)
        board = Board(link, a.elf, a.address)
    except (LinkError, BoardError) as e:
        sys.exit(str(e))
    print(f"found the RAM block at {hex(board.addr)} through {link.name}; on the chip:")
    for p in board.procs:
        st = p["stepTest"]["rl"]
        exp = p["expected"] or {}
        print(f"  {p['id']:9s} {p['agent'] or '(no model: fixed PID)':22s} step test on the chip: "
              f"overshoot {st['overshoot']:.1f} % ISE {st['ise']:.3f}"
              + (f"   (Python: {exp['overshoot']:.1f} % / {exp['ise']:.3f})" if exp else "")
              + (f"   network {p['policyUs']} us" if p["policyUs"] else ""))
    rate = a.rate if link.fast else min(a.rate, 2)
    bridge = Bridge(board, link.name, 1.0 / rate)
    if a.http_port:
        serve_static(a.http_port)
        print(f"open http://localhost:{a.http_port}/live/   (the live page)")
    async with serve(bridge.handler, "127.0.0.1", a.ws_port, max_size=2**22):
        print(f"WebSocket on ws://localhost:{a.ws_port}   (Ctrl+C to stop)")
        await bridge.poll_loop()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
