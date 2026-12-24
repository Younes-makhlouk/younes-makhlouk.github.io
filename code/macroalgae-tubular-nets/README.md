# Growing Gracilaria gracilis on ropes and in tubular nets (Sidi Rahal, 2023)

Data and chart for the portfolio page. The weights come from my master's thesis (Universite Abdelmalek Essaadi, defended July 2023), tables 5, 6 and 8.

- `growth.csv`: mean wet weight per date (three samples), weight relative to the start, and specific growth rate.
- `fig_growth.py`: draws the chart. Run `python fig_growth.py growth.png` (needs matplotlib).
- `get_site_image.py`: downloads the Sentinel-2 image of the farm. Run `python get_site_image.py site.npz` (needs rasterio, pystac-client).
- `fig_site.py`: draws the site map and the cover picture. Run `python fig_site.py site.npz map.png cover.jpg` (needs matplotlib, pyproj).

Specific growth rate = 100 * ln(W_t / W_0) / t. The thesis tables used ln(W_t - W_0) / t, so their rates are different.
