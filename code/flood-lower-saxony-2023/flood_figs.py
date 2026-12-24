"""Figures for the Christmas 2023 flood project (Aller/Weser, Verden)."""
# Made with AI help (Claude).
import sys, os, json, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.patches import Patch
from pyproj import Transformer

OUT = sys.argv[1] if len(sys.argv) > 1 else "fig"
os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "axes.titleweight": "bold"})
NAVY, FLOOD, PERM = "#1f3a5f", "#1e90ff", "#0b2a4a"
S = json.load(open("flood_summary.json"))
z = np.load("flood_arrays.npz")
ext = S["extent"]; l, r, b, t = ext
flood = z["flood_2023-12-27"]; wc = z["wc"]; perm_wc = wc == 80
ref_db, post_db = z["ref_db"].astype("float32"), z["db_2023-12-27"].astype("float32")
rgb = np.load("s2_rgb.npy")
to_utm = Transformer.from_crs("EPSG:4326", "EPSG:32632", always_xy=True)
TOWNS = {"Verden (Aller)": (9.235, 52.923), "Dörverden": (9.234, 52.846), "Hoya": (9.140, 52.808),
         "Rethem (Aller)": (9.381, 52.787), "Langwedel": (9.185, 52.975), "Kirchlinteln": (9.317, 52.943)}
halo = [pe.withStroke(linewidth=3, foreground="white")]

def decorate(ax, km=5, towns=True, fs=9.5):
    ax.set_xlim(l, r); ax.set_ylim(b, t); ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values(): s.set_color("#888")
    x0, y0, L = l + 1200, b + 1500, km * 1000
    ax.plot([x0, x0 + L], [y0, y0], color="k", lw=5, solid_capstyle="butt")
    ax.plot([x0 + L / 2, x0 + L], [y0, y0], color="w", lw=3, solid_capstyle="butt")
    ax.text(x0 + L / 2, y0 + 600, f"{km} km", ha="center", fontsize=9, weight="bold", path_effects=halo)
    ax.annotate("N", xy=(r - 1500, t - 1300), xytext=(r - 1500, t - 3600), ha="center", fontsize=12, weight="bold",
                arrowprops=dict(arrowstyle="-|>", color="k", lw=1.6), path_effects=halo)
    if towns:
        for name, (lon, lat) in TOWNS.items():
            x, y = to_utm.transform(lon, lat)
            ax.plot(x, y, "o", ms=4.5, mfc="white", mec="k", mew=1.1)
            ax.text(x + 500, y + 350, name, fontsize=fs, weight="bold", color="#222", path_effects=halo)

# ---------- 1. Main flood map ----------
bg = np.clip(rgb / 0.16, 0, 1) ** 0.85
bg = 0.45 * bg + 0.55 * bg.mean(axis=2, keepdims=True)      # muted colours
bg = 0.25 + 0.75 * bg                                        # lighter
fig, ax = plt.subplots(figsize=(9, 8.6))
ax.imshow(bg, extent=ext, interpolation="bilinear")
ov = np.zeros((*flood.shape, 4))
ov[perm_wc] = matplotlib.colors.to_rgba(PERM, 1)
ov[flood] = matplotlib.colors.to_rgba(FLOOD, 0.92)
ax.imshow(ov, extent=ext, interpolation="nearest")
decorate(ax)
area = S["areas_km2"]["2023-12-27"]
ax.legend(handles=[Patch(color=FLOOD, label=f"Flooded on 27 Dec 2023  ({area:.0f} km²)"),
                   Patch(color=PERM, label="Normal river / lake water")],
          loc="lower right", fontsize=9.5, framealpha=0.95)
for name, lon, lat, rot in (("Aller", 9.338, 52.842, -42), ("Weser", 9.168, 52.889, 78)):
    x, y = to_utm.transform(lon, lat)
    ax.text(x, y, name, fontsize=11, style="italic", weight="bold", color=PERM, rotation=rot,
            ha="center", va="center", path_effects=halo)
