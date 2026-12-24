"""Cloud-free Sentinel-2 true-colour background (summer 2023) on the flood grid."""
# Made with AI help (Claude).
import numpy as np, warnings
warnings.filterwarnings("ignore")
from collections import defaultdict
from pystac_client import Client
from rasterio.enums import Resampling
import floodlib as f
g = f.grid(20)
cat = Client.open("https://earth-search.aws.element84.com/v1")
items = list(cat.search(collections=["sentinel-2-l2a"], bbox=f.BBOX, datetime="2023-05-15/2023-09-30",
                        query={"eo:cloud_cover": {"lt": 3}}).items())
byd = defaultdict(list)
for it in items: byd[it.datetime.date().isoformat()].append(it)
best = None
for d, its in sorted(byd.items(), key=lambda kv: -len(kv[1])):
    rgb = []
    for band in ("red", "green", "blue"):
        layers = [f.read(it.assets[band].href, g, Resampling.average, nodata=0) for it in its]
        rgb.append(np.nanmax(np.array(layers), axis=0))
    rgb = np.dstack(rgb) / 10000
    cover = np.isfinite(rgb[..., 0]).mean()
    print(d, len(its), "tiles, coverage %.3f" % cover)
    if cover > 0.99:
        best = d; np.save("s2_rgb.npy", rgb.astype("float32")); break
print("background date:", best)
