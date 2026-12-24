"""Map of the seaweed farm at Sidi Rahal on a Sentinel-2 image of 22 March 2023.
Usage: python fig_site.py site.npz map.png cover.jpg"""
import sys, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.patheffects as pe
from matplotlib.patches import Polygon, Rectangle
from pyproj import Transformer
plt.rcParams["font.family"] = "Segoe UI"
z = np.load(sys.argv[1]); t = Transformer.from_crs(4326, 32629, always_xy=True)
dms = lambda d, m, s: d + m / 60 + s / 3600
# plot corners: thesis table 2 (North Atlantic fisheries chamber, 2013)
P1 = [(-dms(7,59,46.162),dms(33,28,0.058)),(-dms(7,59,48.103),dms(33,28,4.304)),(-dms(7,59,20.295),dms(33,28,16.429)),(-dms(7,59,18.219),dms(33,28,12.268))]
P2 = [(-dms(7,59,50.550),dms(33,27,56.962)),(-dms(8,0,0.551),dms(33,27,51.202)),(-dms(8,0,2.629),dms(33,27,54.626)),(-dms(7,59,52.709),dms(33,28,0.433))]
U1, U2 = ([t.transform(*c) for c in p] for p in (P1, P2))
lon, lat = (float(np.mean([c[k] for c in P1 + P2])) for k in (0, 1)); cx, cy = t.transform(lon, lat)
B, O = (590000, 597000, 3701200, 3706400), (548000, 648000, 3680000, 3730000)
def rgb(ids, r, top):
    a = np.dstack([np.max([z[f"{i}|{b}|{r}"] for i in ids], axis=0) for b in ("red", "green", "blue")]) / 1e4
    return np.clip(a / top, 0, 1) ** (1 / 1.75)
near = rgb(["S2A_29SNT_20230322_0_L2A"], 10, .27); wide = rgb(["S2A_29SNT_20230322_0_L2A", "S2A_29SPT_20230322_0_L2A"], 100, .27)
halo = [pe.withStroke(linewidth=3.2, foreground="#10202e")]; Y = "#ffe14d"
def txt(ax, x, y, s, **k): ax.text(x, y, s, color="white", path_effects=halo, **{"fontsize": 12, "fontweight": "bold", **k})
def plots(ax, lw):
    for u in (U1, U2): ax.add_patch(Polygon(u, fill=False, ec="#10202e", lw=lw + 2.2, joinstyle="miter")); ax.add_patch(Polygon(u, fill=False, ec=Y, lw=lw, joinstyle="miter"))
def bar(ax, x, y, m, s, h):
    ax.add_patch(Rectangle((x, y), m, h, fc="white", ec="#10202e", lw=1)); txt(ax, x + m / 2, y + h * 1.9, s, ha="center", va="bottom", fontsize=11)
def clean(ax):
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values(): s.set_color("#c9ced4")

fig = plt.figure(figsize=(12.6, 10.3), dpi=150)
a = fig.add_axes([.02, .325, .96, .611]); a.imshow(near, extent=B, interpolation="lanczos"); a.set_xlim(590900, 596000); a.set_ylim(3702250, 3704900); a.set_aspect("equal", "box", anchor="NW"); clean(a)
plots(a, 2.4)
a.annotate("Seaweed farm\nPlot 1, 11.3 ha", U1[2], xytext=(593150, 3704480), color="white", fontsize=14, fontweight="bold", ha="center", path_effects=halo, arrowprops=dict(arrowstyle="-", color="white", lw=1.6, shrinkB=4))
a.annotate("Plot 2, 3.7 ha", U2[2], xytext=(592150, 3704000), color="white", fontsize=14, fontweight="bold", ha="center", path_effects=halo, arrowprops=dict(arrowstyle="-", color="white", lw=1.6, shrinkB=4))
bar(a, 591050, 3702400, 500, "500 m", 34)
a.annotate("N", (595800, 3704780), xytext=(595800, 3704420), color="white", fontsize=14, fontweight="bold", ha="center", path_effects=halo, arrowprops=dict(arrowstyle="->", color="white", lw=2.4, mutation_scale=18))
b = fig.add_axes([.02, .02, .6, .29]); b.imshow(wide, extent=O, interpolation="lanczos"); b.set_xlim(*O[:2]); b.set_ylim(3690400, 3729200); b.set_aspect("equal", "box", anchor="NW"); clean(b)
for n, lo, la, dx, dy, ha in (("Casablanca", -7.62, 33.585, -1500, 3600, "center"),):
    x, y = t.transform(lo, la); b.plot(x, y, "o", ms=6, mfc="white", mec="#10202e"); txt(b, x + dx, y + dy, n, ha=ha)
b.plot(cx, cy, "o", ms=11, mfc="none", mec=Y, mew=2.6); b.text(cx - 2200, cy + 2600, "Seaweed farm", color=Y, fontsize=13, fontweight="bold", ha="right", path_effects=halo)
bar(b, 621000, 3693000, 20000, "20 km", 900)
fig.text(.02, .957, "Where the trial took place: the seaweed farm at Sidi Rahal, Morocco", fontsize=17, fontweight="bold", color="#191919")
fig.text(.645, .307, f"Position\n{lat:.3f}° N, {-lon:.3f}° W", fontsize=13, color="#191919", va="top", linespacing=1.5)
fig.text(.645, .232, "Satellite image\nSentinel-2, 22 March 2023,\nduring the first net trial", fontsize=13, color="#191919", va="top", linespacing=1.5)
fig.text(.645, .137, "Yellow outlines: plots of the Annahda cooperative,\ncoordinates from the thesis (table 2).\nContains modified Copernicus Sentinel data 2023.", fontsize=10.5, color="#666666", va="top", linespacing=1.5)
fig.savefig(sys.argv[2], facecolor="white")
f = plt.figure(figsize=(10, 5.625), dpi=110); c = f.add_axes([0, 0, 1, 1]); c.imshow(near, extent=B, interpolation="lanczos"); c.set_xlim(591650, 595250); c.set_ylim(3702560, 3704585); c.axis("off")
plots(c, 4); c.text(593330, 3704230, "Seaweed farm, Sidi Rahal", color="white", fontsize=25, fontweight="bold", ha="center", va="center", path_effects=[pe.withStroke(linewidth=5, foreground="#10202e")])
f.savefig(sys.argv[3], pil_kwargs={"quality": 90}); print("centre", round(lat, 4), round(lon, 4), "distance to Casablanca km", round(float(np.hypot(*(np.subtract(t.transform(-7.62, 33.595), (cx, cy))))) / 1000, 1))