ax.set_title("Christmas flood 2023: Aller and Weser around Verden (Lower Saxony)", loc="left", fontsize=12)
fig.text(0.125, 0.075, "Flood: Sentinel-1 radar (RTC, VV), 27 Dec 2023 compared with an Aug–Oct 2023 reference, threshold "
         f"{S['threshold_db']:.1f} dB.\nBackground: Sentinel-2, 6 Sep 2023.  Normal water: ESA WorldCover 2021.  Map: Younes Makhlouk",
         fontsize=8, color="#555", va="top")
fig.savefig(f"{OUT}/01_flood_map.png", dpi=150, bbox_inches="tight"); plt.close(fig)

# ---------- 2. Radar before / during ----------
fig, axes = plt.subplots(1, 2, figsize=(12, 5.9))
for ax, img, title in zip(axes, (ref_db, post_db), ("Before: normal conditions (median Aug–Oct 2023)", "During the flood: 27 Dec 2023")):
    ax.imshow(np.clip((img + 24) / 20, 0, 1), cmap="gray", extent=ext, interpolation="nearest")
    decorate(ax, towns=False)
    ax.set_title(title, loc="left", fontsize=10.5)
fig.subplots_adjust(bottom=0.1)
fig.text(0.5, 0.05, "Sentinel-1 radar backscatter (VV). Smooth open water reflects the radar signal away from the satellite, so flooded fields turn black.",
         ha="center", fontsize=9, color="#444")
fig.savefig(f"{OUT}/02_radar_before_during.png", dpi=150, bbox_inches="tight"); plt.close(fig)

# ---------- 3. Flooded area by land cover ----------
raw = S["peak_by_landcover_km2"]
lc = {k: v for k, v in raw.items() if v >= 0.5}
lc["Other (trees, wetland…)"] = round(sum(v for k, v in raw.items() if v < 0.5), 2)
lc = dict(sorted(lc.items(), key=lambda kv: kv[1]))
cols = {"Grassland": "#9cc95a", "Cropland": "#e8c33c", "Tree cover": "#2e7d32", "Herbaceous wetland": "#4fb3bf", "Built-up": "#c0392b"}
fig, ax = plt.subplots(figsize=(7.5, 2.9))
bars = ax.barh(list(lc), list(lc.values()), color=[cols.get(k, "#999") for k in lc])
for bar, v in zip(bars, lc.values()):
    ax.text(v + 0.5, bar.get_y() + bar.get_height() / 2, f"{v:.1f} km²  ({100 * v / area:.0f} %)", va="center", fontsize=9.5)
ax.set_xlim(0, max(lc.values()) * 1.35); ax.set_xlabel("Flooded area on 27 Dec 2023 (km²)")
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.set_title("What was under water? Flooded area by land cover (ESA WorldCover 2021)", loc="left", fontsize=10.5)
fig.savefig(f"{OUT}/03_flood_by_landcover.png", dpi=150, bbox_inches="tight"); plt.close(fig)

# ---------- 4. Threshold from the histogram ----------
x = post_db[np.isfinite(post_db) & (post_db > -28) & (post_db < 2)]
fig, ax = plt.subplots(figsize=(7.5, 3.2))
ax.hist(x, bins=150, color="#7a8ba0", log=True)
ax.axvline(S["threshold_db"], color=FLOOD, lw=2)
ax.text(S["threshold_db"] - 0.3, ax.get_ylim()[1] * 0.4, f"threshold\n{S['threshold_db']:.1f} dB", ha="right", color=FLOOD, fontsize=9, weight="bold")
ax.text(-21, 2e3, "open water", ha="center", fontsize=9); ax.text(-8.5, 3e3, "land", ha="center", fontsize=9)
ax.set_xlabel("Radar backscatter VV on 27 Dec 2023 (dB)"); ax.set_ylabel("Pixels (log scale)")
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.set_title("Choosing the water threshold: the gap between the two peaks", loc="left", fontsize=10.5)
fig.savefig(f"{OUT}/04_threshold.png", dpi=150, bbox_inches="tight"); plt.close(fig)
print("done")
