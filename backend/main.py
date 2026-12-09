
from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import ee

app = FastAPI(title="OshadhiChain Soil Suitability API")

# Allow the React/Vite frontend to communicate with FastAPI.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class LandInput(BaseModel):
    location: str
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    soil_ph: float = Field(ge=0, le=14)
    annual_rainfall_mm: float = Field(ge=0, le=10000)
    avg_temp_c: float = Field(ge=-20, le=60)
    soil_moisture_pct: float = Field(ge=0, le=100)
    ndvi: float = Field(ge=-1, le=1)


def range_score(value, low, high):
    """Illustrative prototype scoring rule; not scientifically validated."""
    if low <= value <= high:
        return 100.0

    distance = low - value if value < low else value - high
    return round(max(0, 100 - distance * 10), 1)


@app.get("/")
def home():
    return {
        "message": "OshadhiChain Soil Suitability API is running"
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/analyze")
def analyze(land: LandInput):
    """
    Demonstration suitability scoring.
    Example ranges and weights are not validated crop requirements.
    """

    scores = {
        "soil_ph": range_score(land.soil_ph, 6.0, 8.0),
        "rainfall": range_score(
            land.annual_rainfall_mm, 300, 750
        ),
        "temperature": range_score(
            land.avg_temp_c, 20, 35
        ),
        "soil_moisture": range_score(
            land.soil_moisture_pct, 15, 45
        ),
        "vegetation_index": range_score(
            land.ndvi, 0.2, 0.8
        ),
    }

    overall = round(sum(scores.values()) / len(scores), 1)

    if overall >= 75:
        category = "High"
    elif overall >= 50:
        category = "Moderate"
    else:
        category = "Low"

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
        "data_status": "User-entered demonstration values",
        "warning": (
            "Demonstration result only. This is not a scientifically "
            "validated crop suitability assessment. Scores, ranges, "
            "and weights must be replaced with evidence-based "
            "requirements and real environmental data."
        ),
    }


@app.get("/satellite-ndvi")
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
        # Uses the Earth Engine credentials already configured
        # on this computer.
        ee.Initialize(project="oshadhichain")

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

    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Earth Engine analysis failed: {str(exc)}",
        )


@app.get("/satellite-rainfall")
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
        ee.Initialize(project="oshadhichain")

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

    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Rainfall analysis failed: {str(exc)}",
        )

    
@app.get("/satellite-temperature")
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
        ee.Initialize(project="oshadhichain")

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

    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Temperature analysis failed: {str(exc)}",
        )

    
@app.get("/satellite-soil-moisture")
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
        ee.Initialize(project="oshadhichain")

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

        image_count = quality_collection.size().getInfo()

        if image_count == 0:
            raise HTTPException(
                status_code=404,
                detail=f"No SMAP observations found for {year}."
            )

        # Calculate annual mean from quality-filtered observations.
        annual_mean = quality_collection.mean()

        result = annual_mean.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=point,
            scale=9000,
            maxPixels=1000000,
        ).getInfo()

        moisture_fraction = result.get("soil_moisture_am")

        if moisture_fraction is None:
            raise HTTPException(
                status_code=404,
                detail=(
                    "No valid soil moisture retrieval found "
                    "for these coordinates."
                ),
            )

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
            "observations_used": image_count,
            "source": "NASA SMAP L3 Radiometer",
            "band": "soil_moisture_am",
            "period": f"{start_date} to {year}-12-31",
            "spatial_resolution_m": 9000,
            "quality_filter": "Acceptable retrievals only (flag 0)",
            "status": "Satellite-derived surface soil moisture estimate",
            "warning": (
                "SMAP measures surface soil moisture at approximately "
                "9 km resolution. This is a regional grid-cell estimate, "
                "not a direct measurement of an individual farm plot. "
                "It represents volumetric water content, not a "
                "laboratory soil moisture measurement."
            ),
        }

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"SMAP soil moisture analysis failed: {str(exc)}",
        )



