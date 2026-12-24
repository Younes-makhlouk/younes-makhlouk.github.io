"""NDVI time series 2019–2026 for Luxembourg by land cover (80 m, every usable date)."""
# Made with AI help (Claude).
import time, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor, as_completed
from pystac_client import Client
from rasterio.enums import Resampling
import ndvilib as n

g = n.grid(80)
mask = n.country_mask(g)
wc = n.worldcover(g)
CLASSES = {"Forest": 10, "Grassland": 30, "Cropland": 40}
cls_masks = {k: mask & (wc == v) for k, v in CLASSES.items()}
print("80 m grid", g["width"], "x", g["height"], {k: int(m.sum()) for k, m in cls_masks.items()}, flush=True)

cat = Client.open("https://earth-search.aws.element84.com/v1")
items = list(cat.search(collections=["sentinel-2-l2a"], bbox=n.BBOX, datetime="2019-01-01/2026-12-15",
                        query={"eo:cloud_cover": {"lt": 50}}, max_items=20000).items())
dates = n.group_by_date(items)
print("items", len(items), "dates", len(dates), flush=True)

def one(d):
    ndvi = np.full(mask.shape, np.nan, dtype="float32")
    for it in dates[d]:
        # SCL overviews are categorical (checked: 99.4 % of overview values occur in their 4x4 block)
        scl = n.read(it.assets["scl"].href, g, Resampling.nearest, "uint8")
        off = n.offset_for(it)
        red = n.read(it.assets["red"].href, g, Resampling.average) - off
        nir = n.read(it.assets["nir"].href, g, Resampling.average) - off
        ok = np.isin(scl, n.VALID_SCL) & (red > 0) & (nir > 0) & np.isnan(ndvi)
        ndvi[ok] = ((nir - red) / (nir + red))[ok]
    row = dict(date=d, clear=float(np.isfinite(ndvi[mask]).mean()))
    for k, m in cls_masks.items():
        v = ndvi[m]; v = v[np.isfinite(v)]
        row[k + "_n"] = int(v.size)
        row[k] = float(np.median(v)) if v.size >= 0.2 * m.sum() else np.nan
    return row

t0, rows = time.time(), []
with ThreadPoolExecutor(max_workers=8) as ex:
    futs = [ex.submit(one, d) for d in dates]
    for i, f in enumerate(as_completed(futs), 1):
        try:
            rows.append(f.result())
        except Exception as e:
            rows.append(dict(date="?", error=str(e)[:120]))
        if i % 50 == 0:
            print(f"{i}/{len(futs)}  {time.time()-t0:.0f}s", flush=True)
df = pd.DataFrame(rows).sort_values("date")
df.to_csv("ndvi_timeseries_lux.csv", index=False)
print(df[["Forest", "Grassland", "Cropland"]].notna().sum().to_dict(), "errors:", int(df.get("error", pd.Series(dtype=str)).notna().sum()))
print("total %.0fs" % (time.time() - t0))
