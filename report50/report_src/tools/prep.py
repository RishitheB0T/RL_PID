# src/*.md -> build_md/*.md : fills data placeholders, numbers chapters/sections/figures/tables/equations
# chapter-wise (Fig. 3.1, Table 3.1, Eq. (3.1)), resolves [@fig:x] etc. and IEEE citations (order of first use).
import re, os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
from refdb import REFS
os.chdir(os.path.join(os.path.dirname(__file__), ".."))
FILES = ["00_front", "01_intro", "02_motivation", "03_design", "04_work", "05_results", "06_end"]
src = {f: open(f"src/{f}.md", encoding="utf-8").read() for f in FILES}

# ---------- data placeholders
E = json.load(open("/home/user/work/edge_pc.json")); P = json.load(open("/home/user/work/pid_vs_rl.json"))
IMP = json.load(open("/home/user/work/improvement.json"))
IDS = ["cs1", "cs2", "cs3", "cs4", "cs5"]
NAMES = ["CS1 (FOUP)", "CS2 (FOUPTD)", "CS3 (lead–lag)", "CS4 (SIMO, transl.)", "CS5 (SIMO, rotary)"]
fill = {}
for j, m in enumerate(["Overshoot (%)", "Settling time", "ISE", "IAE"]):
    fill[f"IMP{j}"] = " | ".join(f"{v:.1f}" for v in IMP[m]) + " |"
rows = []
for c, n in zip(IDS, NAMES):
    pc = E[c]["pc_compute_ms"]
    st = "0.555–0.584 (measured)" if c != "cs5" else "≈ 0.58 (estimate)"
    rows.append(f"| {n} | {st} | {pc['median']:.3f} | {pc['p99']:.3f} | {pc['max']:.3f} | {E[c]['dt_s'] * 1000:g} |")
fill["COMPUTE"] = "\n".join(rows)
U = {"cs1": " s", "cs2": " s", "cs3": "", "cs4": " s", "cs5": " s"}
def trk(c, n):
    t = E[c][n]["track"]
    if not E[c][n]["track_ok"]: return "**fell** (ran away)"
    ts = f"{t[1]:.2f}{U[c]}" if (c != "cs4" or t[1] < 3.9) else "not settled"
    return f"{t[0]:.1f} % / {ts} / {t[2]:.3f}"
def dst(c, n):
    d = E[c][n]["dist"]
    if not E[c][n]["dist_ok"]: return "**fell** (ran away)"
    return f"{d[0]:.4f} / {d[1]:.4f}" if d[0] < 0.1 else f"{d[0]:.3f} / {d[1]:.3f}"
fill["TRACK"] = "\n".join(f"| {nm} | {trk(c, 'edge')} | {trk(c, 'pc_usb_fast')} | {trk(c, 'pc_usb_ftdi')} |" for c, nm in zip(IDS, NAMES))
fill["DIST"] = "\n".join(f"| {nm} | {dst(c, 'edge')} | {dst(c, 'pc_usb_fast')} | {dst(c, 'pc_usb_ftdi')} |" for c, nm in zip(IDS, NAMES))
j = E["jitter_ms"]; fill["JM"] = f"{j['median']:.2f}"; fill["JP"] = f"{j['p99']:.2f}"; fill["JX"] = f"{j['max']:.1f}"
g = json.load(open("/home/user/repo/results/cs5_fixed_gains.json"))
c5 = P["cs5"]["ctrl"]
fp, f2 = g["best_fixed_pid"], g["best_fixed_2dof"]
fill["CS5PID"] = f"{fp['Kp']:.3f} / {fp['tau_i']:.2f} / {fp['tau_d']:.3f}"
fill["CS5PID2"] = f"{f2['Kp']:.3f} / {f2['tau_i']:.2f} / {f2['tau_d']:.3f} / {f2['b']:.2f}"
m1, m2 = c5["Best fixed PID"]["m"], c5["Best fixed 2-DOF PID"]["m"]
fill["CS5PIDM"] = f"{m1[0]:.1f} % / {m1[1]:.2f} s / {m1[2]:.3f} / {m1[3]:.3f}"
fill["CS5PID2M"] = f"{m2[0]:.1f} % / {m2[1]:.2f} s / {m2[2]:.3f} / {m2[3]:.3f}"
fill["CS5MIN"] = "16"
import csv
vr = list(csv.DictReader(open("/home/user/repo/runs/cs5/improved_v7b_seed0/validation.csv")))
sc = [float(r["score"]) for r in vr]; i = sc.index(min(sc))
fill["CS5CURVE"] = (f"the best score, {sc[i]:.3f} (about {100 * (1 - sc[i]):.0f} % better than the anchor on the validation tests), "
                    f"was reached at {int(vr[i]['steps']):,} steps. Later checkpoints scored worse and drifted above 1 towards the end, "
                    "as on CS1–CS3 ([@fig:curves]), so the checkpoint selection kept the early one. Its result on the final step test, "
                    "which it never saw during training, is given in [@tbl:simo].")
