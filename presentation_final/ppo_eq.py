import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams.update({"mathtext.fontset": "stix", "font.family": "STIXGeneral"})
L = [r"$\delta_t = r_t + \gamma\,V_\phi(s_{t+1}) - V_\phi(s_t),\qquad \hat{A}_t = \sum_{l\geq 0}(\gamma\lambda)^l\,\delta_{t+l}$",
     r"$\rho_t(\theta) = \dfrac{\pi_\theta(a_t\,|\,s_t)}{\pi_{\theta_{old}}(a_t\,|\,s_t)}$",
     r"$L^{CLIP}(\theta) = \hat{E}_t\left[\min\left(\rho_t(\theta)\,\hat{A}_t,\ \mathrm{clip}(\rho_t(\theta),\,1-\epsilon,\,1+\epsilon)\,\hat{A}_t\right)\right]$",
     r"$L(\theta,\phi) = -L^{CLIP}(\theta) + c_1\,\hat{E}_t\left[(V_\phi(s_t)-\hat{R}_t)^2\right]$"]
f = plt.figure(figsize=(8, 3.6))
for i, s in enumerate(L):
    f.text(0.02, 1 - (i + 0.5) / len(L), s, ha="left", va="center", fontsize=18)
f.savefig("/home/user/r50/figures/ppo_eq.png", dpi=200, facecolor="white", bbox_inches="tight", pad_inches=0.05)
