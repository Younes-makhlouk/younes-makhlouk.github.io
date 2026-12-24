"""Reservoir water area per date, water occurrence map and figures (Sidi Mohammed Ben Abdellah reservoir)."""
import sys, os, glob, json, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
import matplotlib.dates as mdates
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from scipy import ndimage
from rasterio.enums import Resampling
from pyproj import Transformer
from pystac_client import Client
import s2lib as s
from smba_run import G, BBOX

OUT = sys.argv[1] if len(sys.argv) > 1 else "figs_rabat"; os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "axes.titleweight": "bold"})
halo = [pe.withStroke(linewidth=3, foreground="white")]
H, W = G["height"], G["width"]; L, R, B, T = G["extent"]; ext = (L, R, B, T)
to = Transformer.from_crs("EPSG:4326", G["crs"], always_xy=True)
unpack = lambda a: np.unpackbits(a)[: H * W].reshape(H, W).astype(bool)

files = sorted(glob.glob("smba_dates2/*.npz"))
dates, waters, clears = [], [], []
for f in files:
    z = np.load(f); dates.append(os.path.basename(f)[:10]); waters.append(np.packbits(unpack(z["water"]))); clears.append(z["clear"])
nw = np.zeros((H, W), "int32"); nc = np.zeros((H, W), "int32")
for wv, cv in zip(waters, clears):
    w, c = unpack(wv), unpack(cv); nw += w & c; nc += c
occ = np.where(nc > 0, nw / np.maximum(nc, 1), np.nan)

# lake zone = everything that was water on >= 5 % of clear looks, connected to the reservoir centre
cx, cy = to.transform(-6.70, 33.88)
seed = (int((T - cy) / G["res"]), int((cx - L) / G["res"]))
cand = ndimage.binary_closing(np.nan_to_num(occ) >= 0.05, iterations=2)
lab, _ = ndimage.label(cand)
# pick the component nearest to the seed
dist_to = ndimage.distance_transform_edt(lab == 0, return_indices=True)[1]
zone = lab == lab[tuple(dist_to[:, seed[0], seed[1]])]
print("lake zone %.1f km2" % (zone.sum() * 4e-4))

rows = []
for d, wv, cv in zip(dates, waters, clears):
    w, c = unpack(wv), unpack(cv)
    cov = (c & zone).sum() / zone.sum()
    rows.append(dict(date=d, coverage=round(float(cov), 4), water_km2=round(float((w & c & zone).sum()) * 4e-4, 3)))
df = pd.DataFrame(rows); df["date"] = pd.to_datetime(df.date)
good = df[df.coverage >= 0.98].copy()
# robust outlier screen: drop dates far from their 90-day rolling median (thin cloud, haze, shadows)
good = good.set_index("date").sort_index()
med = good.water_km2.rolling("90D", center=True, min_periods=3).median()
good["outlier"] = (good.water_km2 - med).abs() > 0.15 * med
# second screen: a single date that jumps > 8 % away from BOTH neighbours (within 60 days) and back is not physical
g2 = good[~good.outlier]; v = g2.water_km2.values; dd = g2.index.values
for i in range(1, len(g2) - 1):
    a_, b_ = v[i] - v[i - 1], v[i] - v[i + 1]
    if np.sign(a_) == np.sign(b_) and min(abs(a_), abs(b_)) > 0.08 * v[i] and (dd[i + 1] - dd[i - 1]) / np.timedelta64(1, "D") <= 60:
        good.loc[g2.index[i], "outlier"] = True
df.to_csv("smba_all_dates.csv", index=False)
ts = good[~good.outlier].reset_index()
ts.to_csv("smba_water_area.csv", index=False)
print("dates total %d, full coverage %d, outliers %d, used %d" % (len(df), len(good), int(good.outlier.sum()), len(ts)))

