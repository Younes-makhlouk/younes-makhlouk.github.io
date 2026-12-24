// Forest loss in the Harz, 2018-2026, with Sentinel-2 in Google Earth Engine
// Written with AI help (Claude), run in Google Earth Engine by Younes Makhlouk.
// TEST = true is the quick test area. The results in this folder come from TEST = false.
//
// Idea: healthy forest has a high NBR. When trees die or are cut, NBR drops.
// Questions: when was the forest lost, and is it growing back?

// ---------- 1. SETTINGS (change these) ----------
var TEST = true;        // true = small test area (quick), false = the whole Harz (slow)
var DROP = 0.20;        // how much NBR must fall to count as forest loss
var BEFORE = 2017;      // summer before the drought and the bark beetle
var LAST_YEAR = 2026;   // last summer to look at

var box = TEST ? [10.46, 51.78, 10.62, 51.86]    // Upper Harz, about 98 km2
               : [10.15, 51.55, 11.25, 51.95];   // whole Harz, about 3,380 km2
var area = ee.Geometry.Rectangle(box);
Map.centerObject(area, TEST ? 13 : 10);

// ---------- 2. SENTINEL-2: one clear image per summer ----------
// Keep only clear pixels. SCL is the class map that comes with every image:
// 4 = plants, 5 = bare soil, 6 = water, 7 = unclassified. Clouds and shadows are removed.
function removeClouds(img) {
  var scl = img.select('SCL');
  return img.updateMask(scl.gte(4).and(scl.lte(7)));
}
function summer(year) {
  return ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
    .filterBounds(area)
    .filterDate(year + '-06-01', year + '-09-16')
    .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 50))
    .select(['B2', 'B3', 'B4', 'B8A', 'B12', 'SCL'])   // only the bands we need; 2017 images have them in another order
    .map(removeClouds)
    .median()
    .clip(area);
}
// NBR = (near infrared - shortwave infrared) / (near infrared + shortwave infrared)
function nbr(year) {
  return summer(year).normalizedDifference(['B8A', 'B12']).rename('NBR');
}

// ---------- 3. FOREST BEFORE: Hansen Global Forest Change ----------
var hansen = ee.Image('UMD/hansen/global_forest_change_2024_v1_12');
var hansenYear = hansen.select('lossyear').unmask(0);        // 0 = no loss, 20 = lost in 2020
var firstLoss = BEFORE - 2000;
var forest = hansen.select('treecover2000').gte(50)          // at least 50 % tree cover
  .and(hansenYear.eq(0).or(hansenYear.gt(firstLoss)));       // and not lost before we start

// ---------- 4. FOREST LOSS AND ITS YEAR ----------
// Loss = NBR is low in one summer AND still low in the next one.
// One dry summer alone can also lower the NBR of healthy forest.
var nbrBefore = nbr(BEFORE);
function isLow(year) {
  return nbrBefore.subtract(nbr(year)).gte(DROP).unmask(0);
}
var lossYears = [];                                          // 2018 ... 2025
for (var y = BEFORE + 1; y < LAST_YEAR; y++) { lossYears.push(y); }

var yearOfLoss = ee.Image(0);
lossYears.slice().reverse().forEach(function (year) {        // last year first, so the earliest year wins
  yearOfLoss = yearOfLoss.where(isLow(year).and(isLow(year + 1)), year);
});
var loss = forest.and(yearOfLoss.gt(0));
// Remove small patches under 0.5 ha (13 pixels of 20 x 20 m)
loss = loss.updateMask(loss.selfMask().connectedPixelCount(13, true).gte(13)).unmask(0).clip(area);
yearOfLoss = yearOfLoss.updateMask(loss).rename('year');

// ---------- 5. STILL LOW OR GROWING BACK? ----------
var stillLow = loss.and(isLow(LAST_YEAR));
var growingBack = loss.and(isLow(LAST_YEAR).not());

