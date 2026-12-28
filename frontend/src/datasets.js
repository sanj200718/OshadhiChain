// Everything the app knows about each environmental input.
// One fetch (a "fetcher") can fill several inputs: climate fills rainfall and
// temperature, soil fills pH, texture and organic carbon, and so on.

export const YEAR = "2025";

export const MONTHS = ["January", "February", "March", "April", "May", "June", "July",
  "August", "September", "October", "November", "December"];

export const TEXTURE_CLASSES = ["sandy loam", "loamy sand", "loam", "sandy clay loam", "silt loam",
  "sand", "clay loam", "silt", "silty clay loam", "sandy clay", "silty clay", "clay"];

export const FETCHERS = {
  climate: { path: "climate" },
  soil: { path: "soil", plot: true },
  terrain: { path: "terrain", plot: true },
  moisture: { path: "soil-moisture", year: true },
  ndvi: { path: "ndvi", plot: true },
};

const range = (pair, unit) => `${pair[0]} to ${pair[1]} ${unit}`;

export const DATASETS = {
  soil_ph: {
    label: "Soil pH", unit: "", min: 0, max: 14,
    fetcher: "soil", resultKey: "soil_ph",
    origin: "OpenLandMap soil map", kind: "Modelled", resolution: "250 m",
    reportKey: "soil_ph", scored: true,
    scale: [4, 10], ideal: [7.5, 8.0], idealText: "pH 7.5 to 8.0",
    details: (d) => [["Depth", `${d.depth_cm} cm`], ["Area", d.area], ["Source", d.source], ["Resolution", `${d.spatial_resolution_m} m`]],
    note: (d) => d.warning,
  },
  soil_texture: {
    label: "Soil texture", type: "select",
    fetcher: "soil", resultKey: "texture_class",
    origin: "OpenLandMap soil map", kind: "Modelled", resolution: "250 m",
    reportKey: "soil_texture", scored: true, idealText: "sandy loam or other light soil",
    details: (d) => [["Sand, silt, clay", `${d.sand_pct}%, ${d.silt_pct}%, ${d.clay_pct}%`], ["Depth", `${d.depth_cm} cm`], ["Area", d.area]],
    note: () => "Worked out from modelled sand and clay percentages using the USDA texture triangle.",
  },
  season_rainfall_mm: {
    label: "Rainfall over the crop season", unit: "mm", min: 0, max: 10000,
    fetcher: "climate", resultKey: "season_rainfall_mm",
    origin: "CHIRPS rainfall grid", kind: "Satellite grid, multi-year average", resolution: "5.6 km",
    reportKey: "rainfall", scored: true,
    scale: [0, 1500], ideal: [500, 750], idealText: "500 to 750 mm",
    details: (d) => [
      ["Seasons averaged", `${d.seasons_used} (${d.period})`],
      ["Range between seasons", range(d.season_rainfall_range, "mm")],
      ["Last two months of season", `${d.final_months_rain_mm} mm`],
      ["Source", "CHIRPS Daily"],
    ],
    note: (d) => d.warning,
  },
  season_temp_c: {
    label: "Average temperature over the crop season", unit: "°C", min: -20, max: 60,
    fetcher: "climate", resultKey: "season_temp_c",
    origin: "ERA5-Land climate model", kind: "Climate model, multi-year average", resolution: "11 km",
    reportKey: "temperature", scored: true,
    scale: [0, 45], ideal: [20, 35], idealText: "20 to 35 °C",
    details: (d) => [
      ["Seasons averaged", `${d.seasons_used} (${d.period})`],
      ["Range between seasons", range(d.season_temp_range, "°C")],
      ["Source", "ERA5-Land Monthly"],
    ],
    note: (d) => d.warning,
  },
  soil_moisture_pct: {
    label: "Surface soil moisture", unit: "%", min: 0, max: 100,
    fetcher: "moisture", resultKey: "soil_moisture_pct",
    origin: "NASA SMAP", kind: "Satellite", resolution: "9 km",
    reportKey: "soil_moisture", scored: false,
    details: (d) => [["Period", d.period], ["Readings used", d.observations_used], ["Quality filter", d.quality_filter]],
    note: (d) => d.warning,
  },
  ndvi: {
    label: "NDVI (vegetation greenness)", unit: "", min: -1, max: 1,
    fetcher: "ndvi", resultKey: "ndvi",
    origin: "Sentinel-2 imagery", kind: "Satellite", resolution: "10 m",
    reportKey: "vegetation_index", scored: false,
    details: (d) => [["Images analysed", d.satellite_images], ["Period", d.period], ["Area", d.area]],
    note: (d) => d.warning,
  },
  organic_carbon_g_kg: {
    label: "Soil organic carbon", unit: "g/kg", min: 0, max: 600,
    fetcher: "soil", resultKey: "organic_carbon_g_kg",
    origin: "OpenLandMap soil map", kind: "Modelled", resolution: "250 m",
    reportKey: "organic_carbon", scored: false,
    details: (d) => [["Depth", `${d.depth_cm} cm`], ["Area", d.area]],
    note: (d) => d.warning,
  },
  elevation_m: {
    label: "Elevation", unit: "m", min: -500, max: 9000,
    fetcher: "terrain", resultKey: "elevation_m",
    origin: "SRTM elevation model", kind: "Satellite", resolution: "30 m",
    reportKey: "elevation", scored: false,
    details: (d) => [["Area", d.area], ["Source", d.source]],
    note: (d) => d.warning,
  },
  slope_deg: {
    label: "Slope", unit: "°", min: 0, max: 90,
    fetcher: "terrain", resultKey: "slope_deg",
    origin: "SRTM elevation model", kind: "Satellite", resolution: "30 m",
    reportKey: "slope", scored: false,
    details: (d) => [["Area", d.area], ["Source", d.source]],
    note: (d) => d.warning,
  },
};

export const KEYS = Object.keys(DATASETS);
export const SCORED_KEYS = KEYS.filter((k) => DATASETS[k].scored);
export const CONTEXT_KEYS = KEYS.filter((k) => !DATASETS[k].scored);
// The score needs these three; soil texture is optional.
export const REQUIRED_KEYS = ["soil_ph", "season_rainfall_mm", "season_temp_c"];
export const EMPTY_VALUES = Object.fromEntries(KEYS.map((key) => [key, ""]));

export const SCORED_NAMES = {
  soil_ph: "soil pH", rainfall: "rainfall", temperature: "temperature", soil_texture: "soil texture",
};

// A few places to try the tool with. Being listed here does not mean a place
// scores well; they are only starting points.
export const EXAMPLES = [
  { name: "Neemuch, Madhya Pradesh", latitude: 24.4764, longitude: 74.8702 },
  { name: "Nagaur, Rajasthan", latitude: 27.202, longitude: 73.7339 },
  { name: "Vellore, Tamil Nadu", latitude: 12.9165, longitude: 79.1325 },
  { name: "Cherrapunji, Meghalaya (very wet)", latitude: 25.2702, longitude: 91.7323 },
];
