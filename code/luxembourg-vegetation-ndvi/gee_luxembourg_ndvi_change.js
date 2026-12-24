// Vegetation change in Luxembourg, summer 2021 vs summer 2026 (Sentinel-2 NDVI)
// Google Earth Engine Code Editor script, made with AI help (Claude). Not run in Earth Engine yet.
// Same method as the Python version:
//   1. median NDVI of all clear pixels June-August, for 2021 and 2026
//   2. change map 2026 - 2021 and median NDVI per land cover (ESA WorldCover 2021)
//   3. monthly NDVI time series 2019-2026 for forest, grassland and cropland
//   4. forest check: NDVI on pixels that Hansen Global Forest Change marks as lost in 2022-2024
// NOTE: written to mirror the Python workflow; run it once in your own GEE account and compare.

var YEAR_BEFORE = 2021;
var YEAR_AFTER = 2026;

// ---- Area of interest: Luxembourg and its cantons (FAO GAUL)
var lux = ee.FeatureCollection('FAO/GAUL/2015/level0').filter(ee.Filter.eq('ADM0_NAME', 'Luxembourg'));
var cantons = ee.FeatureCollection('FAO/GAUL/2015/level2').filter(ee.Filter.eq('ADM0_NAME', 'Luxembourg'));
var aoi = lux.geometry();
Map.centerObject(aoi, 10);

// ---- Cloud mask with the Scene Classification Layer (keep vegetation, bare soil, water, unclassified)
function maskScl(img) {
  var scl = img.select('SCL');
  return img.updateMask(scl.eq(4).or(scl.eq(5)).or(scl.eq(6)).or(scl.eq(7)));
}
function addNdvi(img) {
  return img.addBands(img.normalizedDifference(['B8', 'B4']).rename('NDVI'));
}
var s2 = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
  .filterBounds(aoi)
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 50))
  .map(maskScl).map(addNdvi).select('NDVI');

function summerNdvi(year) {
  return s2.filterDate(year + '-06-01', year + '-09-01').median().clip(aoi).rename('NDVI_' + year);
}
var ndvi0 = summerNdvi(YEAR_BEFORE);
var ndvi1 = summerNdvi(YEAR_AFTER);
var dNdvi = ndvi1.subtract(ndvi0).rename('dNDVI');

// ---- Map layers
var ndviVis = {min: 0.1, max: 0.95, palette: ['#a50026', '#f46d43', '#fee08b', '#d9ef8b', '#66bd63', '#006837']};
Map.addLayer(ndvi0, ndviVis, 'NDVI summer ' + YEAR_BEFORE, false);
Map.addLayer(ndvi1, ndviVis, 'NDVI summer ' + YEAR_AFTER, false);
Map.addLayer(dNdvi, {min: -0.4, max: 0.4, palette: ['#8c510a', '#d8b365', '#f5f5f5', '#5ab4ac', '#01665e']}, 'NDVI change');
Map.addLayer(ee.Image().paint(cantons, 0, 1), {palette: ['#333333']}, 'Cantons');

// ---- Median NDVI per land cover class, both years
var worldcover = ee.ImageCollection('ESA/WorldCover/v200').first();
var classes = {Forest: 10, Grassland: 30, Cropland: 40, 'Built-up': 50};
Object.keys(classes).forEach(function (name) {
  var stats = ndvi0.addBands(ndvi1).addBands(dNdvi)
    .updateMask(worldcover.eq(classes[name]))
    .reduceRegion({reducer: ee.Reducer.median(), geometry: aoi, scale: 20, maxPixels: 1e10, tileScale: 4});
  print('Median NDVI, ' + name, stats);
});

// ---- Monthly NDVI time series 2019-2026 by land cover
var months = ee.List.sequence(0, 8 * 12 - 1);
var monthly = ee.ImageCollection(months.map(function (m) {
  var start = ee.Date('2019-01-01').advance(m, 'month');
  var img = s2.filterDate(start, start.advance(1, 'month')).median();
  var bands = ['Forest', 'Grassland', 'Cropland'].map(function (k) {
    return img.updateMask(worldcover.eq(classes[k])).rename(k);
  });
  return ee.Image.cat(bands).set('system:time_start', start.millis());
}));
print(ui.Chart.image.series({imageCollection: monthly, region: aoi, reducer: ee.Reducer.median(), scale: 100})
  .setOptions({title: 'Monthly median NDVI by land cover, Luxembourg 2019-2026', vAxis: {title: 'NDVI'}}));

// ---- Forest check against Hansen Global Forest Change (loss year 22-24 = 2022-2024)
var gfc = ee.Image('UMD/hansen/global_forest_change_2024_v1_12');
var loss2224 = gfc.select('lossyear').gte(22).and(gfc.select('lossyear').lte(24));
var stableForest = worldcover.eq(10).and(gfc.select('lossyear').eq(0));
var both = ndvi0.addBands(ndvi1);
print('NDVI on Hansen loss 2022-2024 pixels (2021, 2026)', both.updateMask(loss2224)
  .reduceRegion({reducer: ee.Reducer.median(), geometry: aoi, scale: 20, maxPixels: 1e10, tileScale: 4}));
print('NDVI on stable forest (2021, 2026)', both.updateMask(stableForest)
  .reduceRegion({reducer: ee.Reducer.median(), geometry: aoi, scale: 20, maxPixels: 1e10, tileScale: 4}));
Map.addLayer(loss2224.selfMask(), {palette: ['#00e5ff']}, 'Hansen forest loss 2022-2024', false);

// ---- Exports (run them from the Tasks tab)
Export.image.toDrive({image: dNdvi.toFloat(), description: 'lux_dNDVI_' + YEAR_BEFORE + '_' + YEAR_AFTER,
  region: aoi, scale: 20, crs: 'EPSG:2169', maxPixels: 1e10});
Export.image.toDrive({image: ndvi0.addBands(ndvi1).toFloat(), description: 'lux_NDVI_summer_' + YEAR_BEFORE + '_' + YEAR_AFTER,
  region: aoi, scale: 20, crs: 'EPSG:2169', maxPixels: 1e10});