yr = ts.assign(year=ts.date.dt.year).groupby("year").water_km2.agg(["min", "max", "median", "count"]).round(2)
print(yr.to_string())
imin, imax = ts.water_km2.idxmin(), ts.water_km2.idxmax()
dmin, dmax = ts.date[imin].strftime("%Y-%m-%d"), ts.date[imax].strftime("%Y-%m-%d")
summary = dict(zone_km2=round(float(zone.sum()) * 4e-4, 2), dates_downloaded=len(df), dates_full_coverage=len(good), outliers=int(good.outlier.sum()), dates_used=len(ts),
               min=dict(date=dmin, km2=float(ts.water_km2[imin])), max=dict(date=dmax, km2=float(ts.water_km2[imax])),
               by_year=yr.reset_index().to_dict(orient="records"))

# ---------- 1. time series ----------
fig, ax = plt.subplots(figsize=(11, 4.6))
ax.plot(ts.date, ts.water_km2, "-", color="#9ecae1", lw=1, zorder=1)
ax.scatter(ts.date, ts.water_km2, s=12, color="#1f78b4", zorder=2)
ax.axvline(pd.Timestamp("2023-08-28"), color="#e6550d", lw=1.2, ls="--")
ax.set_ylim(min(10, ts.water_km2.min() - 2), ts.water_km2.max() + 3)
ax.text(pd.Timestamp("2023-08-01"), ax.get_ylim()[1] - 0.6, "Water transfer from the Sebou\nbasin starts (28 Aug 2023)",
        color="#e6550d", fontsize=8.5, va="top", ha="right")
for d_, lab_ in ((dmin, "lowest"), (dmax, "highest")):
    r_ = ts[ts.date == pd.Timestamp(d_)].iloc[0]
    ax.annotate(f"{lab_}: {r_.water_km2:.1f} km² ({pd.Timestamp(d_):%d %b %Y})", xy=(r_.date, r_.water_km2),
                xytext=(28, 4 if lab_ == "highest" else -2), textcoords="offset points", ha="left", va="center", fontsize=8.5,
                arrowprops=dict(arrowstyle="-", color="#555", lw=0.8))
ax.set_ylabel("Water surface (km²)"); ax.grid(axis="y", color="#e8e8e8")
ax.xaxis.set_major_locator(mdates.YearLocator()); ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
for sp in ("top", "right"): ax.spines[sp].set_visible(False)
ax.set_title(f"Water surface of the Sidi Mohammed Ben Abdellah reservoir, {len(ts)} cloud-free Sentinel-2 dates {ts.date.dt.year.min()}–{ts.date.dt.year.max()}", loc="left", fontsize=11)
fig.savefig(f"{OUT}/02_water_area_timeseries.png", dpi=150, bbox_inches="tight"); plt.close(fig)

# ---------- 2. maps: lowest vs highest extent, and occurrence ----------
cat = Client.open("https://earth-search.aws.element84.com/v1")
def rgb_for(date):
    its = s.group_by_date(list(cat.search(collections=["sentinel-2-l2a"], bbox=BBOX, datetime=f"{date}/{date}").items())).get(date, [])
    out = np.full((H, W, 3), np.nan, "float32")
    for it in its:
        off = s.offset_for(it)
        a = np.dstack([s.read(it.assets[k].href, G) for k in ("red", "green", "blue")]) - off
        ok = np.isnan(out[..., 0]) & (a[..., 0] > 0); out[ok] = a[ok] / 10000
    return out
bg = rgb_for(dmax)
wmin = unpack(waters[dates.index(dmin)]) & zone; wmax = unpack(waters[dates.index(dmax)]) & zone
img = np.clip(np.nan_to_num(bg, nan=1) / 0.18, 0, 1) ** 0.85
fig, axes = plt.subplots(1, 2, figsize=(11, 7.9))
fig.subplots_adjust(left=0.02, right=0.86, top=0.9, bottom=0.07, wspace=0.04)
y0_, y1_ = ts.date.dt.year.min(), ts.date.dt.year.max()
ax = axes[0]; ax.imshow(img, extent=ext)
ax.imshow(np.ma.masked_where(~wmax, np.ones((H, W))), extent=ext, cmap=matplotlib.colors.ListedColormap(["#6baed6"]), alpha=0.9)
ax.imshow(np.ma.masked_where(~wmin, np.ones((H, W))), extent=ext, cmap=matplotlib.colors.ListedColormap(["#08306b"]), alpha=0.95)
ax.legend(handles=[Patch(color="#6baed6", label=f"Highest, {dmax}: {ts.water_km2[imax]:.1f} km²"),
                   Patch(color="#08306b", label=f"Lowest, {dmin}: {ts.water_km2[imin]:.1f} km²")], loc="lower right", fontsize=8.5, framealpha=0.92)
