import React, { useState } from "react";
import { MapContainer, TileLayer, Circle, CircleMarker, Polygon, Polyline, useMap, useMapEvents } from "react-leaflet";
import "leaflet/dist/leaflet.css";
import "./location.css";
import { areaHa, MAX_PLOT_HA, MAX_VERTICES } from "./geo";

const INDIA = [20.5937, 78.9629];
const GREEN = "#2e6b3f";

function Recenter({ lat, lng }) {
  const map = useMap();
  React.useEffect(() => {
    map.setView([lat, lng], map.getZoom());
  }, [lat, lng, map]);
  return null;
}

function Clicks({ drawing, onPoint, onSelect }) {
  const map = useMap();
  // A double click would otherwise zoom and add two corners at once.
  React.useEffect(() => {
    if (drawing) map.doubleClickZoom.disable();
    else map.doubleClickZoom.enable();
  }, [drawing, map]);

  useMapEvents({
    click(event) {
      const { lat, lng } = event.latlng.wrap();
      if (drawing) onPoint([lat, lng]);
      else onSelect(lat, lng);
    },
  });
  return null;
}

function LocationMap({ latitude, longitude, plot, onSelect, onPlotDrawn, onPlotClear }) {
  const [drawing, setDrawing] = useState(false);
  const [draft, setDraft] = useState([]);
  const [problem, setProblem] = useState("");

  const lat = Number(latitude);
  const lng = Number(longitude);
  const valid =
    String(latitude).trim() !== "" && String(longitude).trim() !== "" &&
    Math.abs(lat) <= 90 && Math.abs(lng) <= 180;

  function addPoint(point) {
    setProblem("");
    setDraft((previous) => (previous.length >= MAX_VERTICES ? previous : [...previous, point]));
  }

  function finish() {
    if (draft.length < 3) {
      setProblem("Click at least three corners to outline a plot.");
      return;
    }
    const hectares = areaHa(draft);
    if (hectares < 0.001) {
      setProblem("The corners are in a line. Click around the plot's edge instead.");
      return;
    }
    if (hectares > MAX_PLOT_HA) {
      setProblem(`That outline is ${hectares.toFixed(0)} ha. Plots can be up to ${MAX_PLOT_HA} ha.`);
      return;
    }
    onPlotDrawn(draft);
    setDrawing(false);
    setDraft([]);
  }

  function cancel() {
    setDrawing(false);
    setDraft([]);
    setProblem("");
  }

  return (
    <section className="panel map-panel">
      <div className="panel-head">
        <h2>Map</h2>
        <div className="map-tools">
          {!drawing && <button type="button" className="btn" onClick={() => setDrawing(true)}>Draw plot boundary</button>}
          {!drawing && plot && <button type="button" className="textbtn" onClick={onPlotClear}>Clear plot</button>}
          {drawing && (
            <>
              <button type="button" className="btn primary" onClick={finish}>Finish plot</button>
              <button type="button" className="btn" onClick={() => setDraft((p) => p.slice(0, -1))} disabled={draft.length === 0}>Undo</button>
              <button type="button" className="textbtn" onClick={cancel}>Cancel</button>
            </>
          )}
        </div>
      </div>

      {drawing && (
        <p className="hint draw-hint">
          Click each corner of the plot on the map ({draft.length} so far), then choose Finish plot.
        </p>
      )}
      {problem && <p className="error">{problem}</p>}

      <div className={`map-box ${drawing ? "drawing" : ""}`}>
        <MapContainer center={valid ? [lat, lng] : INDIA} zoom={valid ? 13 : 5} scrollWheelZoom className="location-map">
          {valid && <Recenter lat={lat} lng={lng} />}
          <Clicks drawing={drawing} onPoint={addPoint} onSelect={onSelect} />
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          {plot && <Polygon positions={plot} pathOptions={{ color: GREEN, weight: 2, fillColor: GREEN, fillOpacity: 0.2 }} />}
          {valid && !plot && (
            <Circle center={[lat, lng]} radius={500} pathOptions={{ color: GREEN, weight: 2, fillColor: GREEN, fillOpacity: 0.15 }} />
          )}
          {valid && !drawing && (
            <CircleMarker center={[lat, lng]} radius={7} pathOptions={{ color: "#ffffff", weight: 2, fillColor: GREEN, fillOpacity: 1 }} />
          )}
          {draft.length > 1 && <Polyline positions={draft} pathOptions={{ color: "#b2432a", weight: 2, dashArray: "5 5" }} />}
          {draft.map((point, index) => (
            <CircleMarker key={index} center={point} radius={5} pathOptions={{ color: "#ffffff", weight: 2, fillColor: "#b2432a", fillOpacity: 1 }} />
          ))}
        </MapContainer>
      </div>

      <p className="hint">
        {plot
          ? `Drawn plot, ${areaHa(plot).toFixed(1)} ha. Pixel-based values (soil, terrain, NDVI) are averaged over it. Clicking the map elsewhere clears the plot.`
          : "Click the map to move the pin. The circle is the 500 m area used for NDVI. Rainfall, temperature and soil moisture cover wider cells (5 to 11 km)."}
      </p>
    </section>
  );
}

export default LocationMap;
