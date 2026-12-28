"""Google Earth Engine lookups. Each function returns a plain dict for the API."""
import json
import os
import threading
from datetime import datetime, timezone
from functools import lru_cache

import ee

import seasons
from scoring import usda_texture

EE_PROJECT = os.getenv("EE_PROJECT", "oshadhichain")

# Complete calendar years used for the multi-year climate average.
CLIMATE_FIRST_YEAR = 2020
CLIMATE_LAST_YEAR = 2025

NDVI_START, NDVI_END = "2026-01-01", "2026-03-01"
NDVI_RADIUS_M = 500

OPENLANDMAP = {
    "ph": "OpenLandMap/SOL/SOL_PH-H2O_USDA-4C1A2A_M/v02",
    "sand": "OpenLandMap/SOL/SOL_SAND-WFRACTION_USDA-3A1A1A_M/v02",
    "clay": "OpenLandMap/SOL/SOL_CLAY-WFRACTION_USDA-3A1A1A_M/v02",
    "carbon": "OpenLandMap/SOL/SOL_ORGANIC-CARBON_USDA-6A1C_M/v02",
}


class LookupFailed(Exception):
    """A lookup that worked but found nothing usable (a normal outcome, not a crash)."""

    def __init__(self, detail, status=404):
        super().__init__(detail)
        self.detail = detail
        self.status = status


_lock = threading.Lock()
_ready = False


def init_earth_engine():
    """Initialise once. Uses a service-account key if given, else default credentials."""
    global _ready
    with _lock:
        if _ready:
            return
        key = os.getenv("EE_SERVICE_ACCOUNT_KEY")
        if key:
            email = json.loads(key)["client_email"]
            ee.Initialize(ee.ServiceAccountCredentials(email, key_data=key), project=EE_PROJECT)
        else:
            ee.Initialize(project=EE_PROJECT)
        ee.data.setDeadline(60_000)
        _ready = True


def _area(point, polygon, radius=None):
    """The drawn plot if there is one, else a circle around the point, else the point."""
    if polygon:
        return ee.Geometry.Polygon([[list(p) for p in polygon]])
    return point.buffer(radius) if radius else point


def _reducer(polygon):
    return ee.Reducer.mean() if polygon else ee.Reducer.first()


@lru_cache(maxsize=256)
def climate(latitude, longitude, sowing_month):
    """Monthly rainfall (CHIRPS) and temperature (ERA5-Land), summarised for the crop season."""
    point = ee.Geometry.Point([longitude, latitude])
    start = ee.Date(f"{CLIMATE_FIRST_YEAR}-01-01")
    months = (CLIMATE_LAST_YEAR - CLIMATE_FIRST_YEAR + 1) * 12

    chirps = ee.ImageCollection("UCSB-CHG/CHIRPS/DAILY").select("precipitation")

    def rain_for_month(index):
        begin = start.advance(ee.Number(index), "month")
        total = chirps.filterDate(begin, begin.advance(1, "month")).sum()
        value = total.reduceRegion(
            reducer=ee.Reducer.mean(), geometry=point.buffer(2783), scale=5566, maxPixels=1_000_000
        ).get("precipitation")
        return ee.Feature(None, {"t": begin.millis(), "rain": value})

    era = (
        ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR")
        .filterDate(start, start.advance(months, "month"))
        .select("temperature_2m")
    )

    def temp_for_image(image):
        value = image.reduceRegion(
            reducer=ee.Reducer.mean(), geometry=point, scale=11132, maxPixels=1_000_000
        ).get("temperature_2m")
        return ee.Feature(None, {"t": image.date().millis(), "temp": value})

    rain_rows = ee.FeatureCollection(ee.List.sequence(0, months - 1).map(rain_for_month)).getInfo()["features"]
    temp_rows = ee.FeatureCollection(era.map(temp_for_image)).getInfo()["features"]

    def by_month(rows, field, convert=lambda v: v):
        out = {}
        for row in rows:
            props = row["properties"]
            if props.get(field) is None:
                continue
            when = datetime.fromtimestamp(props["t"] / 1000, tz=timezone.utc)
            out[(when.year, when.month)] = convert(props[field])
        return out

    rain = by_month(rain_rows, "rain")
    temp = by_month(temp_rows, "temp", lambda kelvin: kelvin - 273.15)
    if not rain:
        raise LookupFailed("CHIRPS rainfall covers 50°S to 50°N, so there is no rainfall data for this location.")
    if not temp:
        raise LookupFailed("No ERA5-Land temperature data for this location.")

    try:
        summary = seasons.summarise(rain, temp, sowing_month, CLIMATE_FIRST_YEAR, CLIMATE_LAST_YEAR)
    except ValueError as exc:
        raise LookupFailed(str(exc))

    return {
        "latitude": latitude,
        "longitude": longitude,
        **summary,
        "seasons_used": len(summary["seasons"]),
        "period": f"{CLIMATE_FIRST_YEAR} to {CLIMATE_LAST_YEAR}",
        "source": "CHIRPS Daily (rainfall) and ERA5-Land Monthly (temperature)",
        "rainfall_resolution_m": 5566,
        "temperature_resolution_m": 11132,
        "status": "Satellite rainfall grid and climate-model temperature, averaged over several seasons",
        "warning": (
            "Rainfall is a roughly 5.6 km grid estimate and temperature is an 11 km climate "
            "model, so both describe the surrounding region, not one plot."
        ),
    }


