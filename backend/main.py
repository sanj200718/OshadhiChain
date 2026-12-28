"""OshadhiChain soil suitability API. Also serves the built frontend in production."""
import json
import logging
import os
import threading
import time
from collections import defaultdict, deque
from functools import lru_cache
from pathlib import Path

import ee
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

log = logging.getLogger("oshadhichain")

EE_PROJECT = os.getenv("EE_PROJECT", "oshadhichain")
# Comma-separated. Only needed if the frontend is hosted on a different origin.
ALLOWED_ORIGINS = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "").split(",") if o.strip()]
# Earth Engine lookups allowed per minute (protects your quota).
RATE_LIMIT_PER_IP = int(os.getenv("RATE_LIMIT_PER_IP", "30"))
RATE_LIMIT_TOTAL = int(os.getenv("RATE_LIMIT_TOTAL", "120"))
STATIC_DIR = Path(os.getenv("STATIC_DIR", Path(__file__).parent / "static"))

app = FastAPI(title="OshadhiChain Soil Suitability API")
api = APIRouter(prefix="/api")

if ALLOWED_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=ALLOWED_ORIGINS,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

_ee_lock = threading.Lock()
_ee_ready = False


def init_earth_engine():
    """Initialise once. Uses a service-account key if given, else default credentials."""
    global _ee_ready
    with _ee_lock:
        if _ee_ready:
            return
        key = os.getenv("EE_SERVICE_ACCOUNT_KEY")
        if key:
            email = json.loads(key)["client_email"]
            credentials = ee.ServiceAccountCredentials(email, key_data=key)
            ee.Initialize(credentials, project=EE_PROJECT)
        else:
            ee.Initialize(project=EE_PROJECT)
        ee.data.setDeadline(60_000)
        _ee_ready = True


_hits = defaultdict(deque)
_hits_lock = threading.Lock()


def rate_limit(request: Request):
    """In-memory sliding window; counts are per server instance."""
    now = time.monotonic()
    client = request.client.host if request.client else "unknown"
    with _hits_lock:
        for key in list(_hits):
            while _hits[key] and now - _hits[key][0] > 60:
                _hits[key].popleft()
            if not _hits[key]:
                del _hits[key]
        if (len(_hits.get(("ip", client), ())) >= RATE_LIMIT_PER_IP
                or len(_hits.get("all", ())) >= RATE_LIMIT_TOTAL):
            raise HTTPException(429, "Too many data requests. Please wait a minute and try again.")
        _hits[("ip", client)].append(now)
        _hits["all"].append(now)


def lookup_failed(label):
    """Log the real error on the server; do not expose it to visitors."""
    log.exception("%s lookup failed", label)
    return HTTPException(502, f"{label} lookup failed. Please try again later.")


class LandInput(BaseModel):
    location: str = Field(min_length=1, max_length=200)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    soil_ph: float = Field(ge=0, le=14)
    annual_rainfall_mm: float = Field(ge=0, le=10000)
    avg_temp_c: float = Field(ge=-20, le=60)
    soil_moisture_pct: float | None = Field(default=None, ge=0, le=100)
    ndvi: float | None = Field(default=None, ge=-1, le=1)


def clamp_score(score):
    """Keep a score within the 0–100 range."""
    return round(max(0.0, min(100.0, score)), 1)


def soil_ph_score(value):
    """
    Preliminary Ashwagandha pH score.
    TNAU describes pH 7.5–8.0 as preferred.
    Scores taper outside this band; this is a prototype rule,
    not a field-validated response curve.
    """
    if 7.5 <= value <= 8.0:
        return 100.0
    if 6.5 <= value < 7.5:
        return clamp_score(60 + (value - 6.5) * 40)
    if 8.0 < value <= 8.5:
        return clamp_score(100 - (value - 8.0) * 80)
    if value < 6.5:
        return clamp_score(60 - (6.5 - value) * 30)
    return clamp_score(60 - (value - 8.5) * 30)


def rainfall_score(value):
    """
    Preliminary annual rainfall score.
    500–750 mm is used as a preferred rainfed reference band.
    Excess rainfall reduces the score gradually rather than
    automatically assigning zero. Seasonal distribution and
    drainage are not represented by annual rainfall alone.
    """
    if 500 <= value <= 750:
        return 100.0
    if value < 500:
        return clamp_score((value / 500) * 100)
    if value <= 1500:
        return clamp_score(100 - ((value - 750) / 750) * 60)
    return clamp_score(40 - ((value - 1500) / 1000) * 40)


