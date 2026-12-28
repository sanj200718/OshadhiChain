# OshadhiChain Module 4: Soil Suitability

One container: FastAPI serves the API under `/api` and the built React app at `/`.

## Features
- **Analyse:** click the map or pick an example place, press Fetch all data, and the score updates live.
- **Compare:** save up to 8 locations (kept in the browser) and view them side by side.
- **PDF report:** "Download report (PDF)" opens the print dialog; choose Save as PDF.

## What the app does
Click the map (or enter coordinates), press **Fetch all data**, and the score updates live.
Soil pH, rainfall and temperature set the score; soil moisture and NDVI are context only
and may be left empty (NASA SMAP has no data over dense forest, water and coasts).
Every value can be typed over, for example with a lab soil-test pH.

| Value | Dataset | Nature | Resolution |
|---|---|---|---|
| Soil pH | OpenLandMap | Machine-learning model, not measured from space | 250 m |
| Rainfall | CHIRPS | Satellite-gridded | 5.6 km |
| Temperature | ERA5-Land | Climate reanalysis model | 11 km |
| Soil moisture | NASA SMAP | Satellite microwave | 9 km |
| NDVI | Sentinel-2 | Satellite imagery | 10 m |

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
- Data year is fixed: 2025 (NDVI: Jan–Feb 2026).
- Scores are unvalidated prototype rules.
- OpenStreetMap's public tiles are for light use only.
