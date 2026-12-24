"""Vegetation change in Luxembourg, summer 2021 vs summer 2026: numbers and figures."""
# Made with AI help (Claude).
import sys, os, json, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.patches import Patch
from shapely.geometry import shape
import ndvilib as n

OUT = sys.argv[1] if len(sys.argv) > 1 else "figs"
os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "axes.titleweight": "bold"})
halo = [pe.withStroke(linewidth=3, foreground="white")]
Y0, Y1 = 2021, 2026

g = n.grid(20); ext = g["extent"]; l, r, b, t = ext
mask = np.load("mask20.npy"); wc = np.load("wc20.npy"); hansen = np.load("hansen20.npy")
v0, v1 = np.load(f"ndvi_summer_{Y0}.npy"), np.load(f"ndvi_summer_{Y1}.npy")
d = v1 - v0
LC = {"Forest": 10, "Grassland": 30, "Cropland": 40, "Built-up": 50}
LC_COL = {"Forest": "#2e7d32", "Grassland": "#8bbf3f", "Cropland": "#d4a017", "Built-up": "#8c8c8c"}

# ---------------- numbers ----------------
lc_stats = {}
for nm, c in LC.items():
    k = mask & (wc == c)
    lc_stats[nm] = dict(area_km2=round(float(k.sum()) * 4e-4, 1), ndvi_before=round(float(np.nanmedian(v0[k])), 3),
                        ndvi_after=round(float(np.nanmedian(v1[k])), 3), median_change=round(float(np.nanmedian(d[k])), 3),
                        share_drop_gt_0p1=round(float(np.nanmean(d[k] <= -0.1)), 3))
forest = mask & (wc == 10)
hl = mask & np.isin(hansen, (22, 23, 24))
stable = forest & (hansen == 0)
forest_check = dict(
    hansen_loss_2022_2024_ha=round(float(hl.sum()) * 0.04),
    hansen_loss_ndvi=[round(float(np.nanmedian(v0[hl])), 3), round(float(np.nanmedian(v1[hl])), 3)],
    stable_forest_ndvi=[round(float(np.nanmedian(v0[stable])), 3), round(float(np.nanmedian(v1[stable])), 3)],
    hansen_loss_share_drop_gt_0p1=round(float(np.nanmean(d[hl] <= -0.1)), 3),
    stable_forest_share_drop_gt_0p1=round(float(np.nanmean(d[stable] <= -0.1)), 3),
)
summary = dict(years=[Y0, Y1], country_km2=round(float(mask.sum()) * 4e-4, 1),
               coverage={str(y): round(float(np.isfinite(v[mask]).mean()), 4) for y, v in ((Y0, v0), (Y1, v1))},
               country_median_ndvi=[round(float(np.nanmedian(v0[mask])), 3), round(float(np.nanmedian(v1[mask])), 3)],
               share_country_drop_gt_0p1=round(float(np.nanmean(d[mask] <= -0.1)), 3),
               share_country_gain_gt_0p1=round(float(np.nanmean(d[mask] >= 0.1)), 3),
               by_landcover=lc_stats, forest_check=forest_check)

# ---------------- helpers ----------------
def outline(ax, lw_c=0.5, lw_n=1.2):
    for geom in n.GEOMS:
        for poly in getattr(shape(geom), "geoms", [shape(geom)]):
            x, y = poly.exterior.xy; ax.plot(x, y, color="#555", lw=lw_c, alpha=0.7)
    for poly in getattr(n.COUNTRY, "geoms", [n.COUNTRY]):
        x, y = poly.exterior.xy; ax.plot(x, y, color="#222", lw=lw_n)

def canton_labels(ax, fs=8):
    for geom, name in zip(n.GEOMS, n.NAMES):
        p = shape(geom).representative_point()
        ax.text(p.x, p.y, name, fontsize=fs, ha="center", va="center", color="#222", path_effects=halo)

