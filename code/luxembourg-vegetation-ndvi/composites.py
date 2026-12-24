"""Summer (Jun–Aug) median NDVI composites for Luxembourg at 20 m."""
# Made with AI help (Claude).
import os, sys, time, numpy as np
from concurrent.futures import ThreadPoolExecutor
from pystac_client import Client
import ndvilib as n

g = n.grid(20)
mask = n.country_mask(g)
os.makedirs("dates20", exist_ok=True)
np.save("mask20.npy", mask); np.save("cantons20.npy", n.canton_raster(g)); np.save("wc20.npy", n.worldcover(g))
print("grid", g["width"], "x", g["height"], "| country px", int(mask.sum()), flush=True)
cat = Client.open("https://earth-search.aws.element84.com/v1")

def run_date(d, items):
    f = f"dates20/{d}.npy"
    if not os.path.exists(f):
        nd = n.ndvi_for_date(items, g)
        np.save(f, nd.astype("float16"))
    nd = np.load(f)
    return d, float(np.isfinite(nd[mask]).mean())

for yr in [int(y) for y in sys.argv[1:]]:
    t0 = time.time()
    items = list(cat.search(collections=["sentinel-2-l2a"], bbox=n.BBOX, datetime=f"{yr}-06-01/{yr}-08-31",
                            query={"eo:cloud_cover": {"lt": 40}}, max_items=3000).items())
    dates = n.group_by_date(items)
    print(yr, "dates:", len(dates), flush=True)
    with ThreadPoolExecutor(max_workers=6) as ex:
        res = list(ex.map(lambda kv: run_date(*kv), dates.items()))
    good = [d for d, frac in res if frac >= 0.05]
    print(yr, "clear fraction per date:", {d: round(fr, 2) for d, fr in res}, flush=True)
    stack = np.array([np.load(f"dates20/{d}.npy") for d in good])      # float16
    med = np.full(mask.shape, np.nan, dtype="float32"); cnt = np.zeros(mask.shape, dtype="uint8")
    for r0 in range(0, mask.shape[0], 256):                            # median in row blocks (memory)
        blk = stack[:, r0:r0 + 256].astype("float32")
        med[r0:r0 + 256] = np.nanmedian(blk, axis=0)
        cnt[r0:r0 + 256] = np.isfinite(blk).sum(axis=0)
    med[~mask] = np.nan
    np.save(f"ndvi_summer_{yr}.npy", med.astype("float32")); np.save(f"count_summer_{yr}.npy", cnt)
    print(yr, "done: %d dates used, median obs per px %d, px with <3 obs %.1f%%, %.0fs" %
          (len(good), np.median(cnt[mask]), 100 * (cnt[mask] < 3).mean(), time.time() - t0), flush=True)
