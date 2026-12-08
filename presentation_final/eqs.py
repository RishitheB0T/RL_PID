import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams.update({"mathtext.fontset": "stix", "font.family": "STIXGeneral"})
E = {
 "cs1": [r"$G(s)=\dfrac{1}{s-1}\qquad \Rightarrow\qquad y[k+1]=1.105\,y[k]+0.105\,u[k],\quad T=0.1\ \mathrm{s}$"],
 "cs2": [r"$G(s)=\dfrac{e^{-0.4s}}{s-1}\qquad \Rightarrow\qquad y[k+1]=1.105\,y[k]+0.105\,u[k-4],\quad T=0.1\ \mathrm{s}$"],
 "cs3": [r"$G(s)=\dfrac{0.77248\,s-0.1727}{3.1\,s-1}=0.2492+\dfrac{0.02467}{s-0.3226},\quad T=1\ \mathrm{unit}$"],
 "cs4": [r"$\ddot\varphi=\dfrac{g\sin\varphi-\cos\varphi\cdot\mathrm{tmp}}{l\,(4/3-m\cos^2\varphi/(M+m))},\qquad \mathrm{tmp}=\dfrac{F+m\,l\,\dot\varphi^2\sin\varphi}{M+m}$",
         r"$\ddot x=\mathrm{tmp}-\dfrac{m\,l\,\ddot\varphi\cos\varphi}{M+m},\qquad \mathrm{unstable\ pole}\ p=3.97\ \mathrm{rad/s},\quad T=0.02\ \mathrm{s}$"],
 "cs5": [r"$(I_{10}+I_{11}\sin^2\alpha)\,\ddot\theta-I_{12}\cos\alpha\,\ddot\alpha+2I_{11}\sin\alpha\cos\alpha\,\dot\theta\dot\alpha+I_{12}\sin\alpha\,\dot\alpha^2=\tau$",
         r"$-I_{12}\cos\alpha\,\ddot\theta+I_2\,\ddot\alpha-I_{11}\sin\alpha\cos\alpha\,\dot\theta^2-V_0\sin\alpha=0,\qquad \mathrm{poles}\ \pm16.2\ \mathrm{rad/s},\ T=0.01\ \mathrm{s}$"],
}
for k, lines in E.items():
    n = len(lines); f = plt.figure(figsize=(11, 0.62 * n + 0.1))
    for i, L in enumerate(lines):
        f.text(0.5, 1 - (i + 0.5) / n, L, ha="center", va="center", fontsize=17)
    f.savefig(f"eqs/{k}_eq.png", dpi=200, facecolor="white", bbox_inches="tight", pad_inches=0.05); plt.close(f)
print("ok")