def frame(ax, km=10, north=True):
    ax.set_xlim(l, r); ax.set_ylim(b, t); ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values(): s.set_visible(False)
    x0, y0, L = l + 2500, b + 3000, km * 1000
    ax.plot([x0, x0 + L], [y0, y0], color="k", lw=5, solid_capstyle="butt")
    ax.plot([x0 + L / 2, x0 + L], [y0, y0], color="w", lw=3, solid_capstyle="butt")
    ax.text(x0 + L / 2, y0 + 1200, f"{km} km", ha="center", fontsize=9, weight="bold", path_effects=halo)
    if north:
        ax.annotate("N", xy=(r - 3500, t - 2500), xytext=(r - 3500, t - 8000), ha="center", fontsize=12, weight="bold",
                    arrowprops=dict(arrowstyle="-|>", color="k", lw=1.6), path_effects=halo)

def masked(a):
    a = a.copy(); a[~mask] = np.nan; return np.ma.masked_invalid(a)

SRC = ("Sentinel-2 L2A (Element84 Earth Search), median of all clear pixels Jun–Aug, 20 m, LUREF (EPSG:2169). "
       "Borders: geoBoundaries (CC BY 4.0). Map: Younes Makhlouk")

# ---------- 1. NDVI 2021 and 2026 ----------
fig, axes = plt.subplots(1, 2, figsize=(10.5, 6.9))
fig.subplots_adjust(top=0.9, bottom=0.07, left=0.02, right=0.88, wspace=0.03)
for ax, v, y in zip(axes, (v0, v1), (Y0, Y1)):
    im = ax.imshow(masked(v), extent=ext, cmap="RdYlGn", vmin=0.1, vmax=0.95, interpolation="nearest")
    outline(ax); frame(ax, north=(y == Y1)); ax.set_title(f"Summer {y} (June–August)", loc="left", fontsize=11)
cax = fig.add_axes([0.9, 0.25, 0.018, 0.5]); cb = fig.colorbar(im, cax=cax); cb.set_label("NDVI (higher = denser, greener vegetation)")
fig.suptitle("How green was Luxembourg? Sentinel-2 NDVI, summer 2021 and summer 2026", y=0.98, x=0.03, ha="left", fontweight="bold", fontsize=12.5)
fig.text(0.03, 0.015, SRC, fontsize=7.2, color="#555")
fig.savefig(f"{OUT}/01_ndvi_{Y0}_{Y1}.png", dpi=150, bbox_inches="tight"); plt.close(fig)

# ---------- 2. Change map ----------
fig, ax = plt.subplots(figsize=(7.2, 8.6))
im = ax.imshow(masked(d), extent=ext, cmap="BrBG", vmin=-0.4, vmax=0.4, interpolation="nearest")
outline(ax); canton_labels(ax); frame(ax)
cb = fig.colorbar(im, ax=ax, shrink=0.55, pad=0.02, extend="both"); cb.set_label(f"NDVI change, {Y1} minus {Y0}")
ax.set_title(f"NDVI change, summer {Y0} → summer {Y1}\nbrown = less green in {Y1}, blue-green = greener", loc="left", fontsize=11)
fig.text(0.08, 0.06, SRC, fontsize=6.6, color="#555", wrap=True)
fig.savefig(f"{OUT}/02_ndvi_change.png", dpi=150, bbox_inches="tight"); plt.close(fig)

# ---------- 3. Change by land cover ----------
fig, ax = plt.subplots(figsize=(7.6, 3.9))
names = list(LC); x = np.arange(len(names)); w = 0.36
b0 = [lc_stats[k]["ndvi_before"] for k in names]; b1 = [lc_stats[k]["ndvi_after"] for k in names]
ax.bar(x - w / 2, b0, w, color=[LC_COL[k] for k in names], alpha=0.45)
ax.bar(x + w / 2, b1, w, color=[LC_COL[k] for k in names])
for i, k in enumerate(names):
    ax.text(x[i] - w / 2, b0[i] + 0.015, f"{b0[i]:.2f}", ha="center", fontsize=8.5)
    ax.text(x[i] + w / 2, b1[i] + 0.015, f"{b1[i]:.2f}", ha="center", fontsize=8.5, weight="bold")