for f in FILES:
    src[f] = re.sub(r"⟦(\w+)⟧", lambda m: fill.get(m.group(1), m.group(0)), src[f])

# ---------- display equations -> PNG (matplotlib mathtext), as Word and LibreOffice then look identical
import hashlib, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
matplotlib.rcParams["mathtext.fontset"] = "cm"
os.makedirs("build_md/eq", exist_ok=True)
def tex_fix(t):
    t = re.sub(r"\\text\{([^}]*)\}", lambda m: r"\mathrm{" + m.group(1).strip().replace(" ", r"\ ") + "}", t)
    for a, b in [(r"\tfrac", r"\frac"), (r"\dfrac", r"\frac"), (r"\frac", r"\dfrac"), (r"\Longleftrightarrow", r"\Leftrightarrow"), (r"\;", r"\ ")]:
        t = t.replace(a, b)
    t = re.sub(r"\\le(?![a-z])", r"\\leq", t)
    return t
def eq_image(tex):
    h = hashlib.md5(tex.encode()).hexdigest()[:10]; pth = f"build_md/eq/{h}.png"
    fig = plt.figure(figsize=(0.01, 0.01)); fig.text(0, 0, "$" + tex_fix(tex.strip()) + "$", fontsize=13)
    fig.savefig(pth, dpi=300, bbox_inches="tight", pad_inches=0.04, facecolor="white"); plt.close(fig)
    w, _ = Image.open(pth).size
    return f"![](build_md/eq/{h}.png){{width={min(w / 300 * 0.95, 5.3):.2f}in}}"

# ---------- pass 1: numbering
labels, order, items = {}, [], []          # items: (kind, number, text) for TOC/LOF/LOT
ch = 0; chl = "0"; sec = [0, 0, 0]; cnt = {}
CITE = re.compile(r"\[(@[^\]]+)\]")
newsrc = {}
for f in FILES:
    out = []; in_code = False
    for line in src[f].split("\n"):
        if line.startswith("```"): in_code = not in_code
        if in_code: out.append(line); continue
        m = re.match(r"^(#+)\s+(.*?)\s*(\{[^}]*\})?\s*$", line)
        if m:
            lv = len(m.group(1)); title = m.group(2); attr = m.group(3) or ""
            lab = re.search(r"#(sec:[\w-]+)", attr)
            if ".front" in attr or ".unnumbered" in attr:
                kind = "front" if ".front" in attr else "back"
                items.append((kind, "", title)); line = f"{'#' * lv} {title} {{.unnumbered}}"
                ma = re.match(r"Appendix ([A-Z])", title)
                if ma: chl = ma.group(1); cnt = {"fig": 0, "tbl": 0, "eq": 0}
            elif lv == 1:
                ch += 1; chl = str(ch); sec = [ch, 0, 0]; cnt = {"fig": 0, "tbl": 0, "eq": 0}
                text = f"CHAPTER {ch}: {title.upper()}"
                if lab: labels[lab.group(1)] = ("chapter", str(ch))
                items.append(("h1", str(ch), text)); line = f"# {text} {{.unnumbered}}"
            else:
                sec[lv - 1] += 1
                for k in range(lv, 3): sec[k] = 0
                num = ".".join(str(x) for x in sec[:lv])
                if lab: labels[lab.group(1)] = ("section", num)
                items.append((f"h{lv}", num, f"{num} {title}")); line = f"{'#' * lv} {num} {title} {{.unnumbered}}"
        mm = re.match(r"^!\[(.*)\]\((.*?)\)\{(.*)\}\s*$", line)
        if mm and ch > 0:
            cnt["fig"] += 1; n = f"{chl}.{cnt['fig']}"
            lab = re.search(r"#(fig:[\w-]+)", mm.group(3))
            if lab: labels[lab.group(1)] = ("fig", n)
            items.append(("fig", n, mm.group(1)))
            attrs = re.sub(r"#fig:[\w-]+\s*", "", mm.group(3)).strip()
            line = f"![Fig. {n}: {mm.group(1)}]({mm.group(2)}){{{attrs}}}"
        mm = re.match(r"^: (.*?)\s*(\{#(tbl:[\w-]+)\})?\s*$", line)
        if mm and ch > 0 and not line.startswith(":::"):
            cnt["tbl"] += 1; n = f"{chl}.{cnt['tbl']}"
            if mm.group(3): labels[mm.group(3)] = ("tbl", n)
            items.append(("tbl", n, mm.group(1))); line = f": Table {n}: {mm.group(1)}"
        mm = re.match(r"^\$\$(.*)\$\$\s*(\{#(eq:[\w-]+)\})?\s*$", line)
        if mm:
            cnt["eq"] += 1; n = f"{chl}.{cnt['eq']}"
            if mm.group(3): labels[mm.group(3)] = ("eq", n)
            line = eq_image(mm.group(1)) + f"⟦EQN{n}⟧"
        out.append(line)
    newsrc[f] = "\n".join(out)
