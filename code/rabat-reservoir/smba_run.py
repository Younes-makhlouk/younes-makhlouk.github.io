"""Water surface of the Sidi Mohammed Ben Abdellah reservoir (Bouregreg, Rabat) from every Sentinel-2 date 2016-2026."""
import os, time, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor, as_completed
from rasterio.enums import Resampling
from pystac_client import Client
import s2lib as s

BBOX = (-6.80, 33.76, -6.60, 34.00)
G = s.grid(BBOX, "EPSG:32629", 20)
OUTDIR = "smba_dates2"   # v2: water = MNDWI > 0 OR NDWI > 0 (v1 used MNDWI only and missed algae-green water)
os.makedirs(OUTDIR, exist_ok=True)

def one(d, items):
    f = f"{OUTDIR}/{d}.npz"
    if os.path.exists(f):
        return d
    water = np.zeros((G["height"], G["width"]), bool); clear = np.zeros_like(water)
    for it in items:
        scl = s.read(it.assets["scl"].href, G, Resampling.nearest, "uint8")
        ok = np.isin(scl, [2, 4, 5, 6, 7, 11]) & ~clear        # 2 dark area, 4 veg, 5 soil, 6 water, 7 unclassified, 11 snow (never here)
        if not ok.any():
            continue
        off = s.offset_for(it)
        g_ = s.read(it.assets["green"].href, G) - off
        sw = s.read(it.assets["swir16"].href, G) - off
        nir = s.read(it.assets["nir"].href, G) - off
        ok &= (g_ > 0) & (sw > 0) & (nir > 0)
        mndwi = (g_ - sw) / (g_ + sw + 1e-6)
        ndwi = (g_ - nir) / (g_ + nir + 1e-6)
        # MNDWI alone misses dark-green (algae) water in late summer; NDWI catches it
        water[ok] = (mndwi[ok] > 0) | (ndwi[ok] > 0)
        clear |= ok
    np.savez_compressed(f, water=np.packbits(water), clear=np.packbits(clear))
    return d

if __name__ == "__main__":
    cat = Client.open("https://earth-search.aws.element84.com/v1")
    items = list(cat.search(collections=["sentinel-2-l2a"], bbox=BBOX, datetime="2016-01-01/2026-12-15",
                            query={"eo:cloud_cover": {"lt": 60}}, max_items=10000).items())
    dates = s.group_by_date(items)
    # a reservoir changes slowly: keep the 2 clearest dates per month (plus any date already downloaded)
    cc = {d: np.mean([i.properties["eo:cloud_cover"] for i in its]) for d, its in dates.items()}
    keep = set(d for d in dates if os.path.exists(f"smba_dates/{d}.npz") or os.path.exists(f"{OUTDIR}/{d}.npz"))  # same date set as v1
    for ym in sorted({d[:7] for d in dates}):
        keep |= set(sorted((d for d in dates if d[:7] == ym), key=lambda d: cc[d])[:2])
    dates = {d: dates[d] for d in sorted(keep)}
    print("items", len(items), "dates kept", len(dates), flush=True)
    t0 = time.time()
    with ThreadPoolExecutor(12) as ex:
        futs = [ex.submit(one, d, its) for d, its in dates.items()]
        for i, f in enumerate(as_completed(futs), 1):
            try: f.result()
            except Exception as e: print("ERR", str(e)[:150], flush=True)
            if i % 100 == 0: print(f"{i}/{len(futs)} {time.time()-t0:.0f}s", flush=True)
    print("done %.0fs" % (time.time() - t0))
