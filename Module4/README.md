# OshadhiChain

**A medicinal herb cultivation and traceability ecosystem**

OshadhiChain is an academic project focused on supporting the medicinal-herb value chain, from cultivation planning to traceability. Its modules bring together a labour marketplace, QR-based traceability, IoT-based environmental monitoring, and satellite-based soil suitability analysis.

## Project modules

| Module | Purpose |
|---|---|
| 1. Labour marketplace | Connects participants involved in medicinal-herb cultivation with labour opportunities. |
| 2. QR traceability | Supports product and supply-chain traceability using QR codes. |
| 3. IoT monitoring | Monitors environmental conditions such as temperature, humidity, and soil moisture. |
| 4. Satellite-based soil suitability | Uses geospatial and environmental datasets to explore land suitability for medicinal herbs, initially focusing on Ashwagandha. |

> This repository's current implementation focus is Module 4. The descriptions above summarize the overall project scope; they should not be read as a claim that every module is fully implemented in this repository.

## Module 4: Satellite-Based Soil Suitability Analysis

The Module 4 prototype retrieves environmental information for a selected location and displays it alongside a demonstration suitability analysis.

### Current capabilities

- Accepts a location name and latitude/longitude.
- Retrieves satellite-derived vegetation information (NDVI).
- Retrieves gridded annual rainfall.
- Retrieves annual mean near-surface air temperature from climate reanalysis.
- Retrieves satellite-derived surface soil moisture.
- Automatically fills the corresponding form fields with retrieved values.
- Displays dataset source, observation counts, time period, and spatial resolution where available.
- Displays the selected location on an interactive map, including a 500-metre NDVI sampling area.
- Sends land parameters to a FastAPI endpoint and displays a prototype suitability report.

### Technology stack

| Layer | Technologies |
|---|---|
| Frontend | React, Vite, JavaScript, CSS |
| Backend | Python, FastAPI |
| Geospatial processing | Google Earth Engine |
| Map | Leaflet, React Leaflet, OpenStreetMap tiles |
| Satellite and environmental data | Sentinel-2, CHIRPS, ERA5-Land, NASA SMAP |

### Environmental datasets currently integrated

| Parameter | Dataset / source | Current implementation details |
|---|---|---|
| Vegetation index | Sentinel-2 Surface Reflectance Harmonized | NDVI calculated from red and near-infrared bands; sample area is a 500 m radius around the selected point. |
| Rainfall | CHIRPS Daily | Annual precipitation total; the current endpoint uses a regional grid with approximately 5,566 m spatial resolution. |
| Temperature | ERA5-Land Monthly | Annual mean 2 m air temperature; the current endpoint uses approximately 11,132 m spatial resolution. |
| Surface soil moisture | NASA SMAP L3 Radiometer | Annual mean of quality-filtered surface soil-moisture retrievals; approximately 9,000 m spatial resolution. |

The current sample configuration uses:
- Location: Vellore, Tamil Nadu
- Latitude: `12.9165`
- Longitude: `79.1325`
- NDVI period: `2026-01-01` to `2026-03-01`
- Rainfall, temperature, and soil-moisture reporting year: `2025`

Dataset availability and endpoint date limits can change. Check the backend endpoint definitions and the dataset providers' documentation before changing the reporting period.

## Important scientific limitations

The current suitability score is a **demonstration prototype**, not a validated agricultural recommendation.

- The scoring thresholds and weights in the current `/analyze` endpoint are illustrative and need to be replaced with evidence-based crop requirements.
- Soil pH is currently entered manually; it is not retrieved from a satellite sensor.
- The soil-moisture input represents SMAP surface volumetric water content. It is not a direct field measurement and should not be interpreted as a complete root-zone moisture profile.
- Rainfall, temperature, and SMAP soil-moisture values come from relatively coarse regional grids. They do not describe variation within an individual farm plot.
- The 500 m circle on the map represents the area used for NDVI sampling. It does not imply that every dataset has 500 m spatial resolution.

The result should therefore be treated as an exploratory prototype output, not as a substitute for field sampling, laboratory soil testing, agronomic guidance, or a scientifically validated crop suitability assessment.

## Running the project locally

### 1. Clone the repository

```powershell
git clone https://github.com/<YOUR_GITHUB_USERNAME>/OshadhiChain.git
cd OshadhiChain
```

Replace `<YOUR_GITHUB_USERNAME>` with the GitHub account that owns the repository.

### 2. Start the backend

Open a terminal:

```powershell
cd backend
```

Activate the project's virtual environment if you have already created it:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install the backend dependencies using the dependency file included in the repository. If the project does not yet contain one, create and maintain a `requirements.txt` for the packages used by the backend.

Start FastAPI:

```powershell
uvicorn main:app --reload
```

The backend should be available at:

- API: `http://127.0.0.1:8000`
- Interactive API documentation: `http://127.0.0.1:8000/docs`

### 3. Configure Google Earth Engine

The satellite endpoints use Google Earth Engine. Each developer must configure their own Earth Engine access and authentication on their machine.

The backend initializes Earth Engine with the project ID:

```python
ee.Initialize(project="oshadhichain")
```

Make sure the Google account being used has the required Earth Engine access and permission to use the configured Cloud project. Do not commit authentication files, private keys, tokens, or local Earth Engine credential directories to GitHub.

### 4. Start the frontend

Open a second terminal from the repository root:

```powershell
cd frontend
npm install
npm run dev
```

Open the local URL printed by Vite, commonly:

`http://localhost:5173`

Keep the backend running while using the frontend.

## API endpoints

The current FastAPI backend exposes these endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | API home |
| GET | `/health` | Backend health check |
| POST | `/analyze` | Calculate the current prototype suitability score |
| GET | `/satellite-ndvi` | Retrieve Sentinel-2 NDVI |
| GET | `/satellite-rainfall` | Retrieve CHIRPS annual rainfall |
| GET | `/satellite-temperature` | Retrieve ERA5-Land annual mean temperature |
| GET | `/satellite-soil-moisture` | Retrieve NASA SMAP annual mean surface soil moisture |

See `http://127.0.0.1:8000/docs` for the live request parameters and response schemas.

## Repository safety

Do not commit:
- `.env` files or API keys
- Google Earth Engine credentials or service-account private keys
- Python virtual environments (`.venv/`)
- Node dependencies (`node_modules/`)
- Local databases or generated files that contain private data

The repository's `.gitignore` should exclude these items. If a secret has already been pushed, deleting it in a later commit is not sufficient: revoke or rotate the exposed credential.

## Project status

Module 4 currently demonstrates end-to-end retrieval and display of four environmental datasets, a location map, and a prototype suitability report. Further work is needed on evidence-based crop requirements, soil-property data, validation, and uncertainty communication before the output can support real cultivation decisions.

---

**OshadhiChain** · Soil-to-shelf medicinal herb ecosystem
