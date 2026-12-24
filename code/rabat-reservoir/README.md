# Sidi Mohammed Ben Abdellah reservoir (Rabat's drinking water), water surface 2017–2026 (Sentinel-2)

This project measures the water surface of the Sidi Mohammed Ben Abdellah (SMBA) reservoir on the Oued Bouregreg, upstream of Rabat, from cloud-free Sentinel-2 images. It shows the drought decline and the recovery.

## Results
- 174 cloud-free dates (≥ 98 % of the lake clear) out of 299 downloaded, Jan 2017 – Dec 2026.
- **Highest** water surface: 40.1 km² (2018-04-17). **Lowest**: 13.7 km² (2023-09-23), −66 %.
- **After the drought**, highest: 38.7 km² (2026-03-31).
- Median water surface per year (km²): 2017 33.6, 2018 38.4, 2019 35.2, 2020 30.0, 2021 28.0, 2022 20.4, 2023 15.8, 2024 20.9, 2025 31.3, 2026 34.8.

## Data
- **Sentinel-2 L2A** from Earth Search (AWS, `sentinel-2-l2a`), bounding box 6.80–6.60° W, 33.76–34.00° N, cloud cover < 60 %, 2016–2026.
  - Earth Search has no L2A scenes over this area before January 2017, so the series starts in January 2017.
- To keep the download small, I use the **two clearest dates per month** (299 dates). A reservoir changes slowly, so this is enough.
- Bands: green, NIR, SWIR1 (20 m) and the scene classification layer (SCL).

## Method
1. **Clear pixels:** SCL classes 2, 4, 5, 6 and 7. This removes clouds, cloud shadows and no-data.
2. **Water:** MNDWI = (green − SWIR1) / (green + SWIR1) > 0 **or** NDWI = (green − NIR) / (green + NIR) > 0.
   - The first version used MNDWI only. On late-summer dates with dark-green (algae-rich) water it missed parts of the lake, which gave false dips of 5–7 km².
   - Adding NDWI recovers most of that water.
3. **Lake zone:** pixels that were water on at least 5 % of clear looks, connected to the reservoir. This removes other ponds and the river downstream.
4. **Water surface per date** = water pixels × 400 m².
   - Only dates where at least 98 % of the lake zone is clear are kept.
   - Dates more than 15 % away from the 90-day rolling median are flagged as outliers (thin cloud or haze) and left out.
   - So are single dates that jump more than 8 % away from both neighbours (within 60 days) and straight back, which a reservoir cannot do.
5. **Water occurrence map** = share of clear looks on which each pixel was water.

## Files
| File | What it does |
|---|---|
| `s2lib.py` | Grid, overview-aware COG reading, BOA offset handling, grouping tiles by date |
| `smba_run.py` | STAC search, date selection, cloud mask and water rule per date → `smba_dates2/{date}.npz` (packed bits) |
| `smba_analyse.py` | Occurrence, lake zone, area per date, outlier screen, figures → `smba_water_area.csv`, `smba_summary.json` |
| `smba_water_area.csv` | Date, clear share of the lake zone, water surface (km²) |

Run it (Python 3.11+, about 10 minutes):
```
pip install numpy scipy pandas matplotlib rasterio pyproj pystac-client pillow
python smba_run.py
python smba_analyse.py figs
```

## Limitations
- This is **surface area**, not volume. Turning it into volume needs the reservoir's area–volume curve (bathymetry), which I don't have.
- At 20 m, narrow arms and the shoreline are mixed pixels. The area can be off by a few percent.
- The two-dates-per-month selection can miss short events.
- I did not validate against the official daily fill levels. The broad pattern matches the reported values: almost full in early 2026, and a drawdown over summer 2026.