# citations in order of first use
for f in FILES:
    for c in CITE.finditer(newsrc[f]):
        for k in [x.strip().lstrip("@") for x in c.group(1).split(";")]:
            if ":" not in k and k not in order:
                if k not in REFS: sys.exit(f"unknown citation {k}")
                order.append(k)
num = {k: i + 1 for i, k in enumerate(order)}
def cites(keys):
    ns = sorted(num[k] for k in keys); out, i = [], 0
    while i < len(ns):
        j = i
        while j + 1 < len(ns) and ns[j + 1] == ns[j] + 1: j += 1
        if j - i >= 2: out.append(f"[{ns[i]}]–[{ns[j]}]"); i = j + 1
        else: out.append(f"[{ns[i]}]"); i += 1
    return ", ".join(out)
def rep(m):
    keys = [x.strip().lstrip("@") for x in m.group(1).split(";")]
    if ":" in keys[0]:
        if keys[0] not in labels: sys.exit(f"unknown label {keys[0]}")
        kind, n = labels[keys[0]]
        return {"fig": f"Fig. {n}", "tbl": f"Table {n}", "eq": f"Eq. ({n})", "chapter": f"Chapter {n}", "section": f"Section {n}"}[kind]
    return cites(keys)
def widths(block):
    rows = [[c.strip() for c in re.split(r"(?<!\\)\|", r.strip()[1:-1])] for r in block if not re.match(r"^\|[-:| ]+\|$", r.strip())]
    n = len(rows[0]); ws = []; mins = []
    for j in range(n):
        cells = [re.sub(r"[*`\\]", "", r[j]) for r in rows if j < len(r)]
        L = [len(c) for c in cells]
        longest = max(len(w) for c in cells for w in (c.split() or [""]))
        ws.append(max(0.55 * sum(L) / len(L) + 0.45 * max(L), 4))
        mins.append((longest + 2.5) / 88.0)
    fr = [w / sum(ws) for w in ws]
    for _ in range(5):
        low = [j for j in range(n) if fr[j] < mins[j]]
        if not low: break
        fixed = sum(mins[j] for j in low); free = [j for j in range(n) if j not in low]
        tot = sum(fr[j] for j in free) or 1
        for j in low: fr[j] = mins[j]
        for j in free: fr[j] = fr[j] / tot * max(0.05, 1 - fixed)
    return "|" + "|".join("-" * max(3, round(100 * f)) for f in fr) + "|"
os.makedirs("build_md", exist_ok=True)
for f in FILES:
    s = CITE.sub(rep, newsrc[f])
    s = s.replace("::: REFS :::", "\n\n".join(f"\\[{num[k]}\\] {REFS[k]}" for k in order))
    # explicit page breaks right before a heading are dropped (headings start a new page themselves)
    s = re.sub(r"⟦PAGEBREAK⟧\s*\n(\s*\n)*(?=# )", "", s)
    lines = s.split("\n"); i = 0
    while i < len(lines):
        if lines[i].startswith("|") and i + 1 < len(lines) and re.match(r"^\|[-:| ]+\|$", lines[i + 1].strip()):
            j = i
            while j < len(lines) and lines[j].startswith("|"): j += 1
            lines[i + 1] = widths(lines[i:j]); i = j
        else: i += 1
    s = "\n".join(lines)
    s = s.replace("⟦PAGEBREAK⟧", '```{=openxml}\n<w:p><w:r><w:br w:type="page"/></w:r></w:p>\n```')
    s = re.sub(r"⟦SECTION:(\w+)⟧", lambda m: f'```{{=openxml}}\n<w:p><w:pPr><w:sectPr><w:type w:val="nextPage"/></w:sectPr></w:pPr><w:r><w:t>SECTIONBREAK_{m.group(1)}</w:t></w:r></w:p>\n```', s)
    for tag in ("TOC", "LOF", "LOT", "SIGNATURES", "SUPERVISOR"):
        s = s.replace(f"⟦{tag}⟧", f"PLACEHOLDER_{tag}")
    left = re.findall(r"⟦(?!EQN)[\w.]+⟧", s)
    if left: sys.exit(f"unfilled placeholders in {f}: {left}")
    open(f"build_md/{f}.md", "w", encoding="utf-8").write(s)
json.dump({"items": items, "labels": labels, "refs": order}, open("build_md/meta.json", "w"), ensure_ascii=False, indent=1)
print("chapters", ch, "figs", sum(1 for k in items if k[0] == "fig"), "tables", sum(1 for k in items if k[0] == "tbl"),
      "refs", len(order), "unused", [k for k in REFS if k not in num])