ax.set_xticks(x, [f"{k}\n{lc_stats[k]['area_km2']:.0f} km²" for k in names])
ax.set_ylim(0, 1); ax.set_ylabel("Median NDVI")
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.legend(handles=[Patch(color="#999", alpha=0.45, label=f"Summer {Y0} (light bar)"), Patch(color="#555", label=f"Summer {Y1} (dark bar)")],
          loc="upper right", fontsize=8.5, frameon=False)
ax.set_title("Median summer NDVI by land cover (ESA WorldCover 2021)", loc="left", fontsize=11)
fig.savefig(f"{OUT}/03_ndvi_by_landcover.png", dpi=150, bbox_inches="tight"); plt.close(fig)

# ---------- 4. Time series by land cover ----------
if os.path.exists("ndvi_timeseries_lux.csv"):
    ts = pd.read_csv("ndvi_timeseries_lux.csv", parse_dates=["date"]).dropna(subset=["date"])
    ts = ts[ts.clear >= 0.3].copy()
    cols = {"Forest": LC_COL["Forest"], "Grassland": LC_COL["Grassland"], "Cropland": LC_COL["Cropland"]}
    fig, axes = plt.subplots(2, 1, figsize=(11, 7.4), gridspec_kw=dict(height_ratios=[1.35, 1]))
    ax = axes[0]
    for k, c in cols.items():
        s = ts.set_index("date")[k].dropna()
        ax.scatter(s.index, s.values, s=7, color=c, alpha=0.4, lw=0)
        roll = s.rolling("45D", center=True, min_periods=2).median()
        brk = np.cumsum(roll.index.to_series().diff().dt.days.fillna(0).values > 50)
        for i, sid in enumerate(np.unique(brk)):
            part = roll[brk == sid]
            ax.plot(part.index, part.values, color=c, lw=1.7, label=k if i == 0 else None)
    ax.set_ylabel("Median NDVI"); ax.set_ylim(0, 1); ax.grid(axis="y", color="#e8e8e8")
    ax.legend(loc="lower left", ncol=3, fontsize=9, frameon=False)
    ax.set_title("Every usable Sentinel-2 date over Luxembourg, 2019–2026 (dots), with a 45-day running median (lines)", loc="left", fontsize=10.5)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    ax = axes[1]
    ts["year"] = ts.date.dt.year
    sm = ts[ts.date.dt.month.isin([6, 7, 8])]
    summ = sm.groupby("year")[list(cols)].median()
    nsum = sm.groupby("year").size()
    anom = summ - summ.mean()
    wb = 0.26
    for i, (k, c) in enumerate(cols.items()):
        ax.bar(anom.index + (i - 1) * wb, anom[k], width=wb, color=c, label=k)
    ax.axhline(0, color="#333", lw=0.8)
    ax.set_xticks(anom.index, [f"{y}\n({nsum.get(y, 0)} dates)" for y in anom.index], fontsize=8.5)
    ax.set_ylabel("Summer NDVI minus\n2019–2026 average")
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    ax.set_title("Was the summer (June–August) greener or browner than usual?", loc="left", fontsize=10.5)
    fig.tight_layout(); fig.savefig(f"{OUT}/04_timeseries.png", dpi=150, bbox_inches="tight"); plt.close(fig)
    summary["timeseries"] = dict(dates_used=int(len(ts)), summer_dates={int(k): int(v) for k, v in nsum.items()},
                                 summer_median=summ.round(3).to_dict(orient="index"),
                                 summer_anomaly=anom.round(3).to_dict(orient="index"))
    for mth in (6, 7, 8):
        sub = ts[ts.date.dt.month == mth].groupby("year")[list(cols)].median().round(3)
        summary["timeseries"][f"month_{mth}_median"] = sub.to_dict(orient="index")
    print("summer medians:\n", summ.round(3).to_string()); print("anomalies:\n", anom.round(3).to_string())
    for mth in (6, 7, 8):
        print(f"month {mth}:\n", ts[ts.date.dt.month == mth].groupby("year")[list(cols)].agg(["median", "count"]).round(3).to_string())

json.dump(summary, open("ndvi_summary.json", "w", encoding="utf-8"), indent=1, default=str)
print(json.dumps({k: v for k, v in summary.items() if k != "timeseries"}, indent=1))
print("figures done")
