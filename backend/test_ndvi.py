import ee

ee.Initialize(project="oshadhichain")

point = ee.Geometry.Point([79.1325, 12.9165])

images = (
    ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
    .filterBounds(point)
    .filterDate("2026-01-01", "2026-03-01")
    .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 30))
)

def mask_clouds(image):
    scl = image.select("SCL")
    mask = (
        scl.neq(3)
        .And(scl.neq(8))
        .And(scl.neq(9))
        .And(scl.neq(10))
        .And(scl.neq(11))
    )
    return image.updateMask(mask)

composite = images.map(mask_clouds).median()

ndvi = composite.normalizedDifference(
    ["B8", "B4"]
).rename("NDVI")

result = ndvi.reduceRegion(
    reducer=ee.Reducer.mean(),
    geometry=point.buffer(500),
    scale=10,
    maxPixels=1000000
).getInfo()

print("Sentinel-2 images:", images.size().getInfo())
print("Real satellite NDVI near Vellore:", result.get("NDVI"))
