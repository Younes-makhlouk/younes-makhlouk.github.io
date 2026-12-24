# How green was Luxembourg? Sentinel-2 NDVI, summer 2021 vs summer 2026, and a 2019–2026 time series

This project compares vegetation greenness (NDVI) across all of Luxembourg in summer 2021 and summer 2026. A time series of every usable Sentinel-2 date from 2019 to 2026 puts both summers in context. A check against Global Forest Watch shows what summer NDVI can and cannot see in forests.

## Results
- **Country median NDVI:** 0.80 in summer 2021, 0.64 in summer 2026. NDVI fell by more than 0.1 on 42 % of the country and rose by more than 0.1 on only 3 %.
- **By land cover** (ESA WorldCover 2021, median summer NDVI 2021 → 2026):
  - Forest (1,199 km²): 0.86 → 0.86, no change.
  - Grassland (767 km²): 0.78 → 0.52.
  - Cropland (469 km²): 0.63 → 0.41.
  - Built-up (149 km²): 0.34 → 0.29.
- **Time series 2019–2026:** 2022, the year of the big European drought, had the brownest summer. Grassland summer NDVI was 0.21 below the 2019–2026 average. 2026 is second (−0.09), and 2021 was the greenest summer (+0.10).
- **The drop is not caused by different image dates.** Month by month, grassland NDVI in 2026 is lower than in 2021: June 0.67 vs 0.73, July 0.49 vs 0.74, August 0.36 vs 0.77. August 2026 has the lowest grassland and forest values of the whole series, but it is based on only 2 clear dates, and August 2021 on only 1.
- **Forest check:** Global Forest Watch (Hansen GFC v1.12) marks 1,927 ha of forest loss in Luxembourg in 2022–2024. On those pixels, summer NDVI was 0.82 in 2021 and 0.81 in 2026. Cleared areas grow back with grass, shrubs and young trees, and summer NDVI saturates. So **summer NDVI cannot map forest loss a few years after it happens.** A SWIR index such as NBR, or yearly images, would be needed.

## Data
- **Sentinel-2 L2A** from Element84 Earth Search (AWS), collection `sentinel-2-l2a`, no account needed.
  - Red (B4) and NIR (B8), cloud mask from the Scene Classification Layer (SCL). Only SCL classes 4–7 are kept: vegetation, bare soil, water, unclassified.
  - Scenes with an unclear reflectance offset (processing baseline ≥ 04.00 without the `boa_offset_applied` flag) are skipped.
- **ESA WorldCover 2021** (10 m) for land cover.
- **Hansen Global Forest Change v1.12** (loss year 2001–2024) for the forest check.
- **geoBoundaries** Luxembourg cantons (ADM1, CC BY 4.0).
- All maps are on the Luxembourg national grid **LUREF / EPSG:2169** at 20 m.

## Method
1. **Summer composites:** for June–August 2021 and 2026, compute NDVI = (B8 − B4) / (B8 + B4) for every clear pixel of every date. Each pixel's summer value is the median over all its clear observations.
   - 2021: 10 dates used, median 5 clear observations per pixel.
   - 2026: 21 dates used, median 6.
2. **Change:** NDVI 2026 minus NDVI 2021, then the median per WorldCover class.
3. **Time series:** every Sentinel-2 date from January 2019 to December 2026 with less than 50 % cloud, at 80 m.
   - For each date, the median NDVI of forest, grassland and cropland pixels.
   - A date is kept only if at least 30 % of the country is clear and at least 20 % of the class pixels are valid.
   - The summer anomaly is the June–August median of a year minus the 2019–2026 average.
4. **Forest check:** compare NDVI on Hansen loss pixels (2022–2024) with stable forest, plus a 10 m true-colour and NDVI view of the 3 × 3 km window with the most loss.

**Speed tip used here:** the Sentinel-2 files on Earth Search contain lower-resolution copies (overviews), and they are exact 2×2 block averages (checked). Reading the 20 m or 80 m overview instead of the full 10 m band gives the same values with about 4–60× less download.

## Files
| File | What it does |
|---|---|
| `ndvilib.py` | Grid (EPSG:2169), STAC grouping, reading with overviews, SCL mask, NDVI per date, WorldCover and Hansen layers |
| `composites.py` | Summer median NDVI composites (`python composites.py 2021 2026`) |
| `timeseries.py` | NDVI per land cover for every date 2019–2026 → `ndvi_timeseries_lux.csv` |
| `ndvi_figs.py` | Maps, land-cover chart, time series chart and `ndvi_summary.json` |
| `forest_check_fig.py` | Forest check figure and `forest_check.json` |
| `gee_luxembourg_ndvi_change.js` | The same workflow as a Google Earth Engine script (not yet run in GEE) |

Run it (Python 3.11+, about 30 minutes in total, mostly downloading):
```
pip install numpy pandas matplotlib scipy rasterio shapely pyproj pystac-client pillow
python composites.py 2021 2026
python timeseries.py
python ndvi_figs.py figs
python forest_check_fig.py figs
```

## Limitations
- 2021 was an unusually wet summer and the greenest in the series, so the 2021 → 2026 comparison sets a wet summer against a dry one. Rainfall data (MeteoLux) should be added to confirm the link.
- Cloudy summers give few clear dates: 7–11 per summer in the time series. In August 2026 only 2 dates were clear.
- WorldCover tree cover (1,199 km²) is larger than official forest statistics, because it counts every group of trees, including hedges and parks.
- NDVI saturates in dense vegetation and cannot show forest loss after regrowth (see the forest check).
- No atmospheric correction beyond Sen2Cor, and no BRDF correction.

The scripts and figures were made with AI help (Claude).
