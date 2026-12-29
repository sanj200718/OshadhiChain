import { MONTHS } from "../datasets";

const LETTERS = ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"];

// Average rainfall (bars) and temperature (line) for each calendar month,
// with the crop season shaded and the preferred temperature band marked.
export default function SeasonChart({ monthly, seasonMonths, band = [20, 35] }) {
  const W = 560, H = 250, L = 46, R = 46, T = 18, B = 34;
  const plotW = W - L - R;
  const plotH = H - T - B;

  const rains = monthly.map((m) => m.rainfall_mm ?? 0);
  const temps = monthly.map((m) => m.temp_c).filter((t) => t != null);
  const rainMax = Math.max(50, Math.ceil(Math.max(...rains) / 50) * 50);
  const tMin = Math.min(0, Math.floor(Math.min(...temps) / 5) * 5);
  const tMax = Math.max(40, Math.ceil(Math.max(...temps) / 5) * 5);

  const cell = plotW / 12;
  const x = (i) => L + (i + 0.5) * cell;
  const yRain = (v) => T + plotH - (v / rainMax) * plotH;
  const yTemp = (v) => T + plotH - ((v - tMin) / (tMax - tMin)) * plotH;

  const line = monthly
    .map((m, i) => (m.temp_c == null ? null : `${x(i)},${yTemp(m.temp_c)}`))
    .filter(Boolean)
    .join(" ");

  const tempTicks = [];
  for (let t = Math.ceil(tMin / 10) * 10; t <= tMax; t += 10) tempTicks.push(t);

  const seasonText = seasonMonths.length
    ? `${MONTHS[seasonMonths[0] - 1]} to ${MONTHS[seasonMonths[seasonMonths.length - 1] - 1]}`
    : "";

  return (
    <figure className="chart">
      <svg viewBox={`0 0 ${W} ${H}`} role="img"
        aria-label={`Average monthly rainfall and temperature. Crop season ${seasonText} is shaded.`}>
        {seasonMonths.map((m) => (
          <rect key={m} className="season-fill" x={L + (m - 1) * cell} y={T} width={cell} height={plotH} />
        ))}
        <rect className="temp-band" x={L} y={yTemp(band[1])} width={plotW} height={yTemp(band[0]) - yTemp(band[1])} />
        <text className="band-label" x={L + 6} y={yTemp(band[1]) + 12}>Preferred {band[0]} to {band[1]} °C</text>

        {[0, 0.5, 1].map((f) => (
          <g key={f}>
            <line className="grid" x1={L} x2={W - R} y1={yRain(rainMax * f)} y2={yRain(rainMax * f)} />
            <text className="axis" x={L - 6} y={yRain(rainMax * f) + 4} textAnchor="end">{Math.round(rainMax * f)}</text>
          </g>
        ))}
        {tempTicks.map((t) => (
          <text key={t} className="axis" x={W - R + 6} y={yTemp(t) + 4}>{t}</text>
        ))}
        <text className="axis-title" x={L - 6} y={10} textAnchor="end">mm</text>
        <text className="axis-title" x={W - R + 6} y={10}>°C</text>

        {monthly.map((m, i) =>
          m.rainfall_mm == null ? null : (
            <rect key={m.month} className="bar-rain" x={x(i) - cell * 0.3} width={cell * 0.6}
              y={yRain(m.rainfall_mm)} height={T + plotH - yRain(m.rainfall_mm)} />
          )
        )}
        <polyline className="line-temp" points={line} />
        {monthly.map((m, i) => m.temp_c != null && <circle key={m.month} className="dot-temp" cx={x(i)} cy={yTemp(m.temp_c)} r="3" />)}

        <line className="axis-line" x1={L} x2={W - R} y1={T + plotH} y2={T + plotH} />
        {LETTERS.map((letter, i) => (
          <text key={i} className={seasonMonths.includes(i + 1) ? "month on" : "month"} x={x(i)} y={H - 12} textAnchor="middle">{letter}</text>
        ))}
      </svg>
      <figcaption>
        Bars show average monthly rain (mm, left scale). The line shows mean temperature (°C, right scale).
        Shaded months are the crop season ({seasonText}).
      </figcaption>
      <details>
        <summary>View monthly values</summary>
        <table className="mini">
          <thead><tr><th scope="col">Month</th><th scope="col">Rain (mm)</th><th scope="col">Temperature (°C)</th></tr></thead>
          <tbody>
            {monthly.map((m) => (
              <tr key={m.month}><th scope="row">{MONTHS[m.month - 1]}</th><td>{m.rainfall_mm ?? "n/a"}</td><td>{m.temp_c ?? "n/a"}</td></tr>
            ))}
          </tbody>
        </table>
      </details>
    </figure>
  );
}
