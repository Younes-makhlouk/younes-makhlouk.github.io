# Christmas 2023 flood on the Aller and Weser (Verden, Lower Saxony), mapped from Sentinel-1 radar

This project maps the flood extent on **27 December 2023** using Sentinel-1 radar change detection. It also measures which land cover was under water.

## Result
- **≈ 60 km²** flooded (59.9 km²), which is 5.7 % of the 1,060 km² study area.
- **Grassland:** 40.0 km² (67 %).
- **Cropland:** 19.7 km² (33 %).
- **Other** (trees, wetland): 0.2 km².

## Data
- **Sentinel-1 RTC** (radiometrically terrain-corrected gamma0, VV), from Microsoft Planetary Computer, collection `sentinel-1-rtc`.
  - All images come from relative orbit 139 (descending), so the viewing geometry is the same.
  - Reference: median of 8 passes from August–October 2023.
  - Flood image: 27 Dec 2023.
- **ESA WorldCover 2021** (10 m): normal water (class 80) and land cover.
- **Copernicus DEM GLO-30:** slope mask.
- **Sentinel-2 L2A**, 6 Sep 2023: map background only.

## Method
1. Read every image on one 20 m grid (UTM 32N), convert to dB, and apply a 3×3 median filter against speckle.
2. **Threshold:** the lowest point of the histogram between the water peak (≈ −20 dB) and the land peak (≈ −9 dB). Result: −15.6 dB.
3. A pixel counts as **flooded** when all of these hold:
   - VV is below the threshold.
   - VV is at least 3 dB lower than the reference.
   - It is not normal water (WorldCover water, or already dark in the reference).
   - The slope is below 5°.
4. Remove flood patches smaller than 1 ha (25 pixels).
5. Cross the flood mask with WorldCover classes to get the flooded area per land-cover type.

## Files
| File | What it does |
|---|---|
| `floodlib.py` | Grid, STAC search, reading and mosaicking Sentinel-1 passes |
| `flood_run.py` | Reference, flood image, threshold, masks, flooded area and land-cover table. Writes `flood_arrays.npz` and `flood_summary.json` |
| `get_s2_background.py` | Cloud-free Sentinel-2 background for the map |
| `flood_figs.py` | Flood map, radar before/during, land-cover chart, threshold histogram |
| `flood_summary.json` | The numbers above |

Run it (Python 3.11+):
```
pip install pystac-client planetary-computer rasterio numpy scipy matplotlib pyproj
python flood_run.py
python get_s2_background.py
python flood_figs.py figures
```

## Limitations
- Flooding in built-up areas and under forest is not detected. Buildings give strong radar returns (double bounce), and tree crowns hide the water.
- The map is a single snapshot (27 Dec). The water kept spreading afterwards.
- The 8 Jan 2024 image was not used because the whole scene, land included, became darker, probably from frost or snow.
- Two of the four orbits over the area showed much less water, probably because of wind-roughened water or a steeper viewing angle. This is why only one orbit is used.
- No validation yet. Next step: compare with official flood zones (Überschwemmungsgebiete) and with Copernicus EMS maps, where available.

The scripts and figures were made with AI help (Claude).
