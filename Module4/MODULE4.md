# OshadhiChain Module 4: Soil Suitability

One container: FastAPI serves the API under `/api` and the built React app at `/`.

## Features
- **Analyse:** search a place, pick an example, click the map or draw your plot boundary, press Fetch all data, and the score updates live.
- **Crop season:** choose the sowing month (default August). Rainfall and temperature are averaged over the six months from then and over the 2020-2025 seasons, with a monthly chart.
- **Soil texture, organic carbon, elevation, slope, drainage risk:** texture is scored; the rest are context.
- **Plot boundary:** draw a polygon (up to 100 points, 500 ha). NDVI, soil and terrain are averaged over it; climate and soil moisture stay point-based.
- **Compare:** save up to 8 locations (kept in the browser) and view them side by side.
- **PDF report:** "Download report (PDF)" opens the print dialog; choose Save as PDF.

## Scoring (changed from the first prototype)
S = 0.25 pH + 0.30 season rainfall + 0.20 season temperature + 0.25 soil texture.
If texture is missing the other weights are rescaled. Reference ranges come from TNAU
(pH 7.5-8.0, 500-750 mm rainfall, 20-35 C, sandy loam). High is 80 and above, moderate 60-79.9, low below 60.
The old 35/40/25 formula and the Vellore 70.5 example no longer apply. Weights and curves are unvalidated.
Soil moisture, NDVI, organic carbon, elevation and slope do not affect the score.

## Endpoints
`POST /api/analyze`; `GET /api/climate`, `/soil`, `/terrain`, `/ndvi`, `/soil-moisture`; `GET /health`.
Soil, terrain and NDVI accept `plot=lng,lat;lng,lat;...`. Climate accepts `sowing_month`.

| Value | Dataset | Nature | Resolution |
|---|---|---|---|
| Soil pH, texture, organic carbon | OpenLandMap | Machine-learning model, not measured from space | 250 m |
| Rainfall | CHIRPS | Satellite-gridded | 5.6 km |
| Temperature | ERA5-Land | Climate reanalysis model | 11 km |
| Soil moisture | NASA SMAP | Satellite microwave | 9 km |
| NDVI | Sentinel-2 | Satellite imagery | 10 m |
| Elevation, slope | SRTM | Satellite radar | 30 m |

## Check the scoring and the connection (needs your Earth Engine login)
    cd backend
    python scripts/check_earth_engine.py [lat lng]   # smoke-tests every lookup
    python scripts/validate_sites.py                 # scores 9 reference sites, writes validation/validation_report.md
The validation is a plausibility check against a few known growing and unsuitable districts,
plus sensitivity to weight changes. It does not calibrate the model.

## Run locally
    earthengine authenticate          # once
    cd backend && pip install -r requirements.txt && uvicorn main:app --reload
    cd frontend && npm ci && npm run dev      # second terminal, http://localhost:5173

Tests: `cd backend && pip install -r requirements-dev.txt && pytest`

## Before deploying
1. The Cloud project (`EE_PROJECT`) must have the Earth Engine API enabled and be
   registered for Earth Engine (noncommercial or commercial, whichever applies).
2. Create a service account in that project and give it the
   "Earth Engine Resource Viewer" and "Service Usage Consumer" roles.

## Google Cloud Run (no key file needed)
    gcloud run deploy oshadhichain-soil --source . --project oshadhichain \
      --region asia-south1 --allow-unauthenticated \
      --service-account SERVICE_ACCOUNT_EMAIL \
      --set-env-vars EE_PROJECT=oshadhichain --max-instances 1
Cloud Run needs billing enabled on the project.

## Any other Docker host
Set the variables in `.env.example` in the host's secret settings
(`EE_SERVICE_ACCOUNT_KEY` is required here). Health check path: `/health`.

    docker build -t oshadhichain-soil .
    docker run -p 8080:8080 -e EE_PROJECT -e EE_SERVICE_ACCOUNT_KEY oshadhichain-soil

Never commit the key file.

## Limits
- Rate limits and caching are in memory, per server instance.
- SMAP data may not cover all of 2025; the period shown after a fetch is the real coverage.
- Climate window is 2020-2025 (NDVI: Jan-Feb 2026). The SRTM and polygon lookups have not been run against live Earth Engine yet.
- Scores are unvalidated prototype rules.
- OpenStreetMap's public tiles and Nominatim place search are for light use only.
