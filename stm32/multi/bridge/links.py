"""links.py : ways to read and write the board's RAM while its program runs.

Every link has   read(addr, n) -> bytes,   write(addr, data: bytes),   close(),   name.
  pyocd     the ST-LINK through pyOCD (pip install pyocd). Fast (~1-5 ms per read). Recommended.
  openocd   the ST-LINK through the OpenOCD that comes with STM32CubeIDE (no extra install).
  cubeprog  STM32_Programmer_CLI (comes with STM32CubeIDE). Works everywhere but slow (~0.5 s per
            access): fine for trying commands, too slow for a smooth live plot.
  host      no board: the same C code (hw_app.c, hw_core.c, hw_models.c) compiled on this PC with gcc
            and run in a thread. The bridge talks to it exactly as to the board.
  renode    no board: the real firmware (rlpid_multi.elf) on a simulated STM32F4 Discovery (Renode).
All of them attach WITHOUT halting or resetting the chip: the program keeps running.
"""
import ctypes, glob, os, re, shutil, socket, struct, subprocess, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
MULTI = os.path.dirname(HERE)
BUILD = os.path.join(MULTI, "build")
SRAM = (0x20000000, 0x20000000 + 128 * 1024)


class LinkError(RuntimeError):
    pass


# ---------------------------------------------------------------- pyOCD
class PyOCDLink:
    name = "pyocd"
    fast = True

    def __init__(self, frequency=4_000_000):
        try:
            from pyocd.core.helpers import ConnectHelper
        except ImportError:
            raise LinkError("pyOCD is not installed: pip install pyocd")
        # "cortex_m" = any Cortex-M: memory access needs no chip-specific pack. attach = no halt, no reset.
        self.session = ConnectHelper.session_with_chosen_probe(
            blocking=False, return_first=True,
            options={"connect_mode": "attach", "target_override": "cortex_m", "frequency": frequency,
                     "resume_on_disconnect": True, "auto_unlock": False})
        if self.session is None:
            raise LinkError("no ST-LINK found by pyOCD (is the board plugged in, and STM32CubeIDE's debugger closed?)")
        self.session.open()
        self.target = self.session.board.target

    def read(self, addr, n):
        words = self.target.read_memory_block32(addr, (n + 3) // 4)
        return struct.pack("<%dI" % len(words), *words)[:n]

    def write(self, addr, data):
        self.target.write_memory_block32(addr, list(struct.unpack("<%dI" % (len(data) // 4), data)))

    def close(self):
        try:
            self.session.close()
        except Exception:
            pass


# ---------------------------------------------------------------- OpenOCD (TCL port)
def _cubeide_glob(pattern):
    hits = sorted(glob.glob(os.path.join(r"C:\ST", "STM32CubeIDE_*", "STM32CubeIDE", "plugins", pattern)))
    return hits[-1] if hits else None


class OpenOCDLink:
    name = "openocd"
    fast = True

    def __init__(self, port=6666, start=True):
        self.proc = None
        if start and not self._listening(port):
            exe = shutil.which("openocd")
            scripts = None
            plugin = _cubeide_glob("com.st.stm32cube.ide.mcu.externaltools.openocd*")
            if plugin:
                exe = os.path.join(plugin, "tools", "bin", "openocd.exe")
            dbg = _cubeide_glob("com.st.stm32cube.ide.mcu.debug.openocd*")
            if dbg:
                scripts = os.path.join(dbg, "resources", "openocd", "st_scripts")
            if not exe or not os.path.exists(exe):
                raise LinkError("OpenOCD not found (STM32CubeIDE in C:\\ST, or openocd on the PATH)")
            iface = "interface/stlink-dap.cfg" if scripts else "interface/stlink.cfg"
            cmd = [exe] + (["-s", scripts] if scripts else []) + [
                "-f", iface, "-f", "target/stm32f4x.cfg",
                "-c", "gdb_port disabled", "-c", "telnet_port disabled", "-c", f"tcl_port {port}", "-c", "init"]
            self.proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            for _ in range(100):
                if self._listening(port):
                    break
                if self.proc.poll() is not None:
                    raise LinkError("OpenOCD stopped: " + self.proc.stderr.read().decode(errors="replace")[-800:])
                time.sleep(0.1)
        self.sock = socket.create_connection(("127.0.0.1", port), timeout=5)

    @staticmethod
    def _listening(port):
        try:
            socket.create_connection(("127.0.0.1", port), timeout=0.3).close()
            return True
        except OSError:
            return False

    def _cmd(self, text):
        self.sock.sendall(text.encode() + b"\x1a")
        buf = b""
        while not buf.endswith(b"\x1a"):
            chunk = self.sock.recv(65536)
            if not chunk:
                raise LinkError("OpenOCD closed the connection")
            buf += chunk
        return buf[:-1].decode(errors="replace")

    def read(self, addr, n):
        out = self._cmd(f"read_memory 0x{addr:08x} 32 {(n + 3) // 4}")
        try:
            words = [int(w, 16) for w in out.split()]
        except ValueError:
            raise LinkError("OpenOCD: " + out[:300])
        return struct.pack("<%dI" % len(words), *words)[:n]

    def write(self, addr, data):
        words = struct.unpack("<%dI" % (len(data) // 4), data)
        out = self._cmd(f"write_memory 0x{addr:08x} 32 {{{' '.join('0x%08x' % w for w in words)}}}")
        if out.strip():
            raise LinkError("OpenOCD: " + out[:300])

    def close(self):
        try:
            self.sock.close()
        finally:
            if self.proc:
                self.proc.terminate()


# ---------------------------------------------------------------- STM32CubeProgrammer CLI (slow)
class CubeProgLink:
    name = "cubeprog"
    fast = False

    def __init__(self):
        plugin = _cubeide_glob("*cubeprogrammer*")
        self.exe = os.path.join(plugin, "tools", "bin", "STM32_Programmer_CLI.exe") if plugin else shutil.which("STM32_Programmer_CLI")
        if not self.exe or not os.path.exists(self.exe):
            raise LinkError("STM32_Programmer_CLI not found - install STM32CubeIDE in C:\\ST")

    def _run(self, args):
        out = subprocess.run([self.exe, "-c", "port=SWD", "mode=HOTPLUG", "-q"] + args, capture_output=True, text=True)
        return out.stdout + out.stderr

    def read(self, addr, n):
        out = self._run(["-r32", hex(addr), str((n + 3) // 4 * 4)])
        words = []
        for line in out.splitlines():
            m = re.match(r"\s*0x([0-9A-Fa-f]{8})\s*:\s*((?:[0-9A-Fa-f]{8}\s*)+)$", line)
            if m:
                words += [int(w, 16) for w in m.group(2).split()]
        if not words:
            raise LinkError("STM32_Programmer_CLI could not read the board:\n" + out[-600:])
        return struct.pack("<%dI" % len(words), *words)[:n]

    def write(self, addr, data):
        args = []
        for i, (w,) in enumerate(struct.iter_unpack("<I", data)):
            args += ["-w32", hex(addr + 4 * i), "0x%08x" % w]
        self._run(args)

    def close(self):
        pass


# ---------------------------------------------------------------- the C code on this PC
class HostLink:
    """hw_app.c + hw_core.c + hw_models.c compiled into a shared library, ticking in a thread."""
    name = "host"
    fast = True

    def __init__(self):
        lib = self._build()
        self.lib = ctypes.CDLL(lib)
        self.lib.hw_host_base.restype = ctypes.c_void_p
        self.lib.hw_host_init()
        self.base = self.lib.hw_host_base()
        self.address = self.base
        self.running = True
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    @staticmethod
    def _build():
        os.makedirs(BUILD, exist_ok=True)
        ext = ".dll" if os.name == "nt" else ".so"
        lib = os.path.join(BUILD, "hw_host" + ext)
        srcs = [os.path.join(MULTI, f) for f in ("host/hw_host.c", "hw_app.c", "hw_core.c", "hw_models.c")]
        if not os.path.exists(lib) or max(os.path.getmtime(s) for s in srcs + [os.path.join(MULTI, "hw_app.h"),
                                                                                  os.path.join(MULTI, "hw_core.h")]) > os.path.getmtime(lib):
            gcc = shutil.which("gcc")
            if not gcc:
                raise LinkError("the host link needs gcc (e.g. MinGW-w64 on Windows)")
            subprocess.run([gcc, "-O2", "-std=gnu11", "-shared", "-fPIC", "-I", MULTI] + srcs + ["-o", lib, "-lm"], check=True)
        return lib

    def _run(self):
        t0 = time.perf_counter()
        while self.running:
            self.lib.hw_host_poll(ctypes.c_uint32(int((time.perf_counter() - t0) * 1000)))
            time.sleep(0.001)

    def read(self, addr, n):
        return ctypes.string_at(addr, n)

    def write(self, addr, data):
        ctypes.memmove(addr, data, len(data))

    def close(self):
        self.running = False


# ---------------------------------------------------------------- Renode (simulated board)
def _find_renode():
    for c in (shutil.which("renode"), shutil.which("renode.exe"), r"C:\Program Files\Renode\bin\Renode.exe",
              *glob.glob(os.path.join(MULTI, "..", "..", "..", "tools", "renode", "renode_*", "renode.exe")),
              "/tmp/renode/renode"):
        if c and os.path.exists(c):
            return c
    return None


class RenodeLink:
    """The real firmware on a simulated board. Renode's time is simulated: it may run slower than real time."""
    name = "renode"
    fast = True

    def __init__(self, elf, port=1234):
        exe = _find_renode()
        if not exe:
            raise LinkError("Renode not found (renode.io; or put it on the PATH)")
        if not os.path.exists(elf):
            raise LinkError(f"{elf} not found - build the firmware first (stm32\\multi\\build.bat)")
        os.makedirs(BUILD, exist_ok=True)
        script = os.path.join(BUILD, "bridge.resc")
        elf_path = os.path.abspath(elf).replace("\\", "/")
        with open(script, "w") as f:
            f.write("using sysbus\nmach create \"rlpid\"\n"
                    "machine LoadPlatformDescription @platforms/boards/stm32f4_discovery-kit.repl\n"
                    # the DWT cycle counter is not modelled: give it plain memory (reads 0)
                    "machine LoadPlatformDescriptionFromString \"dwt: Memory.MappedMemory @ sysbus 0xE0001000 { size: 0x1000 }\"\n"
                    "cpu PerformanceInMips 168\nlogLevel 3\n"
                    f"sysbus LoadELF @{elf_path}\nstart\n")
        self.proc = subprocess.Popen([exe, "--disable-gui", "-P", str(port), script],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(300):
            try:
                self.sock = socket.create_connection(("127.0.0.1", port), timeout=1)
                break
            except OSError:
                time.sleep(0.2)
        else:
            raise LinkError("Renode did not open its monitor port")
        self.buf = b""
        self.sock.settimeout(2)                    # the monitor answers once it gets a line; the first
        for _ in range(120):                       # characters can be lost while the script still runs
            try:
                self.sock.sendall(b"\n")
                self._until_prompt()
                break
            except socket.timeout:
                continue
        else:
            raise LinkError("Renode's monitor did not answer")
        self.sock.settimeout(1)                    # drop anything still queued (extra prompts)
        try:
            while self.sock.recv(65536):
                pass
        except OSError:
            pass
        self.buf = b""
        self.sock.settimeout(30)

    def _until_prompt(self):
        while True:
            m = re.search(rb"\((?:rlpid|monitor)\) ", self.buf)
            if m:
                out, self.buf = self.buf[:m.start()], self.buf[m.end():]
                return re.sub(r"\x1b\[[0-9;]*m", "", out.decode(errors="replace"))
            chunk = self.sock.recv(65536)
            if not chunk:
                raise LinkError("Renode closed the monitor")
            self.buf += chunk

    def _cmd(self, text):
        self.sock.sendall(text.encode() + b"\n")
        return self._until_prompt()

    def read(self, addr, n):
        out = self._cmd(f"sysbus ReadBytes 0x{addr:08x} {n}")
        vals = [int(v, 16) for v in re.findall(r"0x([0-9A-Fa-f]{2})\b", out.split("[", 1)[-1])]
        if len(vals) < n:
            raise LinkError("Renode: " + out[:300])
        return bytes(vals[:n])

    def write(self, addr, data):
        for i, (w,) in enumerate(struct.iter_unpack("<I", data)):
            self._cmd(f"sysbus WriteDoubleWord 0x{addr + 4 * i:08x} 0x{w:08x}")

    def close(self):
        try:
            self.sock.sendall(b"quit\n")
        except OSError:
            pass
        self.proc.terminate()


def open_link(kind, elf=None):
    if kind == "auto":
        errors = []
        for k in ("pyocd", "openocd", "cubeprog"):
            try:
                return open_link(k, elf)
            except Exception as e:  # try the next way to reach the board
                errors.append(f"  {k}: {e}")
        raise LinkError("could not reach the board:\n" + "\n".join(errors))
    if kind == "pyocd":
        return PyOCDLink()
    if kind == "openocd":
        return OpenOCDLink()
    if kind == "cubeprog":
        return CubeProgLink()
    if kind == "host":
        return HostLink()
    if kind == "renode":
        return RenodeLink(elf)
    raise LinkError(f"unknown link {kind}")