// ---------- 6. MAP ----------
var rgb = {bands: ['B4', 'B3', 'B2'], min: 200, max: 1800};
Map.addLayer(summer(BEFORE), rgb, 'Summer ' + BEFORE);
Map.addLayer(summer(LAST_YEAR), rgb, 'Summer ' + LAST_YEAR);
Map.addLayer(forest.selfMask().clip(area), {palette: ['#9cc5a1']}, 'Forest ' + BEFORE, false);
Map.addLayer(yearOfLoss, {min: BEFORE + 1, max: LAST_YEAR - 1,
  palette: ['#7f0000', '#d7301f', '#fc8d59', '#fdd49e']}, 'Year of loss (dark = early)');
Map.addLayer(growingBack.selfMask(), {palette: ['#fdb863']}, 'Lost, growing back (orange)', false);
Map.addLayer(stillLow.selfMask(), {palette: ['#d7191c']}, 'Lost, NBR still low (red)', false);

// ---------- 7. NUMBERS (hectares) ----------
// Check: how much of my loss is also loss in Hansen? (one pixel of tolerance)
var hansenLoss = forest.and(hansenYear.gt(firstLoss));
var alsoInHansen = loss.and(hansenLoss.focalMax(1, 'square'));

var layers = [
  forest.rename('1_forest_before'),
  loss.rename('2_forest_lost'),
  stillLow.rename('3_still_low'),
  growingBack.rename('4_growing_back'),
  hansenLoss.rename('5_hansen_loss'),
  alsoInHansen.rename('6_my_loss_also_in_hansen')
].concat(lossYears.map(function (year) {
  return yearOfLoss.eq(year).rename('lost_' + year);
}));
var hectares = ee.Image.cat(layers).unmask(0)
  .multiply(ee.Image.pixelArea()).divide(10000)
  .reduceRegion({reducer: ee.Reducer.sum(), geometry: area, scale: 20,
                 crs: 'EPSG:25832', maxPixels: 1e10, tileScale: 4});
print('Hectares', hectares);

// ---------- 8. CHARTS ----------
var perYear = ee.FeatureCollection(lossYears.map(function (year) {
  return ee.Feature(null, {year: String(year), hectares: hectares.get('lost_' + year)});
}));
print(ui.Chart.feature.byFeature(perYear, 'year', ['hectares']).setChartType('ColumnChart')
  .setOptions({title: 'Forest lost per year (ha)', legend: {position: 'none'}, colors: ['#d7301f']}));

var allYears = [BEFORE].concat(lossYears, [LAST_YEAR]);
var nbrPerYear = ee.ImageCollection(allYears.map(function (year) {
  var img = nbr(year);
  return img.updateMask(loss).rename('Lost forest')
    .addBands(img.updateMask(forest.and(loss.not())).rename('Other forest'))
    .set('year', year);
}));
print(ui.Chart.image.series({
  imageCollection: nbrPerYear, region: area, reducer: ee.Reducer.median(),
  scale: TEST ? 40 : 200, xProperty: 'year'
}).setOptions({
  title: 'Median summer NBR', hAxis: {title: 'Year', format: '####'}, vAxis: {title: 'NBR'},
  colors: ['#d7191c', '#1b7837'], lineWidth: 2, pointSize: 4
}));

// ---------- 9. EXPORT (start them in the Tasks tab) ----------
var name = TEST ? 'harz_test' : 'harz';
Export.image.toDrive({        // for QGIS or ArcGIS: the year of loss, 0 = no loss
  image: yearOfLoss.unmask(0).toInt16(), description: name + '_year_of_loss',
  region: area, scale: 20, crs: 'EPSG:25832', maxPixels: 1e10
});
Export.image.toDrive({        // 1 = NBR still low, 2 = growing back, 0 = no loss
  image: stillLow.add(growingBack.multiply(2)).toByte(), description: name + '_recovery',
  region: area, scale: 20, crs: 'EPSG:25832', maxPixels: 1e10
});
Export.table.toDrive({
  collection: ee.FeatureCollection([ee.Feature(null, hectares)]),
  description: name + '_hectares', fileFormat: 'CSV'
});
