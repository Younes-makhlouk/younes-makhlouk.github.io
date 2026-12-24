"""Forest check: true colour vs NDVI at the place with the most Global Forest Watch (Hansen) loss in 2022-2024."""
# Made with AI help (Claude).
import sys, os, glob, json, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.lines import Line2D
from scipy import ndimage
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from pyproj import Transformer
from pystac_client import Client
import ndvilib as n

OUT = sys.argv[1] if len(sys.argv) > 1 else "figs"
plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "axes.titleweight": "bold"})
halo = [pe.withStroke(linewidth=3, foreground="white")]
g = n.grid(20); l, r, b, t = g["extent"]
mask = np.load("mask20.npy"); hansen = np.load("hansen20.npy")
hl = mask & np.isin(hansen, (22, 23, 24))

WIN = 150                                   # 150 px x 20 m = 3 km
dens = ndimage.uniform_filter(hl.astype("float32"), size=WIN, mode="constant")
cy, cx = np.unravel_index(np.argmax(dens), dens.shape)
py, px = cy - WIN // 2, cx - WIN // 2
zx0, zy1 = l + px * 20, t - py * 20; zx1, zy0 = zx0 + WIN * 20, zy1 - WIN * 20
lon, lat = Transformer.from_crs(n.CRS, "EPSG:4326", always_xy=True).transform((zx0 + zx1) / 2, (zy0 + zy1) / 2)
hz = hansen[py:py + WIN, px:px + WIN]
print("window centre %.4f E %.4f N, Hansen loss 2022-24 in window: %.1f ha" % (lon, lat, np.isin(hz, (22, 23, 24)).sum() * 0.04))

def clearest(year):
    best = None
    for f in sorted(glob.glob(f"dates20/{year}-*.npy")):
        frac = float(np.isfinite(np.load(f)[py:py + WIN, px:px + WIN]).mean())
        if best is None or frac > best[1] + 1e-9:
            best = (os.path.basename(f)[:10], frac)
    return best

gz = dict(transform=from_origin(zx0, zy1, 10, 10), width=WIN * 2, height=WIN * 2, res=10)
cat = Client.open("https://earth-search.aws.element84.com/v1")

def bands_for(date):
    its = list(cat.search(collections=["sentinel-2-l2a"], bbox=[lon - 0.03, lat - 0.03, lon + 0.03, lat + 0.03],
                          datetime=f"{date}/{date}").items())
    its = n.group_by_date(its).get(date, [])
    out = np.full((gz["height"], gz["width"], 4), np.nan, dtype="float32")
    for it in its:
        off = n.offset_for(it)
        a = np.dstack([n.read(it.assets[k].href, gz, Resampling.bilinear) for k in ("red", "green", "blue", "nir")]) - off
        ok = np.isnan(out[..., 0]) & (a[..., 0] > 0)
        out[ok] = a[ok] / 10000
    return out

dates = [clearest(2021), clearest(2026)]
print("dates:", dates)
data = [bands_for(dt) for dt, _ in dates]

xs = zx0 + (np.arange(WIN) + 0.5) * 20; ys = zy1 - (np.arange(WIN) + 0.5) * 20
fig, axes = plt.subplots(2, 2, figsize=(10, 9.0), gridspec_kw=dict(hspace=0.12, wspace=0.06))
for j, ((dt, _), a) in enumerate(zip(dates, data)):
    rgb = np.clip(a[..., :3] / 0.15, 0, 1) ** 0.8
    ndvi = (a[..., 3] - a[..., 0]) / (a[..., 3] + a[..., 0])
    axes[0, j].imshow(rgb, extent=(zx0, zx1, zy0, zy1))
    im = axes[1, j].imshow(ndvi, extent=(zx0, zx1, zy0, zy1), cmap="RdYlGn", vmin=0.1, vmax=0.95)
    axes[0, j].set_title(f"True colour, {dt}", loc="left", fontsize=10.5)
    axes[1, j].set_title(f"NDVI, {dt}", loc="left", fontsize=10.5)
    for ax in axes[:, j]:
        ax.contour(xs, ys, np.isin(hz, (22, 23, 24)).astype(float), levels=[0.5], colors="#00e5ff", linewidths=1.0)
        ax.set_xlim(zx0, zx1); ax.set_ylim(zy0, zy1); ax.set_xticks([]); ax.set_yticks([])
        x0, y0 = zx0 + 150, zy0 + 180
        ax.plot([x0, x0 + 1000], [y0, y0], color="k", lw=5, solid_capstyle="butt")
        ax.plot([x0 + 500, x0 + 1000], [y0, y0], color="w", lw=3, solid_capstyle="butt")
        ax.text(x0 + 500, y0 + 90, "1 km", ha="center", fontsize=9, weight="bold", path_effects=halo)
cb = fig.colorbar(im, ax=axes.ravel().tolist(), shrink=0.35, pad=0.02, anchor=(0.0, 0.1)); cb.set_label("NDVI (bottom row)")
fig.legend(handles=[Line2D([], [], color="#00e5ff", lw=2, label="Forest loss 2022–2024 (Global Forest Watch / Hansen GFC v1.12)")],
           loc="lower center", ncol=1, fontsize=9, frameon=False, bbox_to_anchor=(0.45, 0.04))
fig.suptitle("Forest check: areas marked as forest loss in 2022–2024 are green again by June 2026", x=0.06, ha="left", fontweight="bold", fontsize=12.5)
fig.text(0.06, 0.012, "3 × 3 km window with the most Hansen loss 2022–2024 in Luxembourg (centre %.3f° E, %.3f° N). Sentinel-2 L2A at 10 m." % (lon, lat),
         fontsize=8, color="#555")
fig.savefig(f"{OUT}/05_forest_check.png", dpi=140, bbox_inches="tight"); plt.close(fig)

# NDVI inside vs outside the loss outline, per date (10 m)
loss10 = np.kron(np.isin(hz, (22, 23, 24)), np.ones((2, 2), bool))
res = {}
for (dt, _), a in zip(dates, data):
    nd = (a[..., 3] - a[..., 0]) / (a[..., 3] + a[..., 0])
    res[dt] = dict(loss=round(float(np.nanmedian(nd[loss10])), 3), other=round(float(np.nanmedian(nd[~loss10])), 3))
json.dump(dict(lon=lon, lat=lat, window_km=3, dates=dates, ndvi_inside_vs_outside=res,
               hansen_loss_ha_in_window=round(float(np.isin(hz, (22, 23, 24)).sum()) * 0.04, 1)),
          open("forest_check.json", "w"), indent=1)
print(res)
