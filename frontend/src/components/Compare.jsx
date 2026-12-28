import { DATASETS, KEYS } from "../datasets";

const SCORE_KEY = { soil_ph: "soil_ph", annual_rainfall_mm: "rainfall", avg_temp_c: "temperature" };

function cell(site, key) {
  const entry = site.values[key];
  if (!entry || entry.value == null) return "No data";
  const unit = DATASETS[key].unit;
  const text = `${entry.value}${unit ? ` ${unit}` : ""}`;
  const score = SCORE_KEY[key] ? site.scores[SCORE_KEY[key]] : null;
  return (
    <>
      {text}{!entry.fetched && <sup title="Entered by you">*</sup>}
      {score != null && <span className="cell-score"> score {Math.round(score)}</span>}
    </>
  );
}

export default function Compare({ sites, onOpen, onRemove, onClear, onBack }) {
  if (sites.length === 0) {
    return (
      <section className="panel">
        <h2>Compare locations</h2>
        <p className="empty">
          Nothing saved yet. Analyse a location, then choose <b>Save to comparison</b>
          to line it up against others.
        </p>
        <button type="button" className="btn" onClick={onBack}>Go to analysis</button>
      </section>
    );
  }

  const best = Math.max(...sites.map((s) => s.score));

  return (
    <section className="panel">
      <div className="panel-head">
        <h2>Compare locations</h2>
        <button type="button" className="textbtn" onClick={onClear}>Remove all</button>
      </div>
      <div className="table-wrap">
        <table className="compare">
          <thead>
            <tr>
              <th scope="col">Location</th>
              {sites.map((site) => (
                <th scope="col" key={site.id}>
                  <span className="site-name">{site.name}</span>
                  <span className="site-coords">{site.latitude.toFixed(3)}, {site.longitude.toFixed(3)}</span>
                  <span className="site-actions">
                    <button type="button" className="textbtn" onClick={() => onOpen(site)}>Open</button>
                    <button type="button" className="textbtn" onClick={() => onRemove(site.id)}>Remove</button>
                  </span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            <tr className="score-row">
              <th scope="row">Suitability score</th>
              {sites.map((site) => (
                <td key={site.id} className={site.score === best && sites.length > 1 ? "best" : ""}>
                  <strong>{site.score}</strong> <span className={`cat tier-${site.category.toLowerCase()}`}>{site.category}</span>
                  {site.score === best && sites.length > 1 && <span className="best-note">Highest</span>}
                </td>
              ))}
            </tr>
            {KEYS.map((key) => (
              <tr key={key}>
                <th scope="row">
                  {DATASETS[key].label}
                  {!DATASETS[key].scored && <span className="context-note">context only</span>}
                </th>
                {sites.map((site) => <td key={site.id}>{cell(site, key)}</td>)}
              </tr>
            ))}
            <tr>
              <th scope="row">Saved on</th>
              {sites.map((site) => (
                <td key={site.id}>{new Date(site.savedAt).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" })}</td>
              ))}
            </tr>
          </tbody>
        </table>
      </div>
      <p className="hint">* Entered by you rather than fetched. Soil pH is a modelled estimate; rainfall, temperature and soil moisture describe a wider area than one plot.</p>
    </section>
  );
}
