"""Sentinel-1 flood mapping (change detection) – Aller/Weser around Verden, Christmas 2023."""
# Made with AI help (Claude).
import numpy as np, rasterio, planetary_computer as pc
from collections import defaultdict
from pystac_client import Client
from rasterio.vrt import WarpedVRT
from rasterio.enums import Resampling
from rasterio.warp import transform_bounds
from rasterio.transform import from_origin

BBOX = (9.05, 52.72, 9.55, 53.00)
CRS = "EPSG:32632"

def grid(res):
    l, b, r, t = transform_bounds("EPSG:4326", CRS, *BBOX)
    l, b, r, t = (np.floor(l / res) * res, np.floor(b / res) * res, np.ceil(r / res) * res, np.ceil(t / res) * res)
    return dict(transform=from_origin(l, t, res, res), width=int((r - l) / res), height=int((t - b) / res),
                extent=(l, r, b, t), res=res)

ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="5", GDAL_HTTP_RETRY_DELAY="2")

def read(href, g, resampling=Resampling.average, nodata=None):
    with rasterio.Env(**ENV):
        with rasterio.open(href) as src:
            nd = src.nodata if nodata is None else nodata
            with WarpedVRT(src, crs=CRS, transform=g["transform"], width=g["width"], height=g["height"],
                           resampling=resampling, src_nodata=nd, nodata=np.nan, dtype="float32") as vrt:
                return vrt.read(1)

def catalog():
    return Client.open("https://planetarycomputer.microsoft.com/api/stac/v1", modifier=pc.sign_inplace)

def acquisitions(cat, dt):
    """Group S1 RTC items into acquisitions (same date + relative orbit = one pass, maybe 2 frames)."""
    groups = defaultdict(list)
    for it in cat.search(collections=["sentinel-1-rtc"], bbox=BBOX, datetime=dt).items():
        key = (it.datetime.date().isoformat(), it.properties["sat:relative_orbit"])
        groups[key].append(it)
    return dict(sorted(groups.items()))

def read_pass(items, g, pol="vv"):
    """Mosaic of the frames of one pass, in dB."""
    stack = [read(it.assets[pol].href, g) for it in items]
    lin = np.nanmean(np.where(np.array(stack) > 0, np.array(stack), np.nan), axis=0)
    return 10 * np.log10(lin)
