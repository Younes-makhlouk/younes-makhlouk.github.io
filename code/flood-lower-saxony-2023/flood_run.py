"""Map the Christmas 2023 flood on the Aller/Weser (Verden) from Sentinel-1 RTC (change detection)."""
# Made with AI help (Claude).
import json, time, warnings, numpy as np
warnings.filterwarnings("ignore")
from scipy import ndimage
from rasterio.enums import Resampling
import floodlib as f

g = f.grid(20)
cat = f.catalog()
ORBIT = 139                                   # descending pass, 05:42 UTC
post = f.acquisitions(cat, "2023-12-27/2023-12-27")
ref = f.acquisitions(cat, "2023-08-01/2023-10-31")
ref_keys = [k for k in ref if k[1] == ORBIT]
print("reference passes:", [k[0] for k in ref_keys])

def smooth(db):                                # 3x3 median filter against speckle
    return ndimage.median_filter(np.nan_to_num(db, nan=0.0), size=3)

t0 = time.time()
ref_db = smooth(np.nanmedian([f.read_pass(ref[k], g) for k in ref_keys], axis=0))
print("reference done %.0fs" % (time.time() - t0))
dates = [k for k in post if k[1] == ORBIT and k[0] == "2023-12-27"]   # 8 Jan excluded: whole scene darker (frost/snow)
post_db = {k[0]: smooth(f.read_pass(post[k], g)) for k in dates}
print("post passes:", list(post_db), "%.0fs" % (time.time() - t0))

# Water threshold: the gap between the water and land peaks of the histogram
def valley(x, lo=-19, hi=-11):
    """Lowest point of the smoothed histogram between the water peak (~-20 dB) and the land peak (~-9 dB)."""
    h, e = np.histogram(x[np.isfinite(x) & (x > -30) & (x < 0)], bins=150)
    c = (e[:-1] + e[1:]) / 2
    hs = np.convolve(h, np.ones(5) / 5, mode="same")
    sel = (c > lo) & (c < hi)
    return float(c[sel][np.argmin(hs[sel])])
T = valley(post_db["2023-12-27"])
print("threshold (dB):", round(T, 2))

# Permanent water: ESA WorldCover 2021 class 80, plus anything already dark in the reference
WC = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N51E009_Map.tif"
wc = f.read(WC, g, Resampling.mode, nodata=0)
perm = (wc == 80) | (ref_db < T)

# Slope from Copernicus DEM 30 m (radar shadow / layover areas are excluded)
dem_items = list(cat.search(collections=["cop-dem-glo-30"], bbox=f.BBOX).items())
dem = np.nanmax([f.read(it.assets["data"].href, g, Resampling.bilinear) for it in dem_items], axis=0)
gy, gx = np.gradient(dem, g["res"])
slope = np.degrees(np.arctan(np.hypot(gx, gy)))

def flood_mask(db):
    m = (db < T) & ((db - ref_db) < -3) & ~perm & (slope < 5)
    lab, n = ndimage.label(m)
    sizes = ndimage.sum(m, lab, range(1, n + 1))
    return np.isin(lab, 1 + np.where(sizes >= 25)[0])        # drop patches < 1 ha

floods = {d: flood_mask(db) for d, db in post_db.items()}
px_km2 = (g["res"] ** 2) / 1e6
areas = {d: round(float(m.sum() * px_km2), 2) for d, m in floods.items()}
print("flooded area km2:", areas)

classes = {10: "Tree cover", 20: "Shrubland", 30: "Grassland", 40: "Cropland", 50: "Built-up",
           60: "Bare / sparse", 90: "Herbaceous wetland", 95: "Mangroves", 100: "Moss & lichen"}
peak = floods["2023-12-27"]
by_class = {name: round(float(((wc == c) & peak).sum() * px_km2), 2) for c, name in classes.items()}
print("27 Dec by land cover (km2):", by_class)

np.savez_compressed("flood_arrays.npz", ref_db=ref_db.astype("float16"), wc=wc.astype("uint8"), perm=perm, slope=slope.astype("float16"),
                    **{f"db_{d}": v.astype("float16") for d, v in post_db.items()},
                    **{f"flood_{d}": m for d, m in floods.items()})
json.dump(dict(threshold_db=T, areas_km2=areas, peak_by_landcover_km2=by_class, orbit=ORBIT,
               reference=[k[0] for k in ref_keys], extent=g["extent"], res=g["res"]), open("flood_summary.json", "w"), indent=1)
print("total %.0fs" % (time.time() - t0))
