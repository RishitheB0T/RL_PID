# final.pdf -> build_md/pages.json : the printed page number of every heading, figure caption and table caption.
import json, re, subprocess, os
os.chdir(os.path.join(os.path.dirname(__file__), ".."))
meta = json.load(open("build_md/meta.json"))
n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", "final.pdf"], capture_output=True, text=True).stdout).group(1))
txt = [subprocess.run(["pdftotext", "-f", str(i), "-l", str(i), "-layout", "final.pdf", "-"], capture_output=True, text=True).stdout for i in range(1, n + 1)]
norm = lambda s: re.sub(r"\s+", " ", s.replace("’", "'")).strip()
T = [norm(t) for t in txt]
front0 = next(i for i, t in enumerate(T) if t.startswith("Candidate's Declaration"))
body0 = next(i for i, t in enumerate(T) if t.startswith("CHAPTER 1:"))
def roman(k):
    out = ""
    for v, s in ((10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")):
        while k >= v: out += s; k -= v
    return out
pages = {}; missing = []
for kind, num, text in meta["items"]:
    if kind == "front":
        i = next((i for i in range(front0, body0) if T[i].startswith(norm(text))), None)
        if i is not None: pages["H:" + text] = roman(i - front0 + 1)
        continue
    if kind in ("fig", "tbl"):
        key = ("F:" if kind == "fig" else "T:") + num; pat = ("Fig. " if kind == "fig" else "Table ") + num + ":"
    else:
        key = "H:" + text; pat = norm(text)[:60]
    rx = re.compile(r"(?<![\d.])" + re.escape(pat))
    i = next((i for i in range(body0, n) if rx.search(T[i])), None)
    if i is None: missing.append(key); continue
    pages[key] = str(i - body0 + 1)
json.dump(pages, open("build_md/pages.json", "w"), indent=0)
print("front starts at pdf page", front0 + 1, "body at", body0 + 1, "total", n, "body pages", n - body0, "missing", missing)
