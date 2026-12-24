# Forest loss and recovery in Harz National Park, 2018–2025 (Sentinel-2, Google Earth Engine)

When was the forest lost, and is it turning green again? The script maps the whole Harz. The project page shows the national park.

## Results

| | National park | Whole Harz |
|---|---|---|
| Forest in 2017 | 199 km² | 1,671 km² |
| Lost 2018–2025 | 104 km² (52 %) | 554 km² (33 %) |
| Green again in summer 2026 | 44 km² (42 % of the loss) | 328 km² (59 % of the loss) |
| NBR still low in summer 2026 | 60 km² (58 % of the loss) | 226 km² (41 % of the loss) |
| Also loss in Hansen Global Forest Change | more than 99 % of the loss | 99 % of the loss |

Loss per year, national park (km²): 2018 7.6 · 2019 14.4 · 2020 45.5 · 2021 28.0 · 2022 6.0 · 2023 2.1 · 2024 0.1 · 2025 less than 0.1

Loss per year, whole Harz (ha): 2018 3,893 · 2019 6,800 · 2020 17,825 · 2021 16,681 · 2022 7,773 · 2023 2,080 · 2024 253 · 2025 96

Map area: 10.15–11.25° E, 51.55–51.95° N, about 3,380 km². The far eastern end of the Harz is not included.

## Method

1. One image per summer (1 June to 15 September, 2017 to 2026): the median of all clear Sentinel-2 pixels.
2. NBR = (B8A − B12) / (B8A + B12).
3. Forest in 2017: Hansen tree cover of at least 50 % in 2000 and no loss before 2018.
4. Lost: NBR at least 0.20 lower than in 2017 for two summers in a row. Patches under 0.5 ha are removed.
5. Still low or green again: the same limit in summer 2026.
6. National park: the results clipped to the park border. The recovery map on the project page was also smoothed with a majority filter in ArcGIS Pro. The numbers come from the data before smoothing.

## Files

| File | What it is |
|---|---|
| `harz_forest_loss_gee.js` | The script. Paste it into the [Code Editor](https://code.earthengine.google.com) and set `TEST = false` for the whole area |
| `harz_year_of_loss.tif` | Year of loss, 0 = no loss (20 m, EPSG:25832) |
| `harz_recovery.tif` | 1 = NBR still low in 2026, 2 = green again, 0 = no loss |
| `harz_hectares.csv` | The numbers for the whole Harz |

## Limits

- The map shows loss, not its cause. Storm damage and normal felling are included.
- Green again can mean grass or shrubs, not only young trees.
- Loss that first shows in 2026 is missed, because the rule needs a second summer.
- No field check.

The script and the year map were made with AI help. The recovery map was made in ArcGIS Pro.

Contains modified Copernicus Sentinel data 2017–2026. Forest area: Hansen et al. 2013, Global Forest Change v1.12, CC BY 4.0. Park border: © Bundesamt für Naturschutz (BfN) 2026, data edited.
