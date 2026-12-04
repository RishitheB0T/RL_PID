# Render every $$...$$ display equation to a PNG (matplotlib mathtext) so Word and PDF look identical.
import re, sys, os, glob, hashlib
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
matplotlib.rcParams["mathtext.fontset"] = "cm"
DPI = 300
os.makedirs("build_md/eq", exist_ok=True)
def tex_fix(t):
    t = re.sub(r"\\text\{([^}]*)\}", lambda m: r"\mathrm{"+m.group(1).strip().replace(" ", r"\ ")+"}", t)
    for a,b in [(r"\text{",r"\mathrm{"),(r"\tfrac",r"\frac"),(r"\dfrac",r"\frac"),(r"\frac",r"\dfrac"),
                (r"\Longleftrightarrow",r"\Leftrightarrow"),(r"\;",r"\ ")]:
        t = t.replace(a,b)
    return t
def render(tex, path):
    fig = plt.figure(figsize=(0.01,0.01))
    fig.text(0,0,"$"+tex_fix(tex)+"$",fontsize=13)
    fig.savefig(path, dpi=DPI, bbox_inches="tight", pad_inches=0.04, facecolor="white")
    plt.close(fig)
for f in sorted(glob.glob("[01]*.md")):
    s = open(f, encoding="utf-8").read()
    def rep(m):
        tex = m.group(1).strip()
        h = hashlib.md5(tex.encode()).hexdigest()[:10]
        p = f"build_md/eq/{h}.png"
        render(tex, p)
        from PIL import Image
        w,_ = Image.open(p).size
        return f"![]({p[len('build_md/'):]}){{width={w/DPI*0.95:.2f}in}}\\ "
    s = re.sub(r"\$\$(.+?)\$\$", rep, s, flags=re.S)
    open("build_md/"+f,"w",encoding="utf-8").write(s)
print("ok")