def temperature_score(value):
    """
    Preliminary temperature score.
    20–35°C is the preferred reference band. A gradual taper
    is used outside it, with a wider tolerance band.
    """
    if 20 <= value <= 35:
        return 100.0
    if 10 <= value < 20:
        return clamp_score(50 + (value - 10) * 5)
    if 35 < value <= 38:
        return clamp_score(100 - (value - 35) * 5)
    if value < 10:
        return clamp_score(max(0, 50 - (10 - value) * 5))
    return clamp_score(max(0, 85 - (value - 38) * 15))


def moisture_context_score(value):
    """
    Exploratory display indicator only.
    This broad band is NOT an established Ashwagandha
    root-zone moisture requirement and is excluded from
    the overall suitability score.
    """
    if 10 <= value <= 35:
        return 100.0
    if value < 10:
        return clamp_score(value * 10)
    return clamp_score(100 - (value - 35) * 3)


def ndvi_context_score(value):
    """
    Exploratory vegetation-greenness indicator only.
    NDVI is not a crop-specific soil suitability threshold
    and is excluded from the overall suitability score.
    """
    if 0.2 <= value <= 0.7:
        return 100.0
    if value < 0.2:
        return clamp_score(max(0, (value + 1) / 1.2 * 100))
    return clamp_score(max(0, 100 - (value - 0.7) * 200))


@api.post("/analyze")
def analyze(land: LandInput):
    """
    Preliminary, research-informed Ashwagandha screening prototype.

    The overall score uses pH, annual rainfall and mean temperature.
    NDVI and SMAP surface moisture are shown as contextual indicators
    only and do not affect the overall score. The model is not field
    validated and does not replace soil testing or agronomic advice.
    """

    scores = {
        "soil_ph": soil_ph_score(land.soil_ph),
        "rainfall": rainfall_score(land.annual_rainfall_mm),
        "temperature": temperature_score(land.avg_temp_c),
        "soil_moisture": (
            None if land.soil_moisture_pct is None
            else moisture_context_score(land.soil_moisture_pct)
        ),
        "vegetation_index": (
            None if land.ndvi is None else ndvi_context_score(land.ndvi)
        ),
    }

    # Weighted core score: weights reflect the prototype's chosen
    # emphasis, not statistically validated crop-response coefficients.
    weights = {
        "soil_ph": 0.35,
        "rainfall": 0.40,
        "temperature": 0.25,
    }

    overall = round(
        sum(scores[key] * weight for key, weight in weights.items()), 1
    )

    if overall >= 80:
        category = "High"
    elif overall >= 60:
        category = "Moderate"
    else:
        category = "Low"

    explanations = {
        "soil_ph": (
            "Preferred reference band: pH 7.5–8.0. If this value came from "
            "the soil map, it is a modelled estimate at 10 cm depth, not "
            "a current lab test."
        ),
        "rainfall": (
            "Reference band: approximately 500–750 mm annual rainfall "
            "for rainfed cultivation. A high annual total may indicate "
            "greater water-management risk, but seasonal distribution "
            "and field drainage must also be checked."
        ),
        "temperature": (
            "Preferred reference band: approximately 20–35°C. The input "
            "is an annual mean, so it does not show seasonal extremes."
        ),
        "soil_moisture": (
            "Contextual indicator only. SMAP measures regional surface "
            "volumetric moisture at coarse resolution; this is not a "
            "validated Ashwagandha root-zone moisture score."
        ),
        "vegetation_index": (
            "Contextual indicator only. NDVI describes vegetation "
            "greenness in the sampled area and does not independently "
            "measure soil quality or Ashwagandha suitability."
        ),
    }

    return {
        "location": land.location,
        "coordinates": {
            "latitude": land.latitude,
            "longitude": land.longitude,
        },
        "herb": "Ashwagandha",
        "prototype_score": overall,
        "category": category,
        "parameter_scores": scores,
        "parameter_explanations": explanations,
        "scoring_method": {
            "core_parameters": ["soil_ph", "rainfall", "temperature"],
            "context_only_parameters": ["soil_moisture", "vegetation_index"],
            "weights": weights,
            "reference_basis": (
                "Published cultivation guidance, including Tamil Nadu "
                "Agricultural University references. Piecewise scoring "
                "curves and weights are prototype design choices."
            ),
        },
        "data_status": (
            "Uses supplied environmental inputs; some inputs may be "
            "satellite or gridded estimates."
        ),
        "warning": (
            "Preliminary research-informed screening prototype only; "
            "not a scientifically validated or field-calibrated crop "
            "suitability prediction. Annual rainfall does not represent "
            "rainfall timing, and coarse satellite/reanalysis estimates "
            "may differ from farm-plot conditions. Confirm soil pH, "
            "texture and drainage with field or laboratory assessment."
        ),
    }

