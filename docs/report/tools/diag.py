import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
fig, ax = plt.subplots(figsize=(10, 4.2), dpi=200)
ax.set_xlim(0, 10); ax.set_ylim(0, 4.2); ax.axis("off")
navy="#1F3A5F"; acc="#2E75B6"; lite="#EAF1FB"
def box(x,y,w,h,t,fc=lite):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.04,rounding_size=0.12",fc=fc,ec=navy,lw=1.6))
    ax.text(x+w/2,y+h/2,t,ha="center",va="center",fontsize=11,color=navy,fontweight="bold")
def arr(x1,y1,x2,y2,t=None,tx=0,ty=0.15,c=navy):
    ax.annotate("",xy=(x2,y2),xytext=(x1,y1),arrowprops=dict(arrowstyle="-|>",lw=1.6,color=c))
    if t: ax.text((x1+x2)/2+tx,(y1+y2)/2+ty,t,ha="center",fontsize=10,color=c)
box(3.4,2.75,2.4,1.0,"RL agent (PPO)\n3 → 64 → 64 → 3",fc="#DCE9F7")
box(3.7,0.8,1.8,0.9,"PID controller")
box(6.6,0.8,2.2,0.9,"Process G(s)\n(unstable)")
ax.add_patch(plt.Circle((2.6,1.25),0.18,fc="white",ec=navy,lw=1.6)); ax.text(2.6,1.25,"Σ",ha="center",va="center",fontsize=10,color=navy)
arr(0.6,1.25,2.42,1.25,"setpoint r",tx=-0.75)
arr(2.78,1.25,3.7,1.25,"e = r − y",ty=0.15)
arr(5.5,1.25,6.6,1.25,"u",ty=0.12)
arr(8.8,1.25,9.7,1.25,"y",ty=0.12)
ax.plot([9.2,9.2,2.6],[1.25,0.3,0.3],color=navy,lw=1.6); arr(2.6,0.3,2.6,1.07)
ax.text(2.45,0.95,"−",fontsize=12,color=navy)
arr(4.6,2.75,4.6,1.7,"Kp, τi, τd (every 2 samples)",tx=1.55,ty=0.0,c=acc)
ax.plot([1.2,1.2,3.4],[1.25,3.25,3.25],color=acc,lw=1.4,ls="--"); 
ax.plot([9.4,9.4,5.8],[1.25,3.25,3.25],color=acc,lw=1.4,ls="--")
ax.text(7.6,3.4,"sees: r, y now, y one sample ago",ha="center",fontsize=10,color=acc)
plt.tight_layout(); plt.savefig("figures/loop_diagram.png",facecolor="white")