ax.set_title(f"Lowest and highest water surface, {y0_}–{y1_}", loc="left", fontsize=10.5)
ax = axes[1]; ax.imshow(img, extent=ext)
oc = np.where(zone, occ * 100, np.nan)
im = ax.imshow(np.ma.masked_invalid(np.where(oc >= 1, oc, np.nan)), extent=ext, cmap="Blues", vmin=0, vmax=100)
cax = fig.add_axes([0.875, 0.3, 0.016, 0.4]); cb = fig.colorbar(im, cax=cax); cb.set_label("Share of clear images with water (%)")
ax.set_title(f"How often each pixel was water, {y0_}–{y1_}", loc="left", fontsize=10.5)
for ax in axes:
    ax.set_xlim(L, R); ax.set_ylim(B, T); ax.set_xticks([]); ax.set_yticks([])
    x0, y0 = L + 1200, B + 1500
    ax.plot([x0, x0 + 5000], [y0, y0], color="k", lw=5, solid_capstyle="butt"); ax.plot([x0 + 2500, x0 + 5000], [y0, y0], color="w", lw=3, solid_capstyle="butt")
    ax.text(x0 + 2500, y0 + 600, "5 km", ha="center", fontsize=9, weight="bold", path_effects=halo)
    ax.annotate("N", xy=(R - 1500, T - 1200), xytext=(R - 1500, T - 4200), ha="center", fontsize=12, weight="bold",
                arrowprops=dict(arrowstyle="-|>", color="k", lw=1.6), path_effects=halo)
fig.suptitle("Sidi Mohammed Ben Abdellah reservoir (Oued Bouregreg, upstream of Rabat)", y=0.97, x=0.02, ha="left", fontweight="bold", fontsize=12)
fig.text(0.02, 0.035, f"Sentinel-2 L2A, water = MNDWI > 0 or NDWI > 0 on clear pixels (SCL). Background: Sentinel-2 true colour {dmax}. UTM 29N, 20 m. Map: Younes Makhlouk",
         fontsize=7.5, color="#555")
fig.savefig(f"{OUT}/01_reservoir_maps.png", dpi=150, bbox_inches="tight"); plt.close(fig)

# thumbnail
fig = plt.figure(figsize=(8, 4.5), dpi=120); ax = fig.add_axes([0, 0, 1, 1]); ax.imshow(img, extent=ext)
ax.imshow(np.ma.masked_where(~wmax, np.ones((H, W))), extent=ext, cmap=matplotlib.colors.ListedColormap(["#6baed6"]), alpha=0.9)
ax.imshow(np.ma.masked_where(~wmin, np.ones((H, W))), extent=ext, cmap=matplotlib.colors.ListedColormap(["#08306b"]), alpha=0.95)
rows_, cols_ = np.where(zone); zx = L + cols_.mean() * 20; zy = T - rows_.mean() * 20
Wt, Ht = 16000, 9000; ax.set_xlim(zx - Wt / 2, zx + Wt / 2); ax.set_ylim(zy - Ht / 2, zy + Ht / 2); ax.axis("off")
fig.savefig(f"{OUT}/thumb.png", dpi=120); plt.close(fig)
from PIL import Image; Image.open(f"{OUT}/thumb.png").convert("RGB").save(f"{OUT}/thumb.jpg", quality=85)
json.dump(summary, open("smba_summary.json", "w"), indent=1, default=str)
print(json.dumps({k: v for k, v in summary.items() if k != "by_year"}, indent=1, default=str))
