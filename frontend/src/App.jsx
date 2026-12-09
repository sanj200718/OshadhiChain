
import React, { useState } from "react";
import "./App.css";
import LocationMap from "./location";

const API_URL = "http://127.0.0.1:8000";

const initialForm = {
  location: "Vellore, Tamil Nadu",
  latitude: "12.9165",
  longitude: "79.1325",
  soil_ph: "7",
  annual_rainfall_mm: "600",
  avg_temp_c: "28",
  soil_moisture_pct: "30",
  ndvi: "0.5",
};

function App() {
  const [form, setForm] = useState(initialForm);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  // Sentinel-2 NDVI state
  const [satelliteData, setSatelliteData] = useState(null);
  const [satelliteLoading, setSatelliteLoading] = useState(false);
  const [satelliteError, setSatelliteError] = useState("");

  // CHIRPS rainfall state
  const [rainfallData, setRainfallData] = useState(null);
  const [rainfallLoading, setRainfallLoading] = useState(false);
  const [rainfallError, setRainfallError] = useState("");

  // ERA5-Land temperature state
  const [temperatureData, setTemperatureData] = useState(null);
  const [temperatureLoading, setTemperatureLoading] = useState(false);
  const [temperatureError, setTemperatureError] = useState("");

  // NASA SMAP surface soil moisture state
  const [soilMoistureData, setSoilMoistureData] = useState(null);
  const [soilMoistureLoading, setSoilMoistureLoading] = useState(false);
  const [soilMoistureError, setSoilMoistureError] = useState("");

  function update(event) {
    const { name, value } = event.target;

    setForm((previous) => ({
      ...previous,
      [name]: value,
    }));

    // Clear previously retrieved data if coordinates change.
    if (name === "latitude" || name === "longitude") {
      setSatelliteData(null);
      setSatelliteError("");

      setRainfallData(null);
      setRainfallError("");

      setTemperatureData(null);
      setTemperatureError("");

      setSoilMoistureData(null);
      setSoilMoistureError("");
    }
  }

  // Fetch Sentinel-2 NDVI
  async function fetchSatelliteNDVI() {
    setSatelliteLoading(true);
    setSatelliteError("");
    setSatelliteData(null);
    setError("");

    try {
      const latitude = Number(form.latitude);
      const longitude = Number(form.longitude);

      if (!Number.isFinite(latitude) || !Number.isFinite(longitude)) {
        throw new Error("Please enter valid latitude and longitude.");
      }

      const params = new URLSearchParams({
        latitude: String(latitude),
        longitude: String(longitude),
      });

      const response = await fetch(
        `${API_URL}/satellite-ndvi?${params.toString()}`
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Could not retrieve satellite data."
        );
      }

      setSatelliteData(data);

      // Automatically populate the NDVI field.
      setForm((previous) => ({
        ...previous,
        ndvi: String(data.ndvi),
      }));
    } catch (err) {
      setSatelliteError(
        err.message || "Could not connect to the satellite API."
      );
    } finally {
      setSatelliteLoading(false);
    }
  }

  // Fetch CHIRPS annual rainfall
  async function fetchRainfall() {
    setRainfallLoading(true);
    setRainfallError("");
    setRainfallData(null);
    setError("");

    try {
      const latitude = Number(form.latitude);
      const longitude = Number(form.longitude);

      if (!Number.isFinite(latitude) || !Number.isFinite(longitude)) {
        throw new Error("Please enter valid latitude and longitude.");
      }

      const params = new URLSearchParams({
        latitude: String(latitude),
        longitude: String(longitude),
        year: "2025",
      });

      const response = await fetch(
        `${API_URL}/satellite-rainfall?${params.toString()}`
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Could not retrieve rainfall data."
        );
      }

      setRainfallData(data);

      // Automatically populate annual rainfall.
      setForm((previous) => ({
        ...previous,
        annual_rainfall_mm: String(data.annual_rainfall_mm),
      }));
    } catch (err) {
      setRainfallError(
        err.message || "Could not connect to the rainfall API."
      );
    } finally {
      setRainfallLoading(false);
    }
  }

  // Fetch ERA5-Land annual mean temperature
  async function fetchTemperature() {
    setTemperatureLoading(true);
    setTemperatureError("");
    setTemperatureData(null);
    setError("");

    try {
      const latitude = Number(form.latitude);
      const longitude = Number(form.longitude);

      if (!Number.isFinite(latitude) || !Number.isFinite(longitude)) {
        throw new Error("Please enter valid latitude and longitude.");
      }

      const params = new URLSearchParams({
        latitude: String(latitude),
        longitude: String(longitude),
        year: "2025",
      });

      const response = await fetch(
        `${API_URL}/satellite-temperature?${params.toString()}`
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Could not retrieve temperature data."
        );
      }

      setTemperatureData(data);

      // Automatically populate average temperature.
      setForm((previous) => ({
        ...previous,
        avg_temp_c: String(data.annual_mean_temperature_c),
      }));
    } catch (err) {
      setTemperatureError(
        err.message || "Could not connect to the temperature API."
      );
    } finally {
      setTemperatureLoading(false);
    }
  }

  // Fetch NASA SMAP annual mean surface soil moisture
  async function fetchSoilMoisture() {
    setSoilMoistureLoading(true);
    setSoilMoistureError("");
    setSoilMoistureData(null);
    setError("");

    try {
      const latitude = Number(form.latitude);
      const longitude = Number(form.longitude);

      if (!Number.isFinite(latitude) || !Number.isFinite(longitude)) {
        throw new Error("Please enter valid latitude and longitude.");
      }

      const params = new URLSearchParams({
        latitude: String(latitude),
        longitude: String(longitude),
        year: "2025",
      });

      const response = await fetch(
        `${API_URL}/satellite-soil-moisture?${params.toString()}`
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Could not retrieve soil moisture data."
        );
      }

      setSoilMoistureData(data);

      // Automatically populate the surface soil moisture field.
      setForm((previous) => ({
        ...previous,
        soil_moisture_pct: String(data.soil_moisture_pct),
      }));
    } catch (err) {
      setSoilMoistureError(
        err.message || "Could not connect to the soil moisture API."
      );
    } finally {
      setSoilMoistureLoading(false);
    }
  }

  // Analyze land suitability
  async function analyze(event) {
    event.preventDefault();
    setLoading(true);
    setError("");
    setResult(null);

    try {
      const response = await fetch(`${API_URL}/analyze`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...form,
          latitude: Number(form.latitude),
          longitude: Number(form.longitude),
          soil_ph: Number(form.soil_ph),
          annual_rainfall_mm: Number(form.annual_rainfall_mm),
          avg_temp_c: Number(form.avg_temp_c),
          soil_moisture_pct: Number(form.soil_moisture_pct),
          ndvi: Number(form.ndvi),
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail?.[0]?.msg || "Could not analyze the inputs."
        );
      }

      setResult(data);
    } catch (err) {
      setError(
        err.message || "Cannot reach the backend. Is it running?"
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="app">
      <header className="header">
        <div className="brand-icon">O</div>
        <div>
          <h1>OshadhiChain</h1>
          <p>Satellite-Based Soil Suitability Analysis</p>
        </div>
        <span className="status">PROTOTYPE</span>
      </header>

      <section className="hero">
        <p className="eyebrow">SMART CULTIVATION PLANNING</p>
        <h2>
          Find the right conditions
          <br />
          for medicinal herbs.
        </h2>
        <p>
          Explore land suitability using environmental parameters
          and satellite-derived vegetation information.
        </p>
      </section>

      <div className="layout">
        <form className="panel" onSubmit={analyze}>
          <h3>Land details</h3>
          <p className="muted">
            Enter the location and environmental parameters.
          </p>

          <label>
            Location name
            <input
              name="location"
              value={form.location}
              onChange={update}
              required
            />
          </label>

          <div className="two">
            <label>
              Latitude
              <input
                name="latitude"
                type="number"
                step="any"
                value={form.latitude}
                onChange={update}
                min="-90"
                max="90"
                required
              />
            </label>

            <label>
              Longitude
              <input
                name="longitude"
                type="number"
                step="any"
                value={form.longitude}
                onChange={update}
                min="-180"
                max="180"
                required
              />
            </label>
          </div>

          {/* NDVI */}
          <button
            type="button"
            onClick={fetchSatelliteNDVI}
            disabled={satelliteLoading}
          >
            {satelliteLoading
              ? "Fetching satellite data..."
              : "Fetch Satellite NDVI"}
          </button>

          {satelliteError && (
            <p className="error">{satelliteError}</p>
          )}

          {satelliteData && (
            <div className="satellite-info">
              <h4>Satellite data retrieved successfully</h4>
              <p>
                <strong>NDVI:</strong>{" "}
                {Number(satelliteData.ndvi).toFixed(4)}
              </p>
              <p>
                <strong>Images analysed:</strong>{" "}
                {satelliteData.satellite_images}
              </p>
              <p>
                <strong>Source:</strong> Sentinel-2
              </p>
              <p>
                <strong>Period:</strong> {satelliteData.period}
              </p>
              <p className="hint">
                Real satellite-derived vegetation data.
              </p>
            </div>
          )}

          {/* Soil pH */}
          <label>
            Soil pH
            <input
              name="soil_ph"
              type="number"
              step="any"
              value={form.soil_ph}
              onChange={update}
              min="0"
              max="14"
              required
            />
          </label>

          {/* Rainfall */}
          <label>
            Annual rainfall (mm)
            <input
              name="annual_rainfall_mm"
              type="number"
              step="any"
              value={form.annual_rainfall_mm}
              onChange={update}
              min="0"
              max="10000"
              required
            />
          </label>

          <button
            type="button"
            onClick={fetchRainfall}
            disabled={rainfallLoading}
          >
            {rainfallLoading
              ? "Fetching rainfall data..."
              : "Fetch Rainfall Data"}
          </button>

          {rainfallError && (
            <p className="error">{rainfallError}</p>
          )}

          {rainfallData && (
            <div className="satellite-info">
              <h4>Rainfall data retrieved successfully</h4>
              <p>
                <strong>Annual rainfall:</strong>{" "}
                {Number(rainfallData.annual_rainfall_mm).toFixed(2)} mm
              </p>
              <p>
                <strong>Year:</strong> {rainfallData.year}
              </p>
              <p>
                <strong>Source:</strong> CHIRPS Daily
              </p>
              <p>
                <strong>Daily images:</strong>{" "}
                {rainfallData.daily_images_used}
              </p>
              <p>
                <strong>Spatial resolution:</strong>{" "}
                {rainfallData.spatial_resolution_m} m
              </p>
              <p className="hint">
                Satellite-derived gridded rainfall estimate.
              </p>
            </div>
          )}

          {/* Temperature and soil moisture */}
          <div className="two">
            <label>
              Average temperature (°C)
              <input
                name="avg_temp_c"
                type="number"
                step="any"
                value={form.avg_temp_c}
                onChange={update}
                min="-20"
                max="60"
                required
              />
            </label>

            <label>
              Surface soil moisture (volumetric %)
              <input
                name="soil_moisture_pct"
                type="number"
                step="any"
                value={form.soil_moisture_pct}
                onChange={update}
                min="0"
                max="100"
                required
              />
            </label>
          </div>

          <button
            type="button"
            onClick={fetchTemperature}
            disabled={temperatureLoading}
          >
            {temperatureLoading
              ? "Fetching temperature data..."
              : "Fetch Temperature Data"}
          </button>

          {temperatureError && (
            <p className="error">{temperatureError}</p>
          )}

          {temperatureData && (
            <div className="satellite-info">
              <h4>Temperature data retrieved successfully</h4>
              <p>
                <strong>Annual mean temperature:</strong>{" "}
                {Number(
                  temperatureData.annual_mean_temperature_c
                ).toFixed(2)} °C
              </p>
              <p>
                <strong>Year:</strong> {temperatureData.year}
              </p>
              <p>
                <strong>Source:</strong> ERA5-Land Monthly
              </p>
              <p>
                <strong>Monthly images:</strong>{" "}
                {temperatureData.monthly_images_used}
              </p>
              <p>
                <strong>Spatial resolution:</strong>{" "}
                {temperatureData.spatial_resolution_m} m
              </p>
              <p className="hint">
                Climate reanalysis-derived temperature estimate.
              </p>
            </div>
          )}

          <button
            type="button"
            onClick={fetchSoilMoisture}
            disabled={soilMoistureLoading}
          >
            {soilMoistureLoading
              ? "Fetching soil moisture data..."
              : "Fetch Soil Moisture Data"}
          </button>

          {soilMoistureError && (
            <p className="error">{soilMoistureError}</p>
          )}

          {soilMoistureData && (
            <div className="satellite-info">
              <h4>Soil moisture data retrieved successfully</h4>
              <p>
                <strong>Surface soil moisture:</strong>{" "}
                {Number(soilMoistureData.soil_moisture_pct).toFixed(2)}%
              </p>
              <p>
                <strong>Year:</strong> {soilMoistureData.year}
              </p>
              <p>
                <strong>Source:</strong> NASA SMAP L3 Radiometer
              </p>
              <p>
                <strong>Observations used:</strong>{" "}
                {soilMoistureData.observations_used}
              </p>
              <p>
                <strong>Spatial resolution:</strong>{" "}
                {soilMoistureData.spatial_resolution_m} m
              </p>
              <p>
                <strong>Quality filter:</strong>{" "}
                {soilMoistureData.quality_filter}
              </p>
              <p className="hint">
                Satellite-derived surface volumetric soil moisture estimate.
                This is a regional grid-cell estimate, not a direct
                measurement of an individual farm plot.
              </p>
            </div>
          )}

          {/* NDVI input */}
          <label>
            NDVI (vegetation index)
            <input
              name="ndvi"
              type="number"
              step="any"
              value={form.ndvi}
              onChange={update}
              min="-1"
              max="1"
              required
            />
          </label>

          <p className="hint">
            Fetch satellite NDVI, rainfall, temperature and surface
            soil moisture to automatically populate these fields.
            You can also enter values manually for a demonstration.
          </p>

          <button type="submit" disabled={loading}>
            {loading ? "Analyzing..." : "Analyze land"}
          </button>

          {error && <p className="error">{error}</p>}
        </form>

        {/* Suitability report */}
        <section className="panel results">
          <h3>Suitability report</h3>
          <p className="muted">
            Your analysis will appear here.
          </p>

          {!result && (
            <div className="empty">
              <div className="plant">✳</div>
              <h4>Ready to analyze</h4>
              <p>
                Submit the land details to see a demonstration result.
              </p>
            </div>
          )}

          {result && (
            <>
              <div className="score">
                <span>Demonstration score</span>
                <strong>
                  {result.prototype_score}
                  <small>/100</small>
                </strong>
                <span className="category">
                  {result.category} sample rating
                </span>
              </div>

              <h4>{result.herb}</h4>
              <p className="muted">{result.location}</p>

              {satelliteData && (
                <p className="hint">
                  NDVI input sourced from Sentinel-2 satellite imagery.
                </p>
              )}

              {rainfallData && (
                <p className="hint">
                  Rainfall input sourced from CHIRPS Daily data
                  for {rainfallData.year}.
                </p>
              )}

              {temperatureData && (
                <p className="hint">
                  Temperature input sourced from ERA5-Land Monthly
                  data for {temperatureData.year}.
                </p>
              )}

              {soilMoistureData && (
                <p className="hint">
                  Surface soil moisture input sourced from NASA SMAP
                  data for {soilMoistureData.year}; approximately 9 km
                  spatial resolution.
                </p>
              )}

              <div className="parameters">
                {Object.entries(result.parameter_scores).map(
                  ([name, score]) => (
                    <div className="parameter" key={name}>
                      <div className="parameter-title">
                        <span>{name.replaceAll("_", " ")}</span>
                        <strong>{score}</strong>
                      </div>

                      <div className="bar">
                        <div style={{ width: `${score}%` }} />
                      </div>
                    </div>
                  )
                )}
              </div>

              <p className="warning">{result.warning}</p>
            </>
          )}
        </section>
      </div>

      {/* Interactive geographical map */}
      <LocationMap
        latitude={form.latitude}
        longitude={form.longitude}
        location={form.location}
      />

      <footer>
        OshadhiChain · Soil-to-shelf medicinal herb ecosystem
      </footer>
    </main>
  );
}

export default App;