@api.get("/satellite-ndvi", dependencies=[Depends(rate_limit)])
@lru_cache(maxsize=512)
def satellite_ndvi(
    latitude: float = Query(
        12.9165, ge=-90, le=90
    ),
    longitude: float = Query(
        79.1325, ge=-180, le=180
    ),
):
    """
    Calculate mean Sentinel-2 NDVI within 500 metres
    of the requested coordinates using Google Earth Engine.
    """

    try:
        init_earth_engine()

        point = ee.Geometry.Point([longitude, latitude])

        start_date = "2026-01-01"
        end_date = "2026-03-01"

        images = (
            ee.ImageCollection(
                "COPERNICUS/S2_SR_HARMONIZED"
            )
            .filterBounds(point)
            .filterDate(start_date, end_date)
            .filter(
                ee.Filter.lt(
                    "CLOUDY_PIXEL_PERCENTAGE", 30
                )
            )
        )

        image_count = images.size().getInfo()

        if image_count == 0:
            raise HTTPException(
                status_code=404,
                detail=(
                    "No Sentinel-2 images found for this "
                    "location and date range."
                ),
            )

        def mask_clouds(image):
            scl = image.select("SCL")

            # Exclude cloud shadow, cloud, cirrus, and snow/ice
            # classes from the Sentinel-2 scene classification.
            mask = (
                scl.neq(3)
                .And(scl.neq(8))
                .And(scl.neq(9))
                .And(scl.neq(10))
                .And(scl.neq(11))
            )

            return image.updateMask(mask)

        composite = images.map(mask_clouds).median()

        ndvi_image = composite.normalizedDifference(
            ["B8", "B4"]
        ).rename("NDVI")

        result = ndvi_image.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=point.buffer(500),
            scale=10,
            maxPixels=1000000,
        ).getInfo()

        ndvi = result.get("NDVI")

        if ndvi is None:
            raise HTTPException(
                status_code=404,
                detail=(
                    "No valid NDVI pixels available for this area "
                    "after cloud masking."
                ),
            )

        return {
            "latitude": latitude,
            "longitude": longitude,
            "ndvi": round(ndvi, 4),
            "satellite_images": image_count,
            "source": (
                "COPERNICUS/S2_SR_HARMONIZED "
                "(Sentinel-2 Surface Reflectance)"
            ),
            "period": f"{start_date} to {end_date}",
            "area_radius_m": 500,
            "status": "Real satellite-derived data",
            "warning": (
                "NDVI indicates vegetation greenness; it does not "
                "independently establish soil quality or medicinal "
                "herb suitability."
            ),
        }

    except HTTPException:
        raise

    except Exception:
        raise lookup_failed("NDVI")


@api.get("/satellite-rainfall", dependencies=[Depends(rate_limit)])
@lru_cache(maxsize=512)
def satellite_rainfall(
    latitude: float = Query(12.9165, ge=-90, le=90),
    longitude: float = Query(79.1325, ge=-180, le=180),
    year: int = Query(2025, ge=1981, le=2025),
):
    """
    Calculate annual rainfall using CHIRPS Daily data
    through Google Earth Engine.
    """

    try:
        init_earth_engine()

        point = ee.Geometry.Point([longitude, latitude])

        start_date = f"{year}-01-01"
        end_date = f"{year + 1}-01-01"

        rainfall_collection = (
            ee.ImageCollection("UCSB-CHG/CHIRPS/DAILY")
            .filterBounds(point)
            .filterDate(start_date, end_date)
            .select("precipitation")
        )

        image_count = rainfall_collection.size().getInfo()

        if image_count == 0:
            raise HTTPException(
                status_code=404,
                detail=f"No CHIRPS rainfall data found for {year}."
            )

        # Sum daily rainfall values to calculate annual rainfall.
        annual_rainfall_image = rainfall_collection.sum()

        # CHIRPS has an approximate 5.6 km pixel size.
        # Sample the gridded data around the selected coordinates.
        result = annual_rainfall_image.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=point.buffer(2783),
            scale=5566,
            maxPixels=1000000,
            bestEffort=True,
        ).getInfo()

        rainfall = result.get("precipitation")

        if rainfall is None:
            raise HTTPException(
                status_code=404,
                detail="No valid rainfall value found for this location."
            )

        return {
            "latitude": latitude,
            "longitude": longitude,
            "year": year,
            "annual_rainfall_mm": round(rainfall, 2),
            "unit": "mm/year",
            "daily_images_used": image_count,
            "source": "CHIRPS Daily (UCSB-CHG)",
            "period": f"{start_date} to {year}-12-31",
            "spatial_resolution_m": 5566,
            "status": "Real satellite-derived rainfall estimate",
            "warning": (
                "CHIRPS rainfall is a gridded estimate with approximately "
                "5.6 km spatial resolution. It is not a direct measurement "
                "of rainfall at an individual farm plot."
            ),
        }

    except HTTPException:
        raise

    except Exception:
        raise lookup_failed("Rainfall")

    
