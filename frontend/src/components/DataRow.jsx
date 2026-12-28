import { DATASETS, TEXTURE_CLASSES } from "../datasets";

function RangeBar({ value, scale: [min, max], ideal: [lo, hi], idealText }) {
  const pos = (x) => `${Math.min(100, Math.max(0, ((x - min) / (max - min)) * 100))}%`;
  return (
    <div className="range" role="img" aria-label={`Value ${value}; preferred range ${idealText}`}>
      <div className="track">
        <span className="ideal" style={{ left: pos(lo), width: `calc(${pos(hi)} - ${pos(lo)})` }} />
        <span className="pin" style={{ left: pos(value) }} />
      </div>
      <div className="range-ends"><span>{min}</span><span>{max}</span></div>
    </div>
  );
}

export default function DataRow({ field, value, state, source, score, explanation, onChange, onFetch }) {
  const dataset = DATASETS[field];
  const filled = String(value).trim() !== "";
  const numeric = dataset.type !== "select" && filled && Number.isFinite(Number(value)) ? Number(value) : null;
  const loading = state.status === "loading";

  let status = "No value yet";
  if (loading) status = "Fetching...";
  else if (source) status = `${dataset.origin}. ${dataset.kind}, ${dataset.resolution} pixels.`;
  else if (filled) status = "Entered by you";

  return (
    <div className="row">
      <div className="row-head">
        <label htmlFor={field}>{dataset.label}</label>
        <span className="tag">{dataset.scored ? "Counts toward score" : "Context only"}</span>
      </div>

      <div className="row-input">
        <div className="field">
          {dataset.type === "select" ? (
            <select id={field} name={field} value={value} onChange={onChange}>
              <option value="">Not set</option>
              {TEXTURE_CLASSES.map((name) => <option key={name} value={name}>{name}</option>)}
            </select>
          ) : (
            <input id={field} name={field} type="number" step="any" value={value} onChange={onChange}
              min={dataset.min} max={dataset.max} />
          )}
          {dataset.unit && <span className="unit">{dataset.unit}</span>}
        </div>
        <button type="button" className="btn" onClick={onFetch} disabled={loading}>
          {loading ? "Fetching" : filled ? "Refetch" : "Fetch"}
        </button>
      </div>

      <p className={`source ${source ? "from-data" : ""}`}>{status}</p>
      {state.error && <p className="error">{state.error}</p>}

      {dataset.scored && score != null && (
        <div className="assess">
          {numeric != null && dataset.scale && (
            <RangeBar value={numeric} scale={dataset.scale} ideal={dataset.ideal} idealText={dataset.idealText} />
          )}
          <p className="verdict">
            Score <b className={score >= 80 ? "good" : score >= 60 ? "fair" : "poor"}>{score.toFixed(0)}/100</b>.
            Preferred: {dataset.idealText}.
          </p>
        </div>
      )}

      {(source || explanation) && (
        <details>
          <summary>About this value</summary>
          {source && (
            <dl>
              {dataset.details(source).map(([term, v]) => (
                <div key={term}><dt>{term}</dt><dd>{v}</dd></div>
              ))}
            </dl>
          )}
          {source && <p>{dataset.note(source)}</p>}
          {explanation && <p>{explanation}</p>}
        </details>
      )}
    </div>
  );
}
