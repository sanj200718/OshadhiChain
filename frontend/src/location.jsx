import React from "react";
import { MapContainer, TileLayer, Circle, CircleMarker, useMap, useMapEvents } from "react-leaflet";
import "leaflet/dist/leaflet.css";
import "./location.css";

const INDIA = [20.5937, 78.9629];

function Recenter({ lat, lng }) {
  const map = useMap();
  React.useEffect(() => {
    map.setView([lat, lng], map.getZoom());
  }, [lat, lng, map]);
  return null;
}

function Click({ onSelect }) {
  useMapEvents({
    click(event) {
      const { lat, lng } = event.latlng.wrap();
      onSelect(lat, lng);
    },
  });
  return null;
}

function LocationMap({ latitude, longitude, onSelect }) {
  const lat = Number(latitude);
  const lng = Number(longitude);
  const valid =
    String(latitude).trim() !== "" && String(longitude).trim() !== "" &&
    Math.abs(lat) <= 90 && Math.abs(lng) <= 180;

  return (
    <section className="panel map-panel">
      <h2>Map</h2>
      <div className="map-box">
        <MapContainer center={valid ? [lat, lng] : INDIA} zoom={valid ? 12 : 5} scrollWheelZoom className="location-map">
          {valid && <Recenter lat={lat} lng={lng} />}
          <Click onSelect={onSelect} />
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          {valid && (
            <>
              <Circle center={[lat, lng]} radius={500} pathOptions={{ color: "#2e6b3f", weight: 2, fillColor: "#2e6b3f", fillOpacity: 0.15 }} />
              <CircleMarker center={[lat, lng]} radius={7} pathOptions={{ color: "#ffffff", weight: 2, fillColor: "#2e6b3f", fillOpacity: 1 }} />
            </>
          )}
        </MapContainer>
      </div>
      <p className="hint">
        Click the map to move the pin. The circle is the 500 m area used for NDVI;
        the other datasets cover wider cells (5 to 11 km).
      </p>
    </section>
  );
}

export default LocationMap;
