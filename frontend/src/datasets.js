// Everything the app knows about each environmental input.
// `scale` and `ideal` draw the "where does this value sit" bar for scored inputs.

export const YEAR = "2025";

export const DATASETS = {
  soil_ph: {
    label: "Soil pH", unit: "", min: 0, max: 14,
    path: "satellite-soil-ph", resultKey: "soil_ph",
    origin: "OpenLandMap soil map", kind: "Modelled", resolution: "250 m",
    reportKey: "soil_ph", scored: true,
    scale: [4, 10], ideal: [7.5, 8.0], idealText: "pH 7.5 to 8.0",
    details: (d) => [
      ["Depth", `${d.depth_cm} cm`],
      ["Source", d.source],
      ["Resolution", `${d.spatial_resolution_m} m`],
    ],
    note: (d) => d.warning,
  },
  annual_rainfall_mm: {
    label: "Annual rainfall", unit: "mm", min: 0, max: 10000,
    path: "satellite-rainfall", resultKey: "annual_rainfall_mm", year: true,
    origin: "CHIRPS rainfall grid", kind: "Satellite grid", resolution: "5.6 km",
    reportKey: "rainfall", scored: true,
    scale: [0, 2000], ideal: [500, 750], idealText: "500 to 750 mm",
    details: (d) => [
      ["Year", d.year],
      ["Source", "CHIRPS Daily"],
      ["Daily images", d.daily_images_used],
      ["Resolution", `${d.spatial_resolution_m} m`],
    ],
    note: () => "Gridded estimate, not a measurement at your plot.",
  },
  avg_temp_c: {
    label: "Average temperature", unit: "°C", min: -20, max: 60,
    path: "satellite-temperature", resultKey: "annual_mean_temperature_c", year: true,
    origin: "ERA5-Land climate model", kind: "Climate model", resolution: "11 km",
    reportKey: "temperature", scored: true,
    scale: [0, 45], ideal: [20, 35], idealText: "20 to 35 °C",
    details: (d) => [
      ["Year", d.year],
      ["Source", "ERA5-Land Monthly"],
      ["Monthly images", d.monthly_images_used],
      ["Resolution", `${d.spatial_resolution_m} m`],
    ],
    note: () => "Annual mean, so it hides seasonal extremes.",
  },
  soil_moisture_pct: {
    label: "Surface soil moisture", unit: "%", min: 0, max: 100,
    path: "satellite-soil-moisture", resultKey: "soil_moisture_pct", year: true,
    origin: "NASA SMAP", kind: "Satellite", resolution: "9 km",
    reportKey: "soil_moisture", scored: false,
    details: (d) => [
      ["Period", d.period],
      ["Source", d.source],
      ["Readings used", d.observations_used],
      ["Resolution", `${d.spatial_resolution_m} m`],
      ["Quality filter", d.quality_filter],
    ],
    note: (d) =>
      (d.used_surrounding_area
        ? "No readings at the exact point, so this averages the surrounding 9 km. "
        : "") + "Regional estimate, not a measurement of your plot.",
  },
  ndvi: {
    label: "NDVI (vegetation greenness)", unit: "", min: -1, max: 1,
    path: "satellite-ndvi", resultKey: "ndvi",
    origin: "Sentinel-2 imagery", kind: "Satellite", resolution: "10 m",
    reportKey: "vegetation_index", scored: false,
    details: (d) => [
      ["Images analysed", d.satellite_images],
      ["Period", d.period],
      ["Source", "Sentinel-2"],
    ],
    note: () => "Measured around your point (500 m), the only field-scale input.",
  },
};

export const KEYS = Object.keys(DATASETS);
export const SCORED_KEYS = KEYS.filter((k) => DATASETS[k].scored);
export const EMPTY_VALUES = Object.fromEntries(KEYS.map((key) => [key, ""]));

// Short names used in the "held back by" sentence.
export const SCORED_NAMES = { soil_ph: "soil pH", rainfall: "annual rainfall", temperature: "temperature" };

// A few places to try the tool with. Listing a place here does not mean
// it scores well; it is only a starting point.
export const EXAMPLES = [
  { name: "Neemuch, Madhya Pradesh", latitude: 24.4764, longitude: 74.8702 },
  { name: "Nagaur, Rajasthan", latitude: 27.202, longitude: 73.7339 },
  { name: "Vellore, Tamil Nadu", latitude: 12.9165, longitude: 79.1325 },
  { name: "Cherrapunji, Meghalaya (very wet)", latitude: 25.2702, longitude: 91.7323 },
];
