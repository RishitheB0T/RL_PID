"""read_results.py : reads the results the firmware keeps in RAM, over the ST-LINK (no serial port).

Flash the default firmware (build.bat, then flash.bat), wait ~40 s, then run
    python stm32/read_results.py
It finds the address of `rlpid_results` in build/firmware/rlpid.map, reads the block with
STM32CubeProgrammer (attaching without a reset, so the program keeps running) and prints the
step test, the timing and a plot of the live loop (results/stm32_live_loop.png).
"""
import glob, os, re, struct, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LOG_LEN = 400
HEAD = "<II4fI4fIII"                                 # must match rlpid_results_t in main.c
SIZE = struct.calcsize(HEAD) + LOG_LEN * 3 * 4
MAGIC = 0x524C5044


def programmer():
    hits = glob.glob(r"C:\ST\STM32CubeIDE_*\STM32CubeIDE\plugins\*cubeprogrammer*\tools\bin\STM32_Programmer_CLI.exe")
    if not hits:
        sys.exit("STM32CubeProgrammer not found - install STM32CubeIDE in C:\\ST")
    return hits[-1]


def address():
    text = open(os.path.join(HERE, "build", "firmware", "rlpid.map")).read()
    m = re.search(r"0x([0-9a-f]+)\s+rlpid_results\b", text)
    if not m:
        sys.exit("rlpid_results not in the map file - rebuild with build.bat")
    return int(m.group(1), 16)


def read_ram(addr, size):
    out = subprocess.run([programmer(), "-c", "port=SWD", "mode=HOTPLUG", "-r32", hex(addr), str(size)],
                         capture_output=True, text=True).stdout
    words = []
    for line in out.splitlines():
        m = re.match(r"\s*0x([0-9A-Fa-f]{8})\s*:\s*((?:[0-9A-Fa-f]{8}\s*)+)$", line)
        if m:
            words += [int(w, 16) for w in m.group(2).split()]
    if not words:
        sys.exit("could not read the board:\n" + out[-1500:])
    return struct.pack("<%dI" % len(words), *words)[:size]


def main():
    raw = read_ram(address(), SIZE)
    h = struct.unpack_from(HEAD, raw)
    (magic, clk, os_, st, ise, iae, done, eos, est, eise, eiae, pol, stepmax, n) = h
    if magic != MAGIC:
        sys.exit("no results yet (the step test has not finished) - wait a few seconds and retry")
    mhz = clk / 1e6
    print(f"clock {mhz:.0f} MHz")
    print("                      overshoot  settling      ISE      IAE  completed")
    print(f"step test on the chip   {os_:6.1f} %   {st:5.2f} s  {ise:7.3f}  {iae:7.3f}  {'yes' if done else 'no'}")
    print(f"measured in Python      {eos:6.1f} %   {est:5.2f} s  {eise:7.3f}  {eiae:7.3f}")
    print(f"one network decision    : {pol} cycles = {pol / mhz:.1f} us")
    print(f"slowest controller step : {stepmax} cycles = {stepmax / mhz:.1f} us  (live loop, {n} samples)")
    log = struct.unpack_from("<%df" % (LOG_LEN * 3), raw, struct.calcsize(HEAD))
    k = min(n, LOG_LEN)
    r, y, u = log[0:3 * k:3], log[1:3 * k:3], log[2:3 * k:3]
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return
    fig, (a1, a2) = plt.subplots(2, 1, sharex=True, figsize=(8, 5))
    t = list(range(k))
    a1.plot(t, r, "k--", label="setpoint")
    a1.plot(t, y, label="output (on the chip)")
    a1.set_ylabel("output"); a1.legend(); a1.grid(alpha=.3)
    a2.plot(t, u, color="tab:orange"); a2.set_ylabel("control input"); a2.set_xlabel("sample")
    a2.grid(alpha=.3)
    fig.suptitle("Live closed loop running on the STM32F407 (read over ST-LINK)")
    out = os.path.join(HERE, "..", "results", "stm32_live_loop.png")
    fig.tight_layout(); fig.savefig(out, dpi=150)
    print("plot:", os.path.normpath(out))


if __name__ == "__main__":
    main()