@lru_cache(maxsize=256)
def soil(latitude, longitude, polygon=None):
    """Modelled soil pH, texture and organic carbon at 10 cm depth (OpenLandMap)."""
    point = ee.Geometry.Point([longitude, latitude])
    stack = (
        ee.Image(OPENLANDMAP["ph"]).select("b10").rename("ph")
        .addBands(ee.Image(OPENLANDMAP["sand"]).select("b10").rename("sand"))
        .addBands(ee.Image(OPENLANDMAP["clay"]).select("b10").rename("clay"))
        .addBands(ee.Image(OPENLANDMAP["carbon"]).select("b10").rename("carbon"))
    )
    stats = stack.reduceRegion(
        reducer=_reducer(polygon), geometry=_area(point, polygon), scale=250, maxPixels=1_000_000
    ).getInfo()

    if any(stats.get(name) is None for name in ("ph", "sand", "clay")):
        raise LookupFailed("No soil estimate for these coordinates. The soil map has no data over water, ice or some built-up areas.")

    sand, clay = float(stats["sand"]), float(stats["clay"])
    carbon = stats.get("carbon")
    return {
        "latitude": latitude,
        "longitude": longitude,
        "soil_ph": round(stats["ph"] / 10, 2),  # stored as pH x 10
        "sand_pct": round(sand, 1),
        "clay_pct": round(clay, 1),
        "silt_pct": round(max(0.0, 100 - sand - clay), 1),
        "texture_class": usda_texture(sand, clay),
        "organic_carbon_g_kg": None if carbon is None else round(carbon * 5, 1),  # stored as g/kg / 5
        "depth_cm": 10,
        "spatial_resolution_m": 250,
        "area": "drawn plot" if polygon else "single point",
        "source": "OpenLandMap soil maps",
        "dataset_period": "1950-2018",
        "status": "Modelled soil estimate",
        "warning": (
            "Soil pH, texture and organic carbon are machine-learning estimates from a global "
            "soil map, not laboratory results. Farm soil can differ."
        ),
    }


@lru_cache(maxsize=256)
def terrain(latitude, longitude, polygon=None):
    """Elevation and slope from SRTM (30 m)."""
    point = ee.Geometry.Point([longitude, latitude])
    srtm = ee.Image("USGS/SRTMGL1_003")
    stack = srtm.select("elevation").rename("elevation").addBands(ee.Terrain.slope(srtm).rename("slope"))
    stats = stack.reduceRegion(
        reducer=_reducer(polygon), geometry=_area(point, polygon), scale=30, maxPixels=1_000_000
    ).getInfo()

    if stats.get("elevation") is None:
        raise LookupFailed("No elevation data here. SRTM covers 60°N to 56°S.")

    return {
        "latitude": latitude,
        "longitude": longitude,
        "elevation_m": round(stats["elevation"]),
        "slope_deg": round(stats.get("slope") or 0.0, 1),
        "spatial_resolution_m": 30,
        "area": "drawn plot" if polygon else "single point",
        "source": "USGS SRTM 30 m",
        "status": "Satellite elevation model",
        "warning": "Slope here is averaged over a 30 m pixel and can hide small ridges and hollows.",
    }


