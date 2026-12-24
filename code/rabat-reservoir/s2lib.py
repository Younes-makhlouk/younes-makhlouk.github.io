"""Small Sentinel-2 helpers (Earth Search, AWS): grid, overview-aware reading, offset handling, grouping by date."""
import numpy as np, rasterio
from collections import defaultdict
from rasterio.vrt import WarpedVRT
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from pyproj import Transformer

ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", AWS_NO_SIGN_REQUEST="YES", GDAL_HTTP_MAX_RETRY="5", GDAL_HTTP_RETRY_DELAY="2")

def grid(bbox, crs, res):
    tr = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
    xs, ys = zip(*[tr.transform(x, y) for x in bbox[::2] for y in bbox[1::2]])
    l, b = np.floor(min(xs) / res) * res, np.floor(min(ys) / res) * res
    r, t = np.ceil(max(xs) / res) * res, np.ceil(max(ys) / res) * res
    return dict(crs=crs, res=res, transform=from_origin(l, t, res, res), width=int((r - l) / res), height=int((t - b) / res), extent=(l, r, b, t))

def _overview_level(src, target_res):
    """Coarsest internal overview still at least as fine as the target (Earth Search S2 overviews are exact block means)."""
    if src.crs is None or not src.crs.is_projected:
        return None
    lvl = None
    for i, f in enumerate(src.overviews(1)):
        if src.res[0] * f <= target_res + 1e-6:
            lvl = i
    return lvl

def read(href, g, resampling=Resampling.average, dtype="float32", nodata=0):
    with rasterio.Env(**ENV):
        with rasterio.open(href) as src:
            lvl = _overview_level(src, g["res"])
        with rasterio.open(href, **({} if lvl is None else {"overview_level": lvl})) as src:
            with WarpedVRT(src, crs=g["crs"], transform=g["transform"], width=g["width"], height=g["height"],
                           resampling=resampling, src_nodata=nodata, nodata=nodata) as v:
                return v.read(1).astype(dtype)

def offset_for(item):
    p = item.properties
    if p.get("earthsearch:boa_offset_applied") is True:
        return 0.0
    return None if float(p.get("s2:processing_baseline", "0") or 0) >= 4.0 else 0.0   # None = unclear -> skip

def group_by_date(items):
    best = {}
    for it in items:
        key = (it.datetime.date().isoformat(), it.properties["grid:code"])
        score = (offset_for(it) is not None, it.properties.get("earthsearch:boa_offset_applied") is True, it.id)
        if key not in best or score > best[key][0]:
            best[key] = (score, it)
    out = defaultdict(list)
    for (d, _), (_, it) in best.items():
        if offset_for(it) is not None:
            out[d].append(it)
    return dict(sorted(out.items()))