@api.get("/satellite-temperature", dependencies=[Depends(rate_limit)])
@lru_cache(maxsize=512)
def satellite_temperature(
    latitude: float = Query(12.9165, ge=-90, le=90),
    longitude: float = Query(79.1325, ge=-180, le=180),
    year: int = Query(2025, ge=1950, le=2025),
):
    """
    Calculate annual mean 2m air temperature using
    ERA5-Land Monthly Aggregated data.
    """

    try:
        init_earth_engine()

        point = ee.Geometry.Point([longitude, latitude])

        start_date = f"{year}-01-01"
        end_date = f"{year + 1}-01-01"

        temperature_collection = (
            ee.ImageCollection(
                "ECMWF/ERA5_LAND/MONTHLY_AGGR"
            )
            .filterDate(start_date, end_date)
            .select("temperature_2m")
        )

        image_count = temperature_collection.size().getInfo()

        if image_count == 0:
            raise HTTPException(
                status_code=404,
                detail=f"No temperature data found for {year}."
            )

        # Calculate the mean of the 12 monthly temperature images.
        mean_temperature_image = temperature_collection.mean()

        result = mean_temperature_image.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=point,
            scale=11132,
            maxPixels=1000000,
        ).getInfo()

        temperature_kelvin = result.get("temperature_2m")

        if temperature_kelvin is None:
            raise HTTPException(
                status_code=404,
                detail="No valid temperature value found."
            )

        # Convert Kelvin to Celsius.
        temperature_celsius = temperature_kelvin - 273.15

        return {
            "latitude": latitude,
            "longitude": longitude,
            "year": year,
            "annual_mean_temperature_c": round(
                temperature_celsius, 2
            ),
            "unit": "degrees Celsius",
            "monthly_images_used": image_count,
            "source": "ERA5-Land Monthly Aggregated",
            "band": "temperature_2m",
            "period": f"{start_date} to {year}-12-31",
            "spatial_resolution_m": 11132,
            "status": "Climate reanalysis-derived temperature estimate",
            "warning": (
                "ERA5-Land is a climate reanalysis dataset with "
                "approximately 11.1 km spatial resolution. "
                "This is an annual mean air temperature estimate, "
                "not a direct measurement at an individual farm."
            ),
        }

    except HTTPException:
        raise

    except Exception:
        raise lookup_failed("Temperature")

    
