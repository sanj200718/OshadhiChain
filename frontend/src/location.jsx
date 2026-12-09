
import React from "react";
import {
  MapContainer,
  TileLayer,
  Circle,
  CircleMarker,
  Popup,
  useMap,
} from "react-leaflet";

import "leaflet/dist/leaflet.css";
import "./location.css";

function MapUpdater({ latitude, longitude }) {
  const map = useMap();

  React.useEffect(() => {
    map.setView([latitude, longitude], 14);
  }, [latitude, longitude, map]);

  return null;
}

function LocationMap({ latitude, longitude, location }) {
  const lat = Number(latitude);
  const lng = Number(longitude);

  if (
    !Number.isFinite(lat) ||
    !Number.isFinite(lng) ||
    lat < -90 ||
    lat > 90 ||
    lng < -180 ||
    lng > 180
  ) {
    return <p className="map-error">Enter valid coordinates to display the map.</p>;
  }

  return (
    <section className="map-section">
      <div className="map-heading">
        <div>
          <h3>Geographical Analysis</h3>
          <p>Selected cultivation location and analysis area</p>
        </div>
        <span className="map-tag">500 m radius</span>
      </div>

      <MapContainer
        center={[lat, lng]}
        zoom={14}
        scrollWheelZoom={true}
        className="location-map"
      >
        <MapUpdater latitude={lat} longitude={lng} />

        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        <Circle
          center={[lat, lng]}
          radius={500}
          pathOptions={{
            color: "#287a52",
            fillColor: "#65b88b",
            fillOpacity: 0.2,
          }}
        />

        <CircleMarker
          center={[lat, lng]}
          radius={8}
          pathOptions={{
            color: "#ffffff",
            weight: 3,
            fillColor: "#176b43",
            fillOpacity: 1,
          }}
        >
          <Popup>
            <strong>{location || "Selected location"}</strong>
            <br />
            Latitude: {lat}
            <br />
            Longitude: {lng}
          </Popup>
        </CircleMarker>
      </MapContainer>

      <p className="map-caption">
        The circle represents the 500-metre area used for satellite NDVI
        sampling around the selected coordinates.
      </p>
    </section>
  );
}

export default LocationMap;
