// Plot-boundary helpers. Vertices are [latitude, longitude] pairs.

export const MAX_PLOT_HA = 500;
export const MAX_VERTICES = 100;

export function areaHa(vertices) {
  const lat0 = vertices.reduce((sum, v) => sum + v[0], 0) / vertices.length;
  const lng0 = vertices.reduce((sum, v) => sum + v[1], 0) / vertices.length;
  const kx = 111320 * Math.cos((lat0 * Math.PI) / 180);
  const ky = 110574;
  const xy = vertices.map(([lat, lng]) => [(lng - lng0) * kx, (lat - lat0) * ky]);
  let twice = 0;
  xy.forEach(([x1, y1], i) => {
    const [x2, y2] = xy[(i + 1) % xy.length];
    twice += x1 * y2 - x2 * y1;
  });
  return Math.abs(twice) / 2 / 10000;
}

export function centroid(vertices) {
  return {
    lat: vertices.reduce((sum, v) => sum + v[0], 0) / vertices.length,
    lng: vertices.reduce((sum, v) => sum + v[1], 0) / vertices.length,
  };
}

// The API wants "lng,lat;lng,lat;..."
export const plotParam = (vertices) =>
  vertices.map(([lat, lng]) => `${lng.toFixed(6)},${lat.toFixed(6)}`).join(";");
