"""Sentinel-2 NDVI for Luxembourg on the national grid (LUREF, EPSG:2169)."""
# Made with AI help (Claude).
import os, json, urllib.request, numpy as np, rasterio
from collections import defaultdict
from rasterio.vrt import WarpedVRT
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.features import rasterize
from rasterio.warp import transform_geom
from shapely.geometry import shape, mapping
from shapely.ops import unary_union

CRS = "EPSG:2169"
BBOX = (5.72, 49.44, 6.54, 50.19)
CANTONS_URL = "https://github.com/wmgeolab/geoBoundaries/raw/main/releaseData/gbOpen/LUX/ADM1/geoBoundaries-LUX-ADM1.geojson"
if not os.path.exists("cantons.geojson"):                      # geoBoundaries, CC BY 4.0
    urllib.request.urlretrieve(CANTONS_URL, "cantons.geojson")
CANTONS = json.load(open("cantons.geojson", encoding="utf-8"))
GEOMS = [transform_geom("EPSG:4326", CRS, f["geometry"]) for f in CANTONS["features"]]
NAMES = [f["properties"]["shapeName"].replace("Canton ", "") for f in CANTONS["features"]]
COUNTRY = unary_union([shape(g) for g in GEOMS])
VALID_SCL = [4, 5, 6, 7]          # vegetation, bare soil, water, unclassified
WORLDCOVER = ["https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N48E003_Map.tif",
              "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N48E006_Map.tif"]
ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", AWS_NO_SIGN_REQUEST="YES", GDAL_HTTP_MAX_RETRY="5", GDAL_HTTP_RETRY_DELAY="2")

def grid(res, margin=1000):
    l, b, r, t = COUNTRY.bounds
    l, b = np.floor((l - margin) / res) * res, np.floor((b - margin) / res) * res
    r, t = np.ceil((r + margin) / res) * res, np.ceil((t + margin) / res) * res
    return dict(transform=from_origin(l, t, res, res), width=int((r - l) / res), height=int((t - b) / res),
                extent=(l, r, b, t), res=res)

def _overview_level(href, target_res):
    """Coarsest internal overview that is still at least as fine as the target grid.
    Sentinel-2 COG overviews on Earth Search are exact block averages (checked), so this
    gives the same values as averaging the full-resolution pixels, with far less download."""
    with rasterio.open(href) as src:
        if src.crs is None or not src.crs.is_projected:      # degrees, not metres: don't guess
            return None
        res, ovr = src.res[0], src.overviews(1)
    lvl = None
    for i, f in enumerate(ovr):
        if res * f <= target_res + 1e-6:
            lvl = i
    return lvl

def read(href, g, resampling, dtype="float32", nodata=0):
    with rasterio.Env(**ENV):
        lvl = _overview_level(href, g["res"])
        kw = {} if lvl is None else {"overview_level": lvl}
        with rasterio.open(href, **kw) as src:
            with WarpedVRT(src, crs=CRS, transform=g["transform"], width=g["width"], height=g["height"],
                           resampling=resampling, src_nodata=nodata, nodata=nodata) as vrt:
                return vrt.read(1).astype(dtype)

def country_mask(g):
    return rasterize([(mapping(COUNTRY), 1)], out_shape=(g["height"], g["width"]), transform=g["transform"]).astype(bool)

def canton_raster(g):
    return rasterize([(geom, i + 1) for i, geom in enumerate(GEOMS)], out_shape=(g["height"], g["width"]),
                     transform=g["transform"], dtype="uint8")

def worldcover(g):
    return np.max([read(u, g, Resampling.mode, "uint8") for u in WORLDCOVER], axis=0)

def offset_for(item):
    p = item.properties
    if p.get("earthsearch:boa_offset_applied") is True:
        return 0.0
    base = float(p.get("s2:processing_baseline", "0") or 0)
    return None if base >= 4.0 else 0.0           # None = unclear -> skip

def group_by_date(items):
    """One item per (date, tile); prefer items whose offset handling is clear."""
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

def ndvi_for_date(items, g):
    """NDVI mosaic of all tiles of one date (NaN where cloudy / no data)."""
    ndvi = np.full((g["height"], g["width"]), np.nan, dtype="float32")
    for it in items:
        scl = read(it.assets["scl"].href, g, Resampling.nearest, "uint8")
        ok = np.isin(scl, VALID_SCL) & np.isnan(ndvi)
        if not ok.any():
            continue
        off = offset_for(it)
        red = read(it.assets["red"].href, g, Resampling.average) - off
        nir = read(it.assets["nir"].href, g, Resampling.average) - off
        ok &= (red > 0) & (nir > 0)
        ndvi[ok] = ((nir - red) / (nir + red))[ok]
    return ndvi

HANSEN = ["https://storage.googleapis.com/earthenginepartners-hansen/GFC-2024-v1.12/Hansen_GFC-2024-v1.12_lossyear_%s.tif" % t
          for t in ("50N_000E", "60N_000E")]

def hansen_lossyear(g):
    """Global Forest Change v1.12 loss year (0 = no loss, 1..24 = 2001..2024), nearest-resampled to the grid."""
    return np.max([read(u, g, Resampling.nearest, "uint8") for u in HANSEN], axis=0)