@lru_cache(maxsize=256)
def ndvi(latitude, longitude, polygon=None):
    """Mean Sentinel-2 NDVI over the drawn plot, or within 500 m of the point."""
    point = ee.Geometry.Point([longitude, latitude])
    images = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(point)
        .filterDate(NDVI_START, NDVI_END)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 30))
    )
    count = images.size().getInfo()
    if count == 0:
        raise LookupFailed("No Sentinel-2 images found for this location and date range.")

    def mask_clouds(image):
        scl = image.select("SCL")
        # Drop cloud shadow, cloud, cirrus and snow/ice classes.
        clear = scl.neq(3).And(scl.neq(8)).And(scl.neq(9)).And(scl.neq(10)).And(scl.neq(11))
        return image.updateMask(clear)

    composite = images.map(mask_clouds).median()
    value = (
        composite.normalizedDifference(["B8", "B4"]).rename("NDVI")
        .reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=_area(point, polygon, NDVI_RADIUS_M),
            scale=10,
            maxPixels=1_000_000,
        )
        .get("NDVI")
        .getInfo()
    )
    if value is None:
        raise LookupFailed("No valid NDVI pixels for this area after cloud masking.")

    return {
        "latitude": latitude,
        "longitude": longitude,
        "ndvi": round(value, 4),
        "satellite_images": count,
        "source": "COPERNICUS/S2_SR_HARMONIZED (Sentinel-2 surface reflectance)",
        "period": f"{NDVI_START} to {NDVI_END}",
        "area": "drawn plot" if polygon else f"{NDVI_RADIUS_M} m radius",
        "status": "Satellite-derived vegetation data",
        "warning": "NDVI shows vegetation greenness. It does not establish soil quality or herb suitability.",
    }


@lru_cache(maxsize=256)
def soil_moisture(latitude, longitude, year):
    """Annual mean SMAP surface soil moisture, with a 9 km fallback where the point has no readings."""
    point = ee.Geometry.Point([longitude, latitude])
    start, end = f"{year}-01-01", f"{year + 1}-01-01"
    collection = ee.ImageCollection("NASA/SMAP/SPL3SMP_E/006").filterDate(start, end).filterBounds(point)

    def keep_good(image):
        good = image.select("retrieval_qual_flag_am").eq(0)  # 0 = acceptable retrieval
        return image.select("soil_moisture_am").updateMask(good).copyProperties(image, ["system:time_start"])

    if collection.size().getInfo() == 0:
        raise LookupFailed(f"No SMAP observations found for {year}.")

    combined = collection.map(keep_good).reduce(ee.Reducer.mean().combine(ee.Reducer.count(), sharedInputs=True))

    fraction = observations = None
    used_surroundings = False
    # Dense forest, water and coasts often have no accepted retrievals at the exact
    # point, so fall back to the surrounding 9 km before giving up.
    for geometry, reducer, surroundings in (
        (point, ee.Reducer.first(), False),
        (point.buffer(9000), ee.Reducer.mean(), True),
    ):
        stats = combined.reduceRegion(reducer=reducer, geometry=geometry, scale=9000, maxPixels=1_000_000).getInfo()
        fraction = stats.get("soil_moisture_am_mean")
        observations = stats.get("soil_moisture_am_count")
        if fraction is not None and observations:
            used_surroundings = surroundings
            break

    if fraction is None or not observations:
        raise LookupFailed(
            "NASA SMAP has no usable soil moisture readings for this area, which is common over "
            "dense forest, water and coastlines. Soil moisture does not affect the score, so you "
            "can leave it empty or type a value."
        )

    last_date = ee.Date(collection.aggregate_max("system:time_start")).format("YYYY-MM-dd").getInfo()
    return {
        "latitude": latitude,
        "longitude": longitude,
        "year": year,
        "soil_moisture_pct": round(fraction * 100, 2),
        "observations_used": int(round(observations)),
        "used_surrounding_area": used_surroundings,
        "source": "NASA SMAP L3 radiometer",
        "period": f"{start} to {last_date}",
        "spatial_resolution_m": 9000,
        "quality_filter": "Acceptable retrievals only (flag 0)",
        "status": "Satellite-derived surface soil moisture estimate",
        "warning": (
            ("No readings at the exact point, so this is the average of the surrounding 9 km. " if used_surroundings else "")
            + "SMAP measures surface moisture at about 9 km resolution. It is a regional estimate, "
            "not a measurement of one plot or a laboratory result."
        ),
    }
