/*
 * CME434 GIS final project: Google Earth Engine part
 * A GIS and ML-Based Land Parcel Valuation System for Decision Support
 * Study area: Gölbaşı District, Ankara, Türkiye
 *
 * Paste this whole file into the Earth Engine Code Editor
 * (https://code.earthengine.google.com), press Run, then start the three
 * tasks in the Tasks tab. Exports go to the Google Drive folder
 * "gis_project":
 *
 *   1. golbasi_study_area.geojson       district boundary (FAO GAUL 2015, level 2)
 *   2. golbasi_sentinel2_rgb_10m.tif    Sentinel-2 true-colour composite for the report
 *   3. golbasi_gee_features_30m.tif     8 feature bands at 30 m, EPSG:32636
 *
 * Copy files 1 and 3 into data/external/ of the repository and run
 *   python -m src.build_features
 * The band order of file 3 must stay as below (src/build_features.py, GEE_BANDS).
 */

// ---------------------------------------------------------------------------
// 1. Study area
// ---------------------------------------------------------------------------
var districts = ee.FeatureCollection('FAO/GAUL/2015/level2')
  .filter(ee.Filter.eq('ADM0_NAME', 'Turkey'))
  .filter(ee.Filter.eq('ADM1_NAME', 'Ankara'));
// Gölbaşı is written "Golbasi" or "Gölbasi" depending on the dataset version.
var golbasi = districts.filter(ee.Filter.or(
  ee.Filter.stringContains('ADM2_NAME', 'olbas'),
  ee.Filter.stringContains('ADM2_NAME', 'ölbaş'),
  ee.Filter.stringContains('ADM2_NAME', 'olbaş')));
print('Gölbaşı features found (must be 1):', golbasi.size());
print('Ankara district names (check here if the count above is 0):',
      districts.aggregate_array('ADM2_NAME'));

var area = golbasi.geometry();
var region = area.buffer(500);   // 500 m margin so edge cells keep their neighbours
print('Study area (km²):', area.area(1).divide(1e6));

var PROJ = 'EPSG:32636';         // WGS 84 / UTM zone 36N, same as the Python code
var SCALE = 30;

// ---------------------------------------------------------------------------
// 2. Sentinel-2 Level-2A median composite, 2025-01-01 to 2026-11-30
// ---------------------------------------------------------------------------
function maskS2(img) {
  var scl = img.select('SCL');
  // Remove cloud shadow (3), clouds (8, 9), cirrus (10), snow (11) and saturated pixels (1).
  var clear = scl.neq(1).and(scl.neq(3)).and(scl.neq(8)).and(scl.neq(9))
                 .and(scl.neq(10)).and(scl.neq(11));
  return img.select(['B2', 'B3', 'B4', 'B8', 'B11'])
            .updateMask(clear)
            .divide(10000)
            .copyProperties(img, ['system:time_start']);
}

var s2col = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
  .filterBounds(region)
  .filterDate('2025-01-01', '2026-12-01')
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 40))
  .map(maskS2);
print('Sentinel-2 scenes used:', s2col.size());

var s2 = s2col.median().clip(region);

var ndvi  = s2.normalizedDifference(['B8', 'B4']).rename('ndvi');
var ndbi  = s2.normalizedDifference(['B11', 'B8']).rename('ndbi');
var mndwi = s2.normalizedDifference(['B3', 'B11']).rename('mndwi');

// ---------------------------------------------------------------------------
// 3. Terrain, night lights, built-up share, surface water
// ---------------------------------------------------------------------------
var dem = ee.Image('USGS/SRTMGL1_003').select('elevation');
var elevation = dem.rename('elevation_m');
var slope = ee.Terrain.slope(dem).rename('slope_deg');

var viirs = ee.ImageCollection('NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG')
  .filterDate('2024-01-01', '2026-12-01')
  .select('avg_rad')
  .median()
  .rename('viirs_radiance');

// ESA WorldCover 2021: class 50 = built-up. Share of built-up 10 m pixels in each 30 m cell.
var builtup = ee.ImageCollection('ESA/WorldCover/v200').first().select('Map').eq(50)
  .reduceResolution({reducer: ee.Reducer.mean(), maxPixels: 64})
  .reproject({crs: PROJ, scale: SCALE})
  .rename('builtup_share');

// JRC Global Surface Water: water present in at least 50 % of observations.
var water = ee.Image('JRC/GSW1_4/GlobalSurfaceWater').select('occurrence').gte(50).unmask(0)
  .reproject({crs: PROJ, scale: SCALE});
var distWater = water.fastDistanceTransform(512, 'pixels', 'squared_euclidean')
  .sqrt().multiply(SCALE)
  .reproject({crs: PROJ, scale: SCALE})
  .rename('dist_water_m');

// ---------------------------------------------------------------------------
// 4. Feature stack (band order is fixed: see GEE_BANDS in src/build_features.py)
// ---------------------------------------------------------------------------
var features = ee.Image.cat([ndvi, ndbi, mndwi, elevation, slope, viirs, builtup, distWater])
  .toFloat()
  .clip(region);
print('Feature bands:', features.bandNames());

// Quick look
Map.centerObject(area, 10);
Map.addLayer(s2, {bands: ['B4', 'B3', 'B2'], min: 0.02, max: 0.30}, 'Sentinel-2 RGB 2025-2026');
Map.addLayer(ndvi, {min: -0.1, max: 0.6, palette: ['#a6611a', '#f5f5f5', '#1a9641']}, 'NDVI', false);
Map.addLayer(viirs, {min: 0, max: 40, palette: ['black', 'yellow', 'white']}, 'VIIRS', false);
Map.addLayer(ee.Image().paint(golbasi, 0, 2), {palette: 'red'}, 'Gölbaşı boundary');

// Summary statistics for the report
print('Mean of each band over the district:', features.reduceRegion({
  reducer: ee.Reducer.mean(), geometry: area, scale: 90, maxPixels: 1e10, bestEffort: true}));

// ---------------------------------------------------------------------------
// 5. Exports (open the Tasks tab and press RUN on each)
// ---------------------------------------------------------------------------
Export.table.toDrive({
  collection: golbasi.select(['ADM0_NAME', 'ADM1_NAME', 'ADM2_NAME']),
  description: 'golbasi_study_area',
  folder: 'gis_project',
  fileNamePrefix: 'golbasi_study_area',
  fileFormat: 'GeoJSON'
});

Export.image.toDrive({
  image: s2.select(['B4', 'B3', 'B2']).visualize({min: 0.02, max: 0.30}),
  description: 'golbasi_sentinel2_rgb_10m',
  folder: 'gis_project',
  fileNamePrefix: 'golbasi_sentinel2_rgb_10m',
  region: region,
  scale: 10,
  crs: PROJ,
  maxPixels: 1e10
});

Export.image.toDrive({
  image: features,
  description: 'golbasi_gee_features_30m',
  folder: 'gis_project',
  fileNamePrefix: 'golbasi_gee_features_30m',
  region: region,
  scale: SCALE,
  crs: PROJ,
  maxPixels: 1e10,
  fileFormat: 'GeoTIFF'
});