@api.get("/satellite-soil-moisture", dependencies=[Depends(rate_limit)])
@lru_cache(maxsize=512)
def satellite_soil_moisture(
    latitude: float = Query(12.9165, ge=-90, le=90),
    longitude: float = Query(79.1325, ge=-180, le=180),
    year: int = Query(2025, ge=2024, le=2025),
):
    """
    Calculate annual mean surface soil moisture using
    NASA SMAP L3 daily satellite observations.
    """

    try:
        init_earth_engine()

        point = ee.Geometry.Point([longitude, latitude])

        start_date = f"{year}-01-01"
        end_date = f"{year + 1}-01-01"

        collection = (
            ee.ImageCollection("NASA/SMAP/SPL3SMP_E/006")
            .filterDate(start_date, end_date)
            .filterBounds(point)
        )

        def mask_low_quality(image):
            quality = image.select("retrieval_qual_flag_am")

            # 0 indicates acceptable retrieval quality.
            soil_moisture = (
                image.select("soil_moisture_am")
                .updateMask(quality.eq(0))
            )

            return soil_moisture.copyProperties(
                image, ["system:time_start"]
            )

        quality_collection = collection.map(mask_low_quality)

        if collection.size().getInfo() == 0:
            raise HTTPException(
                status_code=404,
                detail=f"No SMAP observations found for {year}."
            )

        # Annual mean at the exact point. Dense forest, water and coasts often
        # have no accepted SMAP retrievals, so fall back to the ~9 km
        # surrounding area before giving up.
        combined = quality_collection.reduce(
            ee.Reducer.mean().combine(ee.Reducer.count(), sharedInputs=True)
        )
        moisture_fraction = observations = None
        used_surroundings = False
        for geometry, reducer, surroundings in (
            (point, ee.Reducer.first(), False),
            (point.buffer(9000), ee.Reducer.mean(), True),
        ):
            stats = combined.reduceRegion(
                reducer=reducer, geometry=geometry, scale=9000, maxPixels=1000000
            ).getInfo()
            moisture_fraction = stats.get("soil_moisture_am_mean")
            observations = stats.get("soil_moisture_am_count")
            if moisture_fraction is not None and observations:
                used_surroundings = surroundings
                break

        if moisture_fraction is None or not observations:
            raise HTTPException(
                status_code=404,
                detail=(
                    "NASA SMAP has no usable soil moisture readings for this "
                    "area, which is common over dense forest, water and "
                    "coastlines. Soil moisture does not affect the score, so "
                    "you can leave it or type a value."
                ),
            )

        # The catalogue may not cover the whole requested year.
        last_date = ee.Date(
            collection.aggregate_max("system:time_start")
        ).format("YYYY-MM-dd").getInfo()

        # Convert volumetric fraction into percentage.
        moisture_percentage = moisture_fraction * 100

        return {
            "latitude": latitude,
            "longitude": longitude,
            "year": year,
            "soil_moisture_pct": round(
                moisture_percentage, 2
            ),
            "soil_moisture_fraction": round(
                moisture_fraction, 4
            ),
            "unit": "Volumetric percentage (%)",
            "observations_used": int(round(observations)),
            "used_surrounding_area": used_surroundings,
            "source": "NASA SMAP L3 Radiometer",
            "band": "soil_moisture_am",
            "period": f"{start_date} to {last_date}",
            "spatial_resolution_m": 9000,
            "quality_filter": "Acceptable retrievals only (flag 0)",
            "status": "Satellite-derived surface soil moisture estimate",
            "warning": (
                ("No readings at the exact point, so this is the average of "
                 "the surrounding 9 km. " if used_surroundings else "")
                + "SMAP measures surface soil moisture at approximately "
                "9 km resolution. This is a regional grid-cell estimate, "
                "not a direct measurement of an individual farm plot. "
                "It represents volumetric water content, not a "
                "laboratory soil moisture measurement."
            ),
        }

    except HTTPException:
        raise

    except Exception:
        raise lookup_failed("Soil moisture")
    
@api.get("/satellite-soil-ph", dependencies=[Depends(rate_limit)])
@lru_cache(maxsize=512)
def satellite_soil_ph(
    latitude: float = Query(12.9165, ge=-90, le=90),
    longitude: float = Query(79.1325, ge=-180, le=180),
):
    """
    Retrieve modelled soil pH at 10 cm depth
    using the OpenLandMap Soil pH dataset.
    """

    try:
        init_earth_engine()

        point = ee.Geometry.Point([longitude, latitude])

        # OpenLandMap predicted soil pH in water.
        dataset = ee.Image(
            "OpenLandMap/SOL/SOL_PH-H2O_USDA-4C1A2A_M/v02"
        )

        # b10 represents the estimate at 10 cm depth.
        ph_image = dataset.select("b10")

        result = ph_image.reduceRegion(
            reducer=ee.Reducer.first(),
            geometry=point,
            scale=250,
            maxPixels=1000000,
        ).getInfo()

        raw_ph = result.get("b10")

        if raw_ph is None:
            raise HTTPException(
                status_code=404,
                detail="No soil pH estimate found for these coordinates.",
            )

        # Dataset values are stored multiplied by 10.
        soil_ph = raw_ph / 10

        return {
            "latitude": latitude,
            "longitude": longitude,
            "soil_ph": round(soil_ph, 2),
            "depth_cm": 10,
            "unit": "pH",
            "source": "OpenLandMap Soil pH in H2O",
            "dataset_id": (
                "OpenLandMap/SOL/SOL_PH-H2O_USDA-4C1A2A_M/v02"
            ),
            "band": "b10",
            "spatial_resolution_m": 250,
            "dataset_period": "1950–2018",
            "status": "Modelled soil pH estimate",
            "warning": (
                "This is a modelled soil pH estimate from a "
                "gridded dataset, not a current laboratory "
                "soil test. Actual farm soil pH may differ."
            ),
        }

    except HTTPException:
        raise

    except Exception:
        raise lookup_failed("Soil pH")


app.include_router(api)


@app.get("/health")
def health():
    return {"status": "ok"}


# Must be last: serves the built React app for every other path.
if STATIC_DIR.is_dir():
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="frontend")
