"""OshadhiChain soil suitability API. In production it also serves the built frontend."""
import logging
import os
import threading
import time
from collections import defaultdict, deque
from pathlib import Path

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

import gee
import scoring
from geometry import parse_polygon

log = logging.getLogger("oshadhichain")

# Comma-separated. Only needed if the frontend is hosted on a different origin.
ALLOWED_ORIGINS = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "").split(",") if o.strip()]
# Earth Engine lookups allowed per minute (protects your quota).
RATE_LIMIT_PER_IP = int(os.getenv("RATE_LIMIT_PER_IP", "30"))
RATE_LIMIT_TOTAL = int(os.getenv("RATE_LIMIT_TOTAL", "120"))
STATIC_DIR = Path(os.getenv("STATIC_DIR", Path(__file__).parent / "static"))
DEFAULT_SOWING_MONTH = 8

app = FastAPI(title="OshadhiChain Soil Suitability API")
api = APIRouter(prefix="/api")

if ALLOWED_ORIGINS:
    app.add_middleware(
        CORSMiddleware, allow_origins=ALLOWED_ORIGINS, allow_methods=["GET", "POST"], allow_headers=["Content-Type"]
    )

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
        if len(_hits.get(("ip", client), ())) >= RATE_LIMIT_PER_IP or len(_hits.get("all", ())) >= RATE_LIMIT_TOTAL:
            raise HTTPException(429, "Too many data requests. Please wait a minute and try again.")
        _hits[("ip", client)].append(now)
        _hits["all"].append(now)


def init_earth_engine():
    gee.init_earth_engine()


def run_lookup(label, function, *args):
    """Call an Earth Engine lookup. Real errors go to the log, not to the visitor."""
    try:
        init_earth_engine()
        return function(*args)
    except gee.LookupFailed as exc:
        raise HTTPException(exc.status, exc.detail)
    except Exception:
        log.exception("%s lookup failed", label)
        raise HTTPException(502, f"{label} lookup failed. Please try again later.")


def plot_from(text):
    if not text:
        return None
    try:
        return parse_polygon(text)
    except ValueError as exc:
        raise HTTPException(422, str(exc))


LAT = Query(..., ge=-90, le=90)
LNG = Query(..., ge=-180, le=180)
PLOT = Query(None, max_length=4000, description="Plot boundary as 'lng,lat;lng,lat;...'")


class LandInput(BaseModel):
    location: str = Field(min_length=1, max_length=200)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    soil_ph: float = Field(ge=0, le=14)
    season_rainfall_mm: float = Field(ge=0, le=10000)
    season_temp_c: float = Field(ge=-20, le=60)
    soil_texture: str | None = None
    soil_moisture_pct: float | None = Field(default=None, ge=0, le=100)
    ndvi: float | None = Field(default=None, ge=-1, le=1)
    slope_deg: float | None = Field(default=None, ge=0, le=90)
    sowing_month: int = Field(default=DEFAULT_SOWING_MONTH, ge=1, le=12)

    @field_validator("soil_texture")
    @classmethod
    def known_texture(cls, value):
        if value is not None and value not in scoring.TEXTURE_SCORES:
            raise ValueError("unknown soil texture class")
        return value


@api.post("/analyze")
def analyze(land: LandInput):
    """Preliminary, research-informed screening score. Not a validated prediction."""
    return scoring.analyze(land.model_dump())


@api.get("/climate", dependencies=[Depends(rate_limit)])
def climate(latitude: float = LAT, longitude: float = LNG, sowing_month: int = Query(DEFAULT_SOWING_MONTH, ge=1, le=12)):
    return run_lookup("Climate", gee.climate, latitude, longitude, sowing_month)


@api.get("/soil", dependencies=[Depends(rate_limit)])
def soil(latitude: float = LAT, longitude: float = LNG, plot: str | None = PLOT):
    return run_lookup("Soil", gee.soil, latitude, longitude, plot_from(plot))


@api.get("/terrain", dependencies=[Depends(rate_limit)])
def terrain(latitude: float = LAT, longitude: float = LNG, plot: str | None = PLOT):
    return run_lookup("Terrain", gee.terrain, latitude, longitude, plot_from(plot))


@api.get("/ndvi", dependencies=[Depends(rate_limit)])
def ndvi(latitude: float = LAT, longitude: float = LNG, plot: str | None = PLOT):
    return run_lookup("NDVI", gee.ndvi, latitude, longitude, plot_from(plot))


@api.get("/soil-moisture", dependencies=[Depends(rate_limit)])
def soil_moisture(latitude: float = LAT, longitude: float = LNG, year: int = Query(2025, ge=2024, le=2025)):
    return run_lookup("Soil moisture", gee.soil_moisture, latitude, longitude, year)


app.include_router(api)


@app.get("/health")
def health():
    return {"status": "ok"}


# Must be last: serves the built React app for every other path.
if STATIC_DIR.is_dir():
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="frontend")
