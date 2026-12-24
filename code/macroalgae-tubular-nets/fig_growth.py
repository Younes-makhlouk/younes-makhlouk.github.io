import sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "Segoe UI", "font.size": 12, "axes.edgecolor": "#c9ced4", "text.color": "#191919",
                     "axes.labelcolor": "#666666", "xtick.color": "#666666", "ytick.color": "#666666"})
day = [0, 15, 30, 45]
rope = [100, 348.6, 429.57, 749.65]           # g per tuft        (thesis table 8)
perp = [500, 757.96, 931.47, 621.67]          # g per 1 m of net  (tables 5 and 6)
par  = [500, 506.85, 744.49, 496.545]
deep = [500, 408.49, 334.46, 0]
BLUE, ORANGE, AQUA, VIOLET = "#257de0", "#f47230", "#00b894", "#6a4ce2"
fig, (a, b) = plt.subplots(1, 2, figsize=(12.6, 5.2), dpi=150)
def line(ax, y, c, label, dy=0):
    ax.plot(day, y, color=c, lw=2, marker="o", ms=8, mec="white", mew=1.5, clip_on=False, zorder=3)
    ax.annotate(label, (45, y[-1]), xytext=(12, dy), textcoords="offset points", va="center", fontsize=12, annotation_clip=False)
line(a, [w / rope[0] for w in rope], BLUE, "Rope\n× 7.5")
line(a, [w / perp[0] for w in perp], ORANGE, "Net\n× 1.2")
a.axhline(1, color="#9aa1a9", lw=1, ls=(0, (4, 3)), zorder=1); a.text(45, .62, "starting weight", fontsize=10.5, color="#666666", va="top", ha="right")
a.set_ylim(0, 8); a.set_ylabel("Wet weight, start = 1")
a.set_title("On the rope the algae kept growing", loc="left", fontsize=14, fontweight="bold", pad=26)
a.text(0, 1.03, "Wet weight relative to the start. Net: shallow, across the current", transform=a.transAxes, fontsize=11, color="#666666")
line(b, perp, ORANGE, "Shallow, across\nthe current", 10)
line(b, par, AQUA, "Shallow, along\nthe current", -12)
line(b, deep, VIOLET, "Deeper: nothing\nleft", 14)
b.set_ylim(0, 1050); b.set_ylabel("Wet weight, g per metre of net")
b.set_title("All net set-ups lost weight in the end", loc="left", fontsize=14, fontweight="bold", pad=26)
b.text(0, 1.03, "Wet weight per metre of net, starting at 500 g", transform=b.transAxes, fontsize=11, color="#666666")
for ax in (a, b):
    ax.set_xticks(day); ax.set_xlabel("Days of cultivation"); ax.set_xlim(-1.5, 46)
    ax.grid(axis="y", color="#e8ebee", lw=1); ax.set_axisbelow(True); ax.tick_params(length=0)
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
fig.text(.055, .015, "Means of three samples, from my master's thesis (2023), tables 5, 6 and 8.", fontsize=10, color="#666666")
fig.subplots_adjust(left=.055, right=.885, top=.83, bottom=.17, wspace=.5)
fig.savefig(sys.argv[1], facecolor="white"); print("saved")
